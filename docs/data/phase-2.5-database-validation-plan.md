# Phase 2.5 — Isolated PostGIS validation plan

## Status and hard gate

This is a plan only. No Neon connection, SQL, migration, DDL or environment-file access was performed for Phase 2.5. Do not begin Phase 2.6 until the database owner password that was exposed in conversation has been rotated. Do not reuse the exposed credential. This document contains no connection string or secret.

The only permitted target for a separately approved Phase 2.6 validation is the existing isolated Neon branch:

- Project ID: `wild-lab-46439610`.
- Branch: `blasa-phase-2-4-validation` (`br-icy-haze-bgsfwcof`).
- Parent: production branch `br-delicate-dust-bg3g1xc2`.
- Database: `neondb`.

Branch identity must be re-confirmed through trusted Neon branch metadata before obtaining a new connection. Stop if production exclusion is uncertain. Use a direct, non-pooled branch connection supplied to the approved migration process through a protected mechanism. Never fall back to the application `DATABASE_URL`.

## Role separation

Provision separate roles after credential rotation and explicit approval:

1. **Migration owner:** dedicated non-superuser role used only for DDL on the isolated branch. It owns the `blasa_gis` schema and migration objects. It is not the Vercel runtime credential.
2. **Application runtime role:** not an object owner; no schema creation, DDL, trigger-alteration, role-management, `TRUNCATE`, `UPDATE` or `DELETE` privileges on historical source tables. Grant only `CONNECT`, schema `USAGE` and the minimum `SELECT` privileges needed by a future read path. The current health check needs only the database’s system catalogs and does not require access to `blasa_gis`.
3. **Ingestion role:** if ingestion is later approved, use a separate non-owner role. Grant only `INSERT` on `source_snapshot` and `osm_feature` plus required sequence/identity privileges. Do not grant `UPDATE`, `DELETE` or `TRUNCATE`. Boundary-registry review/update access should be separately scoped and approved; do not bundle it into the application role.

Do not use the owner credential from the conversation. Role definitions and grants must be reviewed against the actual Neon role model before execution; this plan does not create roles or issue grants.

## Preflight checks

On the exact migration file, record a SHA-256 and review the full file. Before any DDL, the separately approved operator must:

1. Verify the validation branch ID and parent using Neon metadata; do not infer branch identity only from hostname text.
2. Verify a direct, non-pooled connection targets that branch and database `neondb`.
3. Verify `current_database() = 'neondb'` and PostGIS availability/enabled status.
4. Confirm `blasa_gis` and all three target tables are absent. If any exist, stop; do not rerun this migration.
5. Confirm the migration checksum equals the latest independently reviewed checksum for the exact SQL being executed. The checksum recorded in the Phase 2.5 remediation report is historical and is superseded by the Phase 2.6.2.1 lineage update; use that update's checksum only after it receives independent review.
6. Confirm no production connection is present in the migration process. Never fall back to `DATABASE_URL`.

## One-time migration procedure

`db/migrations/0001_postgis_staging_foundation.sql` contains `BEGIN` and `COMMIT`. It is **non-idempotent**: it uses `CREATE SCHEMA`, `CREATE TABLE`, functions, indexes and triggers without `IF NOT EXISTS`. Apply it at most once on the isolated validation branch. Do not strip its transaction statements and do not run it a second time after success.

After all preflight checks pass and a separate Phase 2.6 approval is in place, execute only this migration with a client configured to stop on the first SQL error (for example, `psql` with `ON_ERROR_STOP=1`). Keep the direct connection credential out of command history, output, logs and files. Do not ingest OSM rows during schema validation.

## Post-migration verification

Use read-only catalog and SQL checks to verify:

- `PostGIS_Full_Version()` succeeds and `postgis` is installed.
- `blasa_gis` and exactly `source_snapshot`, `osm_feature`, `boundary_candidate` exist.
- Primary keys, restrictive foreign keys, unique constraints and CHECK constraints match the migration.
- B-tree indexes, GIN JSONB tag index and GiST geometry indexes exist and are valid.
- Append-only row and truncate triggers exist and are enabled as `ALWAYS` on `source_snapshot` and `osm_feature`.
- Boundary geometry trigger exists and is enabled.
- Linked boundary candidates have `source_feature_key = osm_type || '/' || osm_id` for their referenced boundary feature; unlinked external candidates retain source-native keys.
- Source geometry is heterogeneous `geometry(Geometry,4326)` and boundary registry geometry is `geometry(MultiPolygon,4326)`.
- Runtime and ingestion roles do not own these tables and do not have destructive privileges.

## Controlled behavior tests and rollback

Only after branch and schema identity are verified, use temporary test records in explicit transactions. Test valid and invalid 64-character lowercase SHA-256 values; duplicate snapshot key/hash rejection; same OSM identity across permitted layer/category/snapshot combinations; null and heterogeneous source geometries; rejection of a non-`boundaries` feature reference; rejection of a mismatched linked source key or snapshot; acceptance of an unlinked external key; rejection of empty, invalid, non-polygon and mismatched boundary geometry; acceptance of a valid Polygon normalized with `ST_Multi`; equality enforcement against linked source geometry; and `UPDATE`, `DELETE` and `TRUNCATE` rejection on historical tables. `db/validation/0001_boundary_lineage.sql` is a rollback-only fixture for the new lineage and geometry cases; it is a validation artifact and has not been server-executed.

Roll back every test transaction. Then verify table row counts remain zero and that only the intended schema objects exist. Do not use `ON CONFLICT DO UPDATE` in validation.

## Failure handling

If preflight is inconclusive, stop before DDL. If the migration fails, record the exact SQL error without credentials, do not retry, and inspect state read-only. Confirm transaction rollback and inspect whether any objects remain. Do not repair with ad hoc SQL or a second migration. Obtain a new review before any follow-up action. Production remains outside scope.
