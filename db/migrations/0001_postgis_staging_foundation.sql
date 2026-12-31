-- BLASA Phase 2.4 draft. Review only: do not apply until separately approved.
-- This migration creates empty provenance and staging structures. It does not
-- ingest OSM data, create analytical results, or assert an official boundary.

BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') THEN
    RAISE EXCEPTION 'PostGIS must already be enabled before this migration';
  END IF;
END;
$$;

CREATE SCHEMA blasa_gis;
COMMENT ON SCHEMA blasa_gis IS
  'BLASA source provenance and provisional geospatial staging; not curated analysis.';

CREATE TABLE blasa_gis.source_snapshot (
  source_snapshot_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_key text NOT NULL,
  source_url text NOT NULL,
  resolved_url text,
  content_sha256 text NOT NULL
    CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
  retrieved_at timestamptz,
  source_extract_at timestamptz,
  source_license text,
  attribution text,
  source_scope text NOT NULL,
  manifest_metadata jsonb NOT NULL DEFAULT '{}'::jsonb
    CHECK (jsonb_typeof(manifest_metadata) = 'object'),
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT source_snapshot_key_hash_uq UNIQUE (source_key, content_sha256)
);

COMMENT ON TABLE blasa_gis.source_snapshot IS
  'Versioned source metadata; a row identifies one exact source snapshot and should be append-only.';
COMMENT ON COLUMN blasa_gis.source_snapshot.manifest_metadata IS
  'Non-secret provenance fields copied from the source manifest; never connection settings.';

CREATE FUNCTION blasa_gis.reject_historical_source_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  RAISE EXCEPTION '% on %.% is prohibited; historical source records are append-only',
    TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
    USING ERRCODE = '55000';
  RETURN NULL;
END;
$$;

CREATE TRIGGER source_snapshot_append_only_row
BEFORE UPDATE OR DELETE ON blasa_gis.source_snapshot
FOR EACH ROW EXECUTE FUNCTION blasa_gis.reject_historical_source_mutation();
CREATE TRIGGER source_snapshot_append_only_truncate
BEFORE TRUNCATE ON blasa_gis.source_snapshot
FOR EACH STATEMENT EXECUTE FUNCTION blasa_gis.reject_historical_source_mutation();
ALTER TABLE blasa_gis.source_snapshot
  ENABLE ALWAYS TRIGGER source_snapshot_append_only_row;
ALTER TABLE blasa_gis.source_snapshot
  ENABLE ALWAYS TRIGGER source_snapshot_append_only_truncate;

CREATE TABLE blasa_gis.osm_feature (
  osm_feature_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_snapshot_id bigint NOT NULL
    REFERENCES blasa_gis.source_snapshot (source_snapshot_id) ON DELETE RESTRICT,
  layer_name text NOT NULL CHECK (layer_name IN (
    'cafes', 'roads', 'transport', 'education', 'offices-commercial',
    'cafe-review', 'boundaries'
  )),
  osm_type text NOT NULL CHECK (osm_type IN ('node', 'way', 'relation')),
  osm_id bigint NOT NULL CHECK (osm_id > 0),
  category text NOT NULL,
  tags jsonb NOT NULL CHECK (jsonb_typeof(tags) = 'object'),
  members jsonb CHECK (members IS NULL OR jsonb_typeof(members) = 'array'),
  geom geometry(Geometry, 4326),
  possible_duplicate boolean NOT NULL DEFAULT false,
  snapshot_timestamp_utc timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT osm_feature_source_row_uq
    UNIQUE (source_snapshot_id, layer_name, osm_type, osm_id, category),
  CONSTRAINT osm_feature_id_snapshot_layer_uq
    UNIQUE (osm_feature_id, source_snapshot_id, layer_name)
);

COMMENT ON TABLE blasa_gis.osm_feature IS
  'Layered OSM source representations. Rows are not canonical businesses or verified operating places.';
COMMENT ON COLUMN blasa_gis.osm_feature.category IS
  'Exact Phase 2.1 extraction rule label; one source object can have multiple category rows.';
COMMENT ON COLUMN blasa_gis.osm_feature.geom IS
  'Full extracted geometry in WGS 84; null is retained for source relations without assembled geometry.';
COMMENT ON COLUMN blasa_gis.osm_feature.possible_duplicate IS
  'Source review flag only; never evidence that records should be merged.';

CREATE INDEX osm_feature_layer_category_idx
  ON blasa_gis.osm_feature (layer_name, category);
CREATE INDEX osm_feature_osm_identity_idx
  ON blasa_gis.osm_feature (osm_type, osm_id);
CREATE INDEX osm_feature_tags_gin_idx
  ON blasa_gis.osm_feature USING gin (tags);
CREATE INDEX osm_feature_geom_gist_idx
  ON blasa_gis.osm_feature USING gist (geom);

CREATE TRIGGER osm_feature_append_only_row
BEFORE UPDATE OR DELETE ON blasa_gis.osm_feature
FOR EACH ROW EXECUTE FUNCTION blasa_gis.reject_historical_source_mutation();
CREATE TRIGGER osm_feature_append_only_truncate
BEFORE TRUNCATE ON blasa_gis.osm_feature
FOR EACH STATEMENT EXECUTE FUNCTION blasa_gis.reject_historical_source_mutation();
ALTER TABLE blasa_gis.osm_feature
  ENABLE ALWAYS TRIGGER osm_feature_append_only_row;
ALTER TABLE blasa_gis.osm_feature
  ENABLE ALWAYS TRIGGER osm_feature_append_only_truncate;

CREATE FUNCTION blasa_gis.enforce_boundary_candidate_geometry()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
  source_geom geometry;
  linked_source_feature_key text;
BEGIN
  IF NEW.osm_feature_id IS NULL THEN
    -- Non-OSM source geometry is stored directly in this registry row.
    RETURN NEW;
  END IF;

  SELECT feature.geom, feature.osm_type || '/' || feature.osm_id::text
    INTO source_geom, linked_source_feature_key
    FROM blasa_gis.osm_feature AS feature
   WHERE feature.osm_feature_id = NEW.osm_feature_id
     AND feature.source_snapshot_id = NEW.source_snapshot_id
     AND feature.layer_name = NEW.osm_layer_name;

  IF source_geom IS NULL THEN
    RAISE EXCEPTION 'linked OSM boundary feature has no geometry'
      USING ERRCODE = '23514';
  END IF;
  IF NEW.source_feature_key IS DISTINCT FROM linked_source_feature_key THEN
    RAISE EXCEPTION 'boundary source feature key must match the linked OSM primitive identity'
      USING ERRCODE = '23514';
  END IF;
  IF ST_GeometryType(source_geom) NOT IN ('ST_Polygon', 'ST_MultiPolygon') THEN
    RAISE EXCEPTION 'linked OSM boundary feature must be Polygon or MultiPolygon'
      USING ERRCODE = '23514';
  END IF;
  IF ST_SRID(source_geom) <> 4326 OR NOT ST_IsValid(source_geom) THEN
    RAISE EXCEPTION 'linked OSM boundary feature must be valid EPSG:4326 geometry'
      USING ERRCODE = '23514';
  END IF;
  IF NOT ST_Equals(NEW.geom, ST_Multi(source_geom)) THEN
    RAISE EXCEPTION 'boundary registry geometry must equal ST_Multi(linked OSM geometry)'
      USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END;
$$;

CREATE TABLE blasa_gis.boundary_candidate (
  boundary_candidate_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_snapshot_id bigint NOT NULL
    REFERENCES blasa_gis.source_snapshot (source_snapshot_id) ON DELETE RESTRICT,
  osm_feature_id bigint,
  osm_layer_name text,
  source_feature_key text NOT NULL,
  boundary_level integer CHECK (boundary_level BETWEEN 0 AND 12),
  administrative_code text,
  candidate_name text,
  authority_status text NOT NULL DEFAULT 'provisional'
    CHECK (authority_status IN ('provisional', 'rejected')),
  authority text,
  effective_date date,
  reuse_terms_url text,
  validation_notes text NOT NULL DEFAULT '',
  geom geometry(MultiPolygon, 4326) NOT NULL
    CHECK (
      ST_SRID(geom) = 4326
      AND ST_GeometryType(geom) = 'ST_MultiPolygon'
      AND NOT ST_IsEmpty(geom)
      AND ST_IsValid(geom)
    ),
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT boundary_candidate_source_key_uq
    UNIQUE (source_snapshot_id, source_feature_key),
  CONSTRAINT boundary_candidate_feature_snapshot_fk
    FOREIGN KEY (osm_feature_id, source_snapshot_id, osm_layer_name)
    REFERENCES blasa_gis.osm_feature (osm_feature_id, source_snapshot_id, layer_name)
    ON DELETE RESTRICT,
  CONSTRAINT boundary_candidate_osm_layer_ck CHECK (
    (osm_feature_id IS NULL AND osm_layer_name IS NULL)
    OR (osm_feature_id IS NOT NULL AND osm_layer_name = 'boundaries')
  )
);

CREATE TRIGGER boundary_candidate_geometry_matches_osm
BEFORE INSERT OR UPDATE OF osm_feature_id, osm_layer_name, source_snapshot_id, source_feature_key, geom
ON blasa_gis.boundary_candidate
FOR EACH ROW EXECUTE FUNCTION blasa_gis.enforce_boundary_candidate_geometry();

COMMENT ON TABLE blasa_gis.boundary_candidate IS
  'Candidate administrative polygons. This migration permits provisional or rejected status only; official verification needs a future reviewed migration.';
COMMENT ON COLUMN blasa_gis.boundary_candidate.source_feature_key IS
  'Stable key within source snapshot; for linked OSM rows it must equal osm_type/osm_id (for example relation/4072985); for unlinked external sources it is source-native. It is not an official administrative identifier.';
COMMENT ON COLUMN blasa_gis.boundary_candidate.geom IS
  'Valid, non-empty WGS 84 MultiPolygon. For linked OSM rows, must equal ST_Multi(osm_feature.geom); never overwrites source geometry.';
COMMENT ON COLUMN blasa_gis.boundary_candidate.authority_status IS
  'Initial migration permits only provisional or rejected; official verification requires a future reviewed migration.';

CREATE INDEX boundary_candidate_geom_gist_idx
  ON blasa_gis.boundary_candidate USING gist (geom);
CREATE INDEX boundary_candidate_level_idx
  ON blasa_gis.boundary_candidate (boundary_level, authority_status);

COMMIT;
