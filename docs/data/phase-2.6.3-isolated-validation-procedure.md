# Phase 2.6.3 — Isolated Neon validation procedure

## Status and scope

This is a runbook only. It was prepared by local static inspection; no Neon or PostgreSQL connection, SQL, migration, fixture, or ingestion was run. It authorizes no execution. A separate operator approval is required before the gated execution steps.

The only target in scope is project `wild-lab-46439610`, branch `blasa-phase-2-4-validation` (`br-icy-haze-bgsfwcof`), whose expected parent is production branch `br-delicate-dust-bg3g1xc2`, database `neondb`. The approved migration SHA-256 is `A6A112B6BE95F05A6D269037045BB1F2C9EE8CA54C3A76CEEBC6119FF555B02D`.

Never use the application `DATABASE_URL`, a pooled endpoint, or a production role credential. Do not change `.env` files or the `.neon` context. CLI commands below pin both project and branch IDs so ambient context cannot choose a target. The Neon CLI's direct connection is the default; do not pass `--pooled`.

## 1. Read-only identity preflight

Use a Neon CLI session that is already authenticated. Do not run login, change project context, or create an API key as part of this procedure. If authentication is unavailable, stop and resolve it separately.

List projects and confirm project ID `wild-lab-46439610` maps to the expected BLASA project:

```powershell
neon projects list --output json
```

List branches with the explicit project ID. Confirm the validation branch name and ID, its `parent_id`, and the production branch ID all match the values above. Stop on any discrepancy or missing parent information.

```powershell
neon branches list --project-id wild-lab-46439610 --output json
```

List computes for the exact validation branch. Select its primary `read_write` compute only after the JSON shows the expected branch ID. Get that compute's details and confirm its branch ID again, its endpoint type, and host. The host is endpoint metadata, not proof by itself; it must agree with a direct connection generated for the confirmed branch ID.

```powershell
neon postgres computes list --project-id wild-lab-46439610 --branch br-icy-haze-bgsfwcof --output json
neon postgres computes get <VALIDATION_COMPUTE_ID> --project-id wild-lab-46439610 --output json
```

The endpoint must belong to `br-icy-haze-bgsfwcof`; it must not be a production compute. Do not start, restart, resize, or otherwise change a compute in this procedure. An idle compute may be allowed to wake only when a later approved connection check begins.

## 2. Secret-safe direct connection preflight

Use a dedicated, already provisioned non-superuser migration role. Record its non-secret role name in `$MigrationRole`. If that role does not exist or its permissions have not been reviewed, stop; do not substitute the app runtime role or the owner role. Role creation and grants are outside this procedure.

In a fresh, non-transcribed PowerShell session, retrieve a branch-specific direct URI into process memory and validate it without displaying it. The Neon CLI command includes an explicit project, branch ID, database, role, and certificate-verifying SSL mode. Its `--pooled` option is intentionally absent. The validator itself uses only `DATABASE_URL_UNPOOLED`, requires an exact host match, removes URI SSL overrides, sets `rejectUnauthorized: true`, and has a 30-second timeout. Do not use `node --env-file`, Vercel, or the `dev:vercel` launcher here; do not load root or API env files.

Set `$ExpectedHost` to the `Host` value obtained from the validation compute metadata above. `$MigrationRole` must contain the reviewed role name. Run:

```powershell
$ProjectId = 'wild-lab-46439610'
$ValidationBranchId = 'br-icy-haze-bgsfwcof'
$DatabaseName = 'neondb'
$MigrationRole = '<APPROVED_NON_SUPERUSER_MIGRATION_ROLE>'
$ExpectedHost = '<EXACT_HOST_FROM_VALIDATION_COMPUTE_METADATA>'

$rawConnection = & neon connection-string $ValidationBranchId `
  --project-id $ProjectId `
  --database-name $DatabaseName `
  --role-name $MigrationRole `
  --ssl verify-full
if ($LASTEXITCODE -ne 0) { throw 'Neon connection retrieval failed; stop.' }
$connection = ($rawConnection -join '').Trim()
try {
  $uri = [Uri]$connection
  if ($uri.Scheme -notin @('postgres', 'postgresql') -or
      $uri.DnsSafeHost -ine $ExpectedHost -or
      $uri.DnsSafeHost -match '(?i)-pooler' -or
      $uri.AbsolutePath.TrimStart('/') -cne $DatabaseName) {
    throw 'Direct endpoint or database identity mismatch; stop.'
  }

  $env:DATABASE_URL_UNPOOLED = $connection
  $env:BLASA_VALIDATION_DB_HOST = $ExpectedHost
  node --experimental-strip-types .\scripts\db\validate-neon-readonly.ts
  if ($LASTEXITCODE -ne 0) { throw 'Read-only preflight failed; stop.' }
} finally {
  Remove-Item Env:DATABASE_URL_UNPOOLED -ErrorAction SilentlyContinue
  Remove-Item Env:BLASA_VALIDATION_DB_HOST -ErrorAction SilentlyContinue
  Remove-Variable rawConnection, connection, uri -ErrorAction SilentlyContinue
}
```

This captures the CLI's URI in memory rather than writing it to a file or terminal. Run it only where shell transcription and command-output capture are disabled. If the CLI version, command options, URI parsing, exact host comparison, or cleanup behavior differs from these instructions, stop and review the command's local `--help` before proceeding. Never run the bare `neon connection-string` command in a visible terminal.

The validator must report successful connection, database `neondb`, PostgreSQL 18, PostGIS 3.6.4, `schemaExists: false`, and all three target tables false. It uses a read-only transaction and rolls it back. Its hostname match is meaningful only because `$ExpectedHost` came from the compute metadata for the independently confirmed branch. `NEON_BRANCH` and `NEON_BRANCH_ID` are not identity evidence.

Before migration, calculate and compare the checksum again:

```powershell
$ExpectedSha256 = 'A6A112B6BE95F05A6D269037045BB1F2C9EE8CA54C3A76CEEBC6119FF555B02D'
$ActualSha256 = (Get-FileHash -Algorithm SHA256 .\db\migrations\0001_postgis_staging_foundation.sql).Hash
if ($ActualSha256 -cne $ExpectedSha256) { throw 'Migration checksum mismatch; stop.' }
```

Any missing or false preflight result, uncertainty, or schema/table already present is a hard stop. Do not proceed to DDL.

## 3. Manually gated one-time migration

Only after the previous checks pass and a separate operator explicitly approves this exact migration on this exact branch, recalculate the checksum immediately before the command and run only:

```powershell
$ExpectedSha256 = 'A6A112B6BE95F05A6D269037045BB1F2C9EE8CA54C3A76CEEBC6119FF555B02D'
$ActualSha256 = (Get-FileHash -Algorithm SHA256 .\db\migrations\0001_postgis_staging_foundation.sql).Hash
if ($ActualSha256 -cne $ExpectedSha256) { throw 'Migration checksum mismatch; stop.' }

neon connection-string br-icy-haze-bgsfwcof `
  --project-id wild-lab-46439610 `
  --database-name neondb `
  --role-name $MigrationRole `
  --ssl verify-full `
  --psql -- -X -v ON_ERROR_STOP=1 -f .\db\migrations\0001_postgis_staging_foundation.sql
```

The command targets the branch by ID, uses a direct connection by default, requires certificate verification, and sends the file to `psql` without putting a URI in shell history. `-X` disables user psql startup files; `ON_ERROR_STOP=1` stops at the first SQL error. Preserve the migration's own `BEGIN`/`COMMIT`; do not wrap, strip, edit, or run another file. Run this once only. Do not ingest OSM rows.

### Failure or lost connection

- If `psql` reports an SQL error, do not retry. Because the migration is transactional, the client should close with the transaction aborted and PostgreSQL should roll it back. Confirm this through a new read-only catalog inspection.
- If the connection drops or the client result is uncertain, treat execution as unknown. Do not rerun. Re-confirm branch identity, inspect schema/tables and all catalog objects read-only, preserve the output/error classification, and request a new review before any action.
- If any unexpected object exists or the state is partial, do not repair or drop it. Stop for a new review.
- Never run the migration against production or fall back to `DATABASE_URL`.

## 4. Post-migration read-only verification

Open a new session using the same explicit project, branch, database, role, and `--ssl verify-full` options. Use `--psql` with `-X`; run only the following read-only queries. Compare their output with the migration rather than checking existence alone.

```sql
SELECT current_database() AS database_name,
       version() AS postgres_version,
       PostGIS_Full_Version() AS postgis_full_version;

SELECT extname, extversion
FROM pg_extension
WHERE extname = 'postgis';

SELECT n.nspname AS schema_name, c.relname AS object_name,
       c.relkind, pg_get_userbyid(c.relowner) AS owner
FROM pg_namespace AS n
JOIN pg_class AS c ON c.relnamespace = n.oid
WHERE n.nspname = 'blasa_gis'
ORDER BY c.relkind, c.relname;

SELECT c.relname AS table_name, a.attname AS column_name,
       format_type(a.atttypid, a.atttypmod) AS column_type, a.attnotnull
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
JOIN pg_attribute AS a ON a.attrelid = c.oid
WHERE n.nspname = 'blasa_gis'
  AND c.relkind = 'r'
  AND a.attnum > 0
  AND NOT a.attisdropped
  AND a.atttypid = 'geometry'::regtype
ORDER BY c.relname, a.attnum;

SELECT t.relname AS table_name, con.conname, con.contype,
       con.convalidated, pg_get_constraintdef(con.oid, true) AS definition
FROM pg_constraint AS con
JOIN pg_class AS t ON t.oid = con.conrelid
JOIN pg_namespace AS n ON n.oid = t.relnamespace
WHERE n.nspname = 'blasa_gis'
ORDER BY t.relname, con.contype, con.conname;

SELECT con.contype, count(*) AS constraint_count
FROM pg_constraint AS con
JOIN pg_namespace AS n ON n.oid = con.connamespace
WHERE n.nspname = 'blasa_gis'
GROUP BY con.contype
ORDER BY con.contype;

SELECT tbl.relname AS table_name, idx.relname AS index_name,
       am.amname AS access_method, i.indisvalid, i.indisready,
       pg_get_indexdef(i.indexrelid) AS definition
FROM pg_index AS i
JOIN pg_class AS idx ON idx.oid = i.indexrelid
JOIN pg_class AS tbl ON tbl.oid = i.indrelid
JOIN pg_namespace AS n ON n.oid = tbl.relnamespace
JOIN pg_am AS am ON am.oid = idx.relam
WHERE n.nspname = 'blasa_gis'
ORDER BY tbl.relname, idx.relname;

SELECT tbl.relname AS table_name, trg.tgname, trg.tgenabled,
       pg_get_triggerdef(trg.oid, true) AS definition,
       proc.prosecdef AS security_definer
FROM pg_trigger AS trg
JOIN pg_class AS tbl ON tbl.oid = trg.tgrelid
JOIN pg_namespace AS n ON n.oid = tbl.relnamespace
JOIN pg_proc AS proc ON proc.oid = trg.tgfoid
WHERE n.nspname = 'blasa_gis'
  AND NOT trg.tgisinternal
ORDER BY tbl.relname, trg.tgname;

SELECT count(*) AS ordinary_table_count
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'blasa_gis' AND c.relkind = 'r';

SELECT count(*) AS user_trigger_count
FROM pg_trigger AS trg
JOIN pg_class AS tbl ON tbl.oid = trg.tgrelid
JOIN pg_namespace AS n ON n.oid = tbl.relnamespace
WHERE n.nspname = 'blasa_gis' AND NOT trg.tgisinternal;
```

Expected comparison:

- Database `neondb`; PostgreSQL 18; PostGIS extension installed and full version reports 3.6.4.
- Exactly three ordinary tables: `source_snapshot`, `osm_feature`, `boundary_candidate`; three identity sequences are also expected.
- Geometry columns: `osm_feature.geom` is `geometry(Geometry,4326)` and `boundary_candidate.geom` is `geometry(MultiPolygon,4326)`.
- Constraint counts: 3 primary keys (`p`), 3 foreign keys (`f`), 11 CHECK constraints (`c`), 4 unique constraints (`u`), total 21. Inspect each definition against the migration, including the composite boundary feature/snapshot/layer FK and `osm_layer_name='boundaries'` check.
- Exactly 13 valid and ready indexes: B-tree constraint indexes and declared B-tree indexes, one GIN index on `osm_feature.tags`, and two GiST geometry indexes. Compare names and `pg_get_indexdef` output with the migration.
- Exactly five user triggers. Four source row/TRUNCATE append-only triggers must show `tgenabled = 'A'`; the boundary geometry/lineage trigger must be enabled (`'O'` under the migration's default). All trigger definitions must match; trigger functions must not be SECURITY DEFINER.

Any unexpected count, definition, owner, disabled trigger, or invalid index is a stop. Do not repair with ad hoc SQL. The migration does not configure runtime or ingestion grants; verify role ownership and privileges against the separate role plan before later ingestion.

## 5. Boundary lineage fixture

Run only after the migration's catalog checks pass and the target tables are still empty. Use a separate CLI-launched psql session, with the same explicit branch ID, project ID, database, migration role, `--ssl verify-full`, and no `--pooled` option:

```powershell
neon connection-string br-icy-haze-bgsfwcof `
  --project-id wild-lab-46439610 `
  --database-name neondb `
  --role-name $MigrationRole `
  --ssl verify-full `
  --psql -- -X -v ON_ERROR_STOP=1 -f .\db\validation\0001_boundary_lineage.sql
```

The fixture has its own `BEGIN` and final `ROLLBACK`; do not wrap it, remove either statement, or append a `COMMIT`. Expected rejected operations catch only SQLSTATE `23514`; any other SQLSTATE is an uncaught failure. If the fixture exits nonzero or the connection is lost, close the session and treat the result as uncertain. Do not rerun it until a new read-only inspection confirms the state.

After a successful fixture exit, open a new read-only session and verify all three table counts are zero:

```sql
SELECT 'source_snapshot' AS table_name, count(*) AS row_count
FROM blasa_gis.source_snapshot
UNION ALL
SELECT 'osm_feature', count(*) FROM blasa_gis.osm_feature
UNION ALL
SELECT 'boundary_candidate', count(*) FROM blasa_gis.boundary_candidate;
```

All counts must be zero because this validation begins on an empty foundation and does not ingest source data. PostgreSQL identity sequences can advance across rolled-back inserts; sequence gaps are expected and must not be “fixed” by resetting sequences. If rows remain, stop and investigate read-only; do not delete them.

## Unresolved conditions

- The procedure does not establish that the dedicated migration role has already been provisioned or granted schema-creation privileges. That must be separately confirmed; no role creation or grant is included here.
- Neon CLI output flags and connection behavior can change. Check local `neon connection-string --help` before any approved run; if its behavior cannot keep the URI out of terminal output and pin the branch/database/role, stop.
- Static review and this runbook do not prove PostgreSQL parsing or trigger behavior. Only the separately approved isolated-branch run and read-only verification can do that.
- The current validator is read-only and does not inspect constraints, indexes, or triggers; those require the post-migration catalog queries above.

## References

- [Neon CLI branches](https://neon.com/docs/cli/branches)
- [Neon CLI connection-string](https://neon.com/docs/cli/connection-string)
- [Neon CLI Postgres computes](https://neon.com/docs/cli/postgres)
- [Phase 2.5 database validation plan](phase-2.5-database-validation-plan.md)
- [Phase 2.6.2.1 lineage remediation](phase-2.6.2.1-lineage-remediation.md)
