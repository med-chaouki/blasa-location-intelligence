# Phase 2.4 — PostGIS data foundation (review draft)

## Status

This phase prepares an empty schema and a future ingestion contract for review. **The migration has not been applied, no database tables were created, and no data was loaded.** Neon and PostGIS connectivity were previously verified; this phase did not connect to Neon. Applying `db/migrations/0001_postgis_staging_foundation.sql` requires separate approval.

The Casablanca study boundary remains unresolved. OSM administrative polygons are provisional candidates; this migration permits only `provisional` and `rejected` statuses. Official verification is intentionally unavailable until a future, separately reviewed migration and evidence process. The HCP/Agence Urbaine 216 km²-scale figures and the municipal plan's 384 km² figure remain an unresolved definition discrepancy. See the [Phase 2.3 boundary validation](phase-2.3-boundary-validation.md).

## Proposed schema

Schema name: `blasa_gis`. This separates source and provisional GIS staging from future application tables.

| Relation             | Role                                                  | Important safeguards                                                                                                                                                                                                                                                                                                                      |
| -------------------- | ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `source_snapshot`    | Append-only metadata row for an exact source version. | Stores URL, retrieval/extract timestamps, SHA-256, license, attribution, scope, and non-secret manifest fields. Unique by source key and SHA-256. Row triggers reject UPDATE, DELETE, and TRUNCATE.                                                                                                                                       |
| `osm_feature`        | Append-only extracted source row per layer/category.  | Retains source snapshot, primitive type and ID, exact category, original tags as JSONB, relation members, geometry in EPSG:4326, timestamp, and duplicate-review flag. Null and heterogeneous geometries are allowed. Unique key includes snapshot, layer, primitive, ID, and category. Row triggers reject UPDATE, DELETE, and TRUNCATE. |
| `boundary_candidate` | Review registry for polygon candidates from a source. | Status is restricted to `provisional` or `rejected`. A linked OSM feature must be in the `boundaries` layer. The normalized WGS 84 MultiPolygon must equal `ST_Multi()` of the linked source geometry.                                                                                                                                    |

Indexes cover layer/category, OSM identity, tag containment, geometry, and boundary level/status. SHA-256 is `text` constrained to exactly 64 lowercase hexadecimal characters. The draft checks that PostGIS is already enabled and fails before DDL if it is not. It does not install or alter extensions, grant roles, or change application connections.

### Append-only source policy

`source_snapshot` and `osm_feature` each have `BEFORE UPDATE OR DELETE` row triggers and a `BEFORE TRUNCATE` statement trigger. They use a shared function that raises SQLSTATE `55000`; triggers are set `ENABLE ALWAYS`. Inserts remain allowed, subject to checks and uniqueness. Re-observing the same source key and content hash is a uniqueness conflict; a new snapshot hash and its new feature rows can be inserted. The imported feature uniqueness rule is scoped to source snapshot, layer, OSM primitive type and ID, and category, so the same OSM object can remain present across layers, categories, and snapshots.

Triggers protect against accidental mutation, including `TRUNCATE`, but a table owner or superuser can alter or disable triggers. After a separately approved migration, use a distinct migration owner and a runtime role that does not own these tables and has only `SELECT` and `INSERT` on the two historical tables. Do not grant runtime `UPDATE`, `DELETE`, `TRUNCATE`, schema ownership, or DDL privileges. The draft does not create roles or grants because the existing role setup has not been reviewed.

## Source-to-staging contract

The Phase 2.1 files remain the source for the first later import. Their recorded counts total **61,583 rows**:

| Layer                      |   Rows | Treatment in staging                                                                                                                        |
| -------------------------- | -----: | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Cafés                      |    694 | Preserve `amenity=cafe` source-tag matches; do not call them verified active businesses.                                                    |
| Roads and walking features | 55,229 | Preserve mixed points, lines, polygons, relations, and null relation geometries. Tags do not establish walkability or network connectivity. |
| Public transport           |  1,994 | Keep each OSM primitive and category; duplicate flags remain review signals.                                                                |
| Education                  |    539 | Preserve the extraction categories, including driving and specialist schools.                                                               |
| Offices and commercial     |  2,211 | Preserve distinct office, shop, and land-use observations; do not imply active businesses or employment.                                    |
| Café classification review |    763 | Store as a separate review layer; never union it into café counts.                                                                          |
| Boundary source candidates |    153 | Preserve lines and polygons as OSM source observations. Only polygon candidates belong in the boundary registry, with provisional status.   |

These are file row counts, not unique places. Multi-category rows are retained. The import must not merge points and polygons, clip geometry, normalize café/transport records, infer operational status, or assign authoritative administrative membership. Every row must link to the snapshot whose checksum is `a95654f0084cc8f562d4a076e7731b2655d35f2fb5900322daa8c2cf42ed0be9` and carry its layer/category and OSM primitive key.

### Geometry and boundary behavior

- Ingest the existing GeoJSON geometries with SRID 4326. Preserve source geometry and null geometries. Do not use EPSG:32629 for storage; use it in explicitly documented metric processing only.
- Keep the entire source geometry as extracted. Phase 2.1 selected full features intersecting a rectangular envelope; those features were not clipped.
- Do not assign a `commune_id`, filter against the OSM commune, or create an authoritative boundary view as part of this foundation.
- If later loading provisional boundary polygons into `boundary_candidate`, preserve their OSM source IDs, `admin_level`, references, and provisional status. Keep the OSM Préfecture, commune candidate, Méchouar, 8 prefectures d'arrondissement, and 16 arrondissements distinct.
- When an OSM source row is linked, set `osm_layer_name` to `boundaries`; a composite foreign key checks the feature ID, snapshot ID, and layer together. A check constraint rejects any other layer. The registry geometry must be explicitly supplied as `ST_Multi(source.geom)` for a Polygon or MultiPolygon; a trigger uses `ST_Equals` to reject a mismatch. The original geometry in `osm_feature.geom` is never changed. Non-OSM source candidates have no `osm_feature_id`; their geometry is sourced directly from the referenced snapshot and source feature key.
- The initial status constraint contains only `provisional` and `rejected`. Non-null authority, date, and terms fields cannot mark anything official. Adding an official verification path requires a future migration plus a separate review backed by authoritative geometry, effective date, documented authority, and explicit reuse terms.
- The table does not resolve the conflict between the 216.10/216.56 km² HCP/Agence Urbaine values and the 384 km² municipal-plan figure. Keep that finding in source documentation and require an authority clarification before production boundary use.

## Migration handling after review

The draft is a single transaction, including functions, tables, constraints, indexes, and triggers. PostgreSQL rolls back the transaction if a statement fails; when applying with `psql`, use `ON_ERROR_STOP=1` so the client stops at the first error and returns a failure. After separate approval, apply it first to an isolated Neon branch using a direct, non-pooled migration connection. Review its resulting schema and PostGIS checks there. Production application would be a later explicit step after the branch result is reviewed. Normal Vercel API traffic should continue using the existing server-side `DATABASE_URL` and current `pg` pool; this phase proposes no runtime code changes.

Do not print a connection string or put it in migration files, commands stored in documentation, or logs. When execution is approved, provide the direct URL to the migration process via a protected environment variable (for example `DATABASE_URL_UNPOOLED`) and keep the API's existing `DATABASE_URL` unchanged.

No ingestion should be run until the empty schema migration is approved and applied. Before ingestion, separately review a loader plan for batching, retry behavior, row-count checks, exact source-snapshot linkage, and idempotency. Do not use `ON CONFLICT DO UPDATE` to silently replace an existing source row. Then load into an isolated branch and reconcile counts by layer, category, primitive type, geometry type, null geometry, and source hash against the source files.

## Checks performed in this preparation phase

- Reviewed the existing server pool and confirmed runtime reads `process.env.DATABASE_URL`; the code is server-side and remains unchanged.
- Read the source manifest and data dictionary; verified the seven source-layer row counts against the actual GeoJSONL files.
- Verified that the draft represents heterogeneous GeoJSON geometry and multiple categories without unique-business assumptions.
- No Neon connection, DDL, extension command, table creation, migration execution, environment-file read, or data ingestion was performed.

## Expected integrity behavior

| Case                                                                        | Expected result                                                                                                                                                                               |
| --------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SHA-256 is 64 lowercase hex characters                                      | Accepted. Any other length, uppercase character, or non-hex character is rejected by CHECK.                                                                                                   |
| Insert same `source_key` and SHA-256 twice                                  | Second source snapshot is rejected by unique constraint; a different hash is allowed.                                                                                                         |
| Same OSM primitive appears in another layer/category/snapshot               | Allowed. Duplicate rows for the same snapshot + layer + primitive + ID + category are rejected.                                                                                               |
| Null source geometry or heterogeneous Point/LineString/Polygon/MultiPolygon | Allowed by `geometry(Geometry,4326)`; SRID/type validity still follows the geometry column typmod.                                                                                            |
| Link a boundary candidate to a café or other non-boundary feature           | Rejected by the `osm_layer_name='boundaries'` check and composite foreign key.                                                                                                                |
| Link a boundary candidate to a boundary Polygon                             | Accept only when registry geometry is explicitly `ST_Multi(source.geom)` and `ST_Equals` confirms equality. Source geometry remains unchanged.                                                |
| Link a boundary candidate to a non-polygon or null-geometry OSM row         | Rejected by the geometry trigger.                                                                                                                                                             |
| Insert an external/non-OSM boundary source                                  | Allowed with null OSM feature and layer references; geometry is sourced from that snapshot and key.                                                                                           |
| UPDATE/DELETE/TRUNCATE source snapshot or OSM source feature                | Rejected by enabled-always row or statement triggers; inserts remain allowed. Owners/superusers can override DDL protections, so runtime ownership and grants must enforce the stated policy. |
| Any DDL statement fails inside the migration transaction                    | Transaction remains aborted and does not partially commit. With `psql -v ON_ERROR_STOP=1`, execution stops and the transaction rolls back.                                                    |

These are design expectations from the SQL, not live-database test results. No PostgreSQL or PostGIS instance was contacted.

## Syntax validation status

No local `psql`, `postgres`, or `pg_ctl` executable was available, and no PostgreSQL SQL parser is installed in the workspace. The migration received static review for transaction boundaries, PL/pgSQL block terminators, constraint/index/trigger references, and destructive statements. **Server-side PostgreSQL/PostGIS parsing was not performed.**

## Review points before approving migration

1. Confirm the proposed `blasa_gis` schema name and empty-table structure.
2. Confirm whether the boundary-candidate registry should be included in the first migration or deferred until an authoritative vector is acquired. It is provisional-only in this draft.
3. Confirm storage retention for café-review and boundary source rows, which are included for traceability but have limited provisional-analysis suitability.
4. Confirm staging data retention and deletion policy for superseded OSM snapshots. The current draft intentionally uses restrictive foreign keys and defines no destructive cleanup.
5. Review migration on an isolated Neon branch. Do not apply to production before that review.

## Draft files

- [Migration draft](../../db/migrations/0001_postgis_staging_foundation.sql)
- [Source manifest](source-manifest.json)
- [Data dictionary](phase-2.1-data-dictionary.md)
- [Phase 2.2 layer decisions](phase-2.2-quality-decision.md)
- [Phase 2.3 boundary decision](phase-2.3-boundary-validation.md)
