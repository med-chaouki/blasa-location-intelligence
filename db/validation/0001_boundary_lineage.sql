-- Offline review fixture for the Phase 2.6.2.1 boundary-lineage invariant.
-- Run only on a disposable database where migration 0001 is already applied.
-- This fixture was not executed as part of the code change.
BEGIN;

DO $$
DECLARE
  snapshot_id bigint;
  other_snapshot_id bigint;
  feature_id bigint;
  source_polygon geometry;
  rejected boolean;
BEGIN
  source_polygon := ST_GeomFromText(
    'POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))', 4326
  );

  INSERT INTO blasa_gis.source_snapshot (
    source_key, source_url, content_sha256, source_scope
  ) VALUES (
    'lineage-fixture', 'https://example.invalid/lineage-fixture',
    repeat('a', 64), 'Temporary rollback-only validation fixture'
  ) RETURNING source_snapshot_id INTO snapshot_id;

  INSERT INTO blasa_gis.source_snapshot (
    source_key, source_url, content_sha256, source_scope
  ) VALUES (
    'lineage-fixture-other', 'https://example.invalid/lineage-fixture-other',
    repeat('b', 64), 'Temporary rollback-only validation fixture'
  ) RETURNING source_snapshot_id INTO other_snapshot_id;

  INSERT INTO blasa_gis.osm_feature (
    source_snapshot_id, layer_name, osm_type, osm_id, category, tags, geom
  ) VALUES (
    snapshot_id, 'boundaries', 'relation', 4072985, 'administrative-boundary',
    '{}'::jsonb, source_polygon
  ) RETURNING osm_feature_id INTO feature_id;

  -- Matching key, snapshot, boundary layer, and normalized geometry succeeds.
  INSERT INTO blasa_gis.boundary_candidate (
    source_snapshot_id, osm_feature_id, osm_layer_name,
    source_feature_key, candidate_name, geom
  ) VALUES (
    snapshot_id, feature_id, 'boundaries', 'relation/4072985',
    'lineage fixture', ST_Multi(source_polygon)
  );

  -- A mismatched linked key must be rejected by the trigger with SQLSTATE 23514.
  rejected := false;
  BEGIN
    INSERT INTO blasa_gis.boundary_candidate (
      source_snapshot_id, osm_feature_id, osm_layer_name,
      source_feature_key, candidate_name, geom
    ) VALUES (
      snapshot_id, feature_id, 'boundaries', 'relation/9999999',
      'wrong key fixture', ST_Multi(source_polygon)
    );
  EXCEPTION WHEN SQLSTATE '23514' THEN
    rejected := true;
  END;
  IF NOT rejected THEN
    RAISE EXCEPTION 'wrong linked source_feature_key was accepted';
  END IF;

  -- Updating an existing linked row to an inconsistent key is also rejected.
  rejected := false;
  BEGIN
    UPDATE blasa_gis.boundary_candidate AS candidate
       SET source_feature_key = 'relation/9999999'
     WHERE candidate.source_snapshot_id = snapshot_id
       AND candidate.osm_feature_id = feature_id
       AND candidate.candidate_name = 'lineage fixture';
  EXCEPTION WHEN SQLSTATE '23514' THEN
    rejected := true;
  END;
  IF NOT rejected THEN
    RAISE EXCEPTION 'wrong linked source_feature_key update was accepted';
  END IF;

  -- The source snapshot must match the referenced OSM feature.
  rejected := false;
  BEGIN
    INSERT INTO blasa_gis.boundary_candidate (
      source_snapshot_id, osm_feature_id, osm_layer_name,
      source_feature_key, candidate_name, geom
    ) VALUES (
      other_snapshot_id, feature_id, 'boundaries', 'relation/4072985',
      'wrong snapshot fixture', ST_Multi(source_polygon)
    );
  EXCEPTION WHEN SQLSTATE '23514' THEN
    rejected := true;
  END;
  IF NOT rejected THEN
    RAISE EXCEPTION 'wrong source snapshot was accepted';
  END IF;

  -- Reassigning the valid linked row to another snapshot must be rejected.
  rejected := false;
  BEGIN
    UPDATE blasa_gis.boundary_candidate AS candidate
       SET source_snapshot_id = other_snapshot_id
     WHERE candidate.source_snapshot_id = snapshot_id
       AND candidate.osm_feature_id = feature_id
       AND candidate.candidate_name = 'lineage fixture';
  EXCEPTION WHEN SQLSTATE '23514' THEN
    rejected := true;
  END;
  IF NOT rejected THEN
    RAISE EXCEPTION 'linked boundary snapshot reassignment was accepted';
  END IF;

  -- Unlinked external candidates retain source-native keys and direct geometry.
  INSERT INTO blasa_gis.boundary_candidate (
    source_snapshot_id, source_feature_key, candidate_name, geom
  ) VALUES (
    snapshot_id, 'external-file/feature-17', 'external fixture',
    ST_Multi(source_polygon)
  );

  -- Existing linked geometry equality and validity checks remain enforced.
  rejected := false;
  BEGIN
    INSERT INTO blasa_gis.boundary_candidate (
      source_snapshot_id, osm_feature_id, osm_layer_name,
      source_feature_key, candidate_name, geom
    ) VALUES (
      snapshot_id, feature_id, 'boundaries', 'relation/4072985',
      'mismatched geometry fixture',
      ST_Multi(ST_GeomFromText(
        'POLYGON((2 2, 3 2, 3 3, 2 3, 2 2))', 4326
      ))
    );
  EXCEPTION WHEN SQLSTATE '23514' THEN
    rejected := true;
  END;
  IF NOT rejected THEN
    RAISE EXCEPTION 'mismatched linked geometry was accepted';
  END IF;
END;
$$;

ROLLBACK;
