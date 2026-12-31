# BLASA Phase 2.6.3.2 — Dedicated Migration Role Feasibility Review

## Executive verdict

**Verdict: READY WITH CONDITIONS.** Neon documents a supported path for creating an ordinary PostgreSQL role with SQL; unlike Console/API-created roles and the default `neon roles create` mode, a SQL-created role is not automatically made a member of `neon_superuser`. The proposed migration can therefore run as a dedicated login role that is not a PostgreSQL superuser, does not own the database, and is not the Vercel runtime role. The role still needs temporary database-level `CREATE` to execute the migration's `CREATE SCHEMA` statement.

This is a feasibility assessment, not a live role audit. The stated `neondb_owner` membership and privilege facts below came from the request/context and were not independently queried. Whether the current branch role can create the dedicated role, grant the required database privileges, and reset its password remains an operator verification item. No SQL below was executed.

## Scope and evidence labels

Reviewed the actual migration, Phase 2.4 foundation document, Phase 2.6.3 procedure, Phase 2.6.3.1 privilege audit, `server/database.ts`, package scripts, and the standalone validator's file listing. The migration is one explicit transaction and creates `blasa_gis`, exactly three tables, their identity sequences, two trigger functions, indexes, constraints, five triggers, and comments. It does not create roles, grant privileges, install PostGIS, or ingest data.

**Directly verified from repository code:**

- The migration creates the schema and its objects as the executing role, so that role becomes their owner.
- The migration's PostGIS presence check reads `pg_extension`; it does not call `CREATE EXTENSION`.
- It references PostGIS types and functions without schema qualification, so the extension schema must be available through the session `search_path` as well as granted to the migration role.
- `server/database.ts` uses `DATABASE_URL` with a `pg.Pool` for the Vercel runtime. That is a separate connection path and is not suitable for the one-time migration.
- The Phase 2.6.3 runbook already pins the project and validation branch, uses a direct connection, requires certificate verification, and says to stop if a reviewed dedicated migration role is unavailable.

**Neon behavior verified in current provider documentation:**

- Neon has no PostgreSQL superuser login. `neon_superuser` is a provider role with elevated capabilities, not the PostgreSQL `rolsuper` attribute.
- Roles created in the Console/API or with the CLI's default/admin access receive `neon_superuser` membership. Roles created using SQL receive standard PostgreSQL privileges and are not automatically members of `neon_superuser`.
- Neon documents custom SQL role creation followed by password rotation with `neon roles reset-password`; that CLI command prints the generated password, so its output needs secret-safe handling.
- The default `neondb_owner` role owns the `neondb` database. Neon documents that its managed owner role can create roles; the current branch's effective role attributes and authorization were not checked here.

Sources: [Neon Postgres compatibility](https://neon.com/docs/reference/compatibility), [Neon CLI roles](https://neon.com/docs/cli/roles), [Neon security overview](https://neon.com/docs/security/security-overview), and [Neon migration and object ownership guidance](https://neon.com/docs/import/migrate-from-postgres).

## Feasibility and least-privilege design

Use a dedicated branch-local role, for example `blasa_phase2632_migrator`, created using SQL by an authorized Neon database role. Do not use the runtime credential, `neondb_owner`, a Console-created role, or `neon roles create` without an explicit non-admin access mode. A generic scoped `read_write` role is not suitable: the migration needs schema/object creation, and it should own the objects it creates.

The role should have:

- `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOREPLICATION`, `NOBYPASSRLS`, and `NOINHERIT`.
- No membership in `neon_superuser`, `neondb_owner`, the application runtime role, or any other broad role. It should not have a path to switch into a broad role.
- Effective `CONNECT` and temporary `CREATE` on database `neondb`.
- Effective `USAGE` on the installed PostGIS schema and geometry type, and `EXECUTE` on the migration's referenced PostGIS functions. Existing grants should be checked first; only missing minimum grants should be considered in a separately reviewed operator plan.
- No `TEMPORARY` grant requirement, no database ownership, no `CREATEDB`/`CREATEROLE`, no extension ownership, and no access to unrelated schemas.

The database `CREATE` privilege is necessarily database-wide for the migration's `CREATE SCHEMA blasa_gis`. PostgreSQL has no narrower privilege to create a schema that does not exist yet. Grant it only for the isolated validation window; after successful migration and review, an authorized grantor can revoke that database privilege. Revocation does not remove the schema or objects owned by the role. The role continues to have DDL control over `blasa_gis`, so keep its login secret separate from application configuration and do not use it for runtime traffic.

The SQL-created migration role is the creator and owner of `blasa_gis`, all three tables, identity sequences, indexes, and trigger functions. This avoids Neon `ALTER OWNER` limitations: the migration runs as the intended owner instead of creating objects under one owner and attempting to transfer them. The PostGIS extension remains owned by its existing role.

Keep three roles/responsibilities separate:

1. **Migration owner:** temporary database `CREATE`, owns this schema and migration objects.
2. **Runtime role:** distinct from schema owner; only approved application privileges. Existing Vercel code continues to read `DATABASE_URL`; do not change it for migration work.
3. **Future ingestion role:** separately designed after migration validation, with only approved insert and identity/sequence rights for source tables. It should not be the migration owner or runtime role.

The two migration trigger functions use default invoker security. PostgreSQL normally grants `EXECUTE` on new functions to `PUBLIC`; this migration does not revoke it. That ACL is a separate policy review item and should not be silently folded into role provisioning or the migration execution.

## SQL proposal — NOT EXECUTED

This is a proposal for an authorized operator to review and execute only after confirming the active branch and the grantor's effective authority. It contains no password. Do not substitute a Console/API/default-admin CLI role creation command.

```sql
BEGIN;

CREATE ROLE blasa_phase2632_migrator
  WITH LOGIN
       NOSUPERUSER
       NOCREATEDB
       NOCREATEROLE
       NOREPLICATION
       NOBYPASSRLS
       NOINHERIT;

GRANT CONNECT, CREATE ON DATABASE neondb
  TO blasa_phase2632_migrator;

COMMIT;
```

This role creation path creates an ordinary SQL role without automatic `neon_superuser` membership according to Neon documentation. The currently reported `neondb_owner` membership in `neon_superuser` is not itself proof that the active login has the PostgreSQL `CREATEROLE` attribute; PostgreSQL role attributes and Neon role memberships are distinct. Confirm execution authority before any role DDL.

After SQL role creation, Neon documents `neon roles reset-password <role> --project-id <project-id> --branch <branch-id>` as a password provisioning path. It prints the generated password. If separately approved, run it only in a private, non-transcribed terminal; capture the result directly into an approved secret manager or protected process environment without echoing it or placing it in shell history, `.env` files, source, or documentation. If the output cannot be kept secret, stop and use another reviewed credential path. This password operation was not performed.

The above SQL omits PostGIS grants intentionally: first inspect effective privileges. The migration should stop if the extension schema is not on `search_path` or the role lacks minimum PostGIS access; do not grant extension ownership or `CREATE` on the extension schema as a shortcut.

## Read-only operator verification queries — NOT EXECUTED

Run only later against the independently confirmed validation branch, with an authorized auditor. Catalog visibility may be restricted; inability to inspect memberships or ACLs is inconclusive and is a stop condition. These queries do not prove branch identity by themselves; use Neon project/branch metadata separately as specified in the Phase 2.6.3 runbook.

### Session and PostgreSQL role attributes

```sql
SELECT current_database() AS database_name,
       session_user AS login_role,
       current_user AS active_role,
       current_setting('role') AS role_setting;

SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls, rolinherit
FROM pg_roles
WHERE rolname IN (session_user, current_user, 'blasa_phase2632_migrator');
```

The migration session should be logged in directly as the dedicated role (`session_user` and `current_user` should identify it), and `rolsuper`, `rolcreatedb`, `rolcreaterole`, `rolreplication`, and `rolbypassrls` should all be false. Do not rely on a Neon Console label or role name as evidence for `rolsuper`.

### Membership and broad-role access

```sql
SELECT member.rolname AS member_role,
       granted.rolname AS granted_role,
       m.admin_option, m.inherit_option, m.set_option
FROM pg_auth_members AS m
JOIN pg_roles AS member ON member.oid = m.member
JOIN pg_roles AS granted ON granted.oid = m.roleid
WHERE member.rolname = 'blasa_phase2632_migrator'
   OR granted.rolname = 'blasa_phase2632_migrator'
ORDER BY member.rolname, granted.rolname;

SELECT pg_has_role('blasa_phase2632_migrator', 'neon_superuser', 'MEMBER')
         AS can_reach_neon_superuser,
       pg_has_role('blasa_phase2632_migrator', 'neondb_owner', 'MEMBER')
         AS can_reach_database_owner;
```

Expected: no memberships for the migration role and both `can_reach_*` values false. If a provider role is absent or catalog access is restricted, record that check as unavailable, not false. The recursive membership inspection in [Phase 2.6.3.1](phase-2.6.3.1-migration-role-audit.md) may be used by an authorized role auditor to inspect transitive membership options.

### Database privilege and owner

```sql
SELECT d.datname,
       pg_get_userbyid(d.datdba) AS database_owner,
       has_database_privilege('blasa_phase2632_migrator', d.oid, 'CONNECT') AS can_connect,
       has_database_privilege('blasa_phase2632_migrator', d.oid, 'CREATE') AS can_create_schema,
       has_database_privilege('blasa_phase2632_migrator', d.oid, 'TEMPORARY') AS can_create_temp
FROM pg_database AS d
WHERE d.datname = 'neondb';
```

Before migration, `CONNECT` and `CREATE` must be true; `TEMPORARY` is not required. Confirm the migration role is not the database owner. After successful migration and any approved revocation, `CREATE` should be false while schema/object ownership remains with the migration role.

### PostGIS schema, type, function and language access

```sql
SELECT e.extname, e.extversion,
       pg_get_userbyid(e.extowner) AS extension_owner,
       n.nspname AS extension_schema,
       n.nspname = ANY (current_schemas(true)) AS schema_in_search_path,
       has_schema_privilege('blasa_phase2632_migrator', n.oid, 'USAGE') AS schema_usage
FROM pg_extension AS e
JOIN pg_namespace AS n ON n.oid = e.extnamespace
WHERE e.extname = 'postgis';

SELECT n.nspname AS type_schema, t.typname,
       has_type_privilege('blasa_phase2632_migrator', t.oid, 'USAGE') AS type_usage
FROM pg_type AS t
JOIN pg_namespace AS n ON n.oid = t.typnamespace
WHERE t.typname = 'geometry';

SELECT n.nspname AS function_schema, p.proname,
       pg_get_function_identity_arguments(p.oid) AS arguments,
       has_function_privilege('blasa_phase2632_migrator', p.oid, 'EXECUTE') AS can_execute
FROM pg_proc AS p
JOIN pg_namespace AS n ON n.oid = p.pronamespace
WHERE p.proname = ANY (ARRAY[
  'postgis_full_version', 'st_geometrytype', 'st_srid',
  'st_isvalid', 'st_equals', 'st_multi', 'st_isempty'
])
ORDER BY n.nspname, p.proname, arguments;

SELECT lanname,
       has_language_privilege('blasa_phase2632_migrator', oid, 'USAGE') AS can_use_language
FROM pg_language
WHERE lanname = 'plpgsql';
```

The extension must already exist. Check all matching PostGIS overloads used by the migration, not just the function names listed above. An absent extension row, unavailable catalog evidence, false required privilege, or schema not in the migration session's `search_path` is a stop condition.

### Expected object ownership after migration

```sql
SELECT n.nspname AS schema_name,
       pg_get_userbyid(n.nspowner) AS schema_owner
FROM pg_namespace AS n
WHERE n.nspname = 'blasa_gis';

SELECT c.relkind, c.relname AS relation_name,
       pg_get_userbyid(c.relowner) AS owner
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'blasa_gis'
  AND c.relkind IN ('r', 'S', 'i', 'I')
ORDER BY c.relkind, c.relname;

SELECT p.proname, pg_get_userbyid(p.proowner) AS owner,
       p.prosecdef AS security_definer
FROM pg_proc AS p
JOIN pg_namespace AS n ON n.oid = p.pronamespace
WHERE n.nspname = 'blasa_gis'
ORDER BY p.proname;
```

Expected owner: `blasa_phase2632_migrator` for the schema, three tables, three identity sequences, their indexes, and both trigger functions. PostGIS extension ownership remains unchanged. Compare names/counts and definitions to the migration and Phase 2.6.3 post-migration checks; ownership alone does not establish structural correctness.

## Failure handling and transaction boundary

- Role creation and its database grants should be one reviewed transaction. If any statement fails before commit, stop and inspect role/catalog state read-only; do not blindly repeat role creation or grants.
- The proposed role has no password in the SQL. Provision its login credential separately with a secret-safe, branch-specific process. Never put a generated password in SQL history, repository files, chat, shell transcripts, or terminal logs.
- If the role cannot be created as a standard SQL role without broad membership, or the existing `neondb_owner` cannot create/grant it under the actual Neon project policy, stop for Neon administrator review. Do not use superuser-like access as a fallback.
- For the later migration execution, preserve the migration's own `BEGIN`/`COMMIT`, use the already documented direct TLS-verified validation connection and `psql -X -v ON_ERROR_STOP=1`, and run only after a separate approval. Never retry a failed/uncertain non-idempotent migration; inspect state read-only and request a new review.
- After successful isolated validation, revoke temporary database `CREATE` from the migration role only after confirming migration completion. Do not drop the role or transfer ownership as part of this feasibility review.

## Readiness checklist and remaining risks

Before the migration runbook can be used, an operator must establish all of the following on the isolated validation branch:

1. The project, branch ID, parent, database and direct endpoint are independently confirmed through Neon metadata; production is excluded.
2. The migration role exists on that branch, can log in, is a standard non-superuser role, has no broad memberships, and is not the runtime or database owner role.
3. Its effective database privileges are exactly sufficient: `CONNECT`, temporary `CREATE`, and existing minimum PostGIS access; no unnecessary `TEMPORARY`, database creation, role creation, or unrelated schema privileges.
4. The role's session `search_path` resolves the existing PostGIS schema and required routines.
5. The expected migration checksum is rechecked and schema/table absence is rechecked immediately before any separately approved migration execution.
6. The role credential and direct connection are handled without terminal transcripts, persistence in project env files, or exposure in command output.

Unresolved: actual role attributes, membership graph, ACLs, PostGIS grants/search path, SQL role-creation authority, branch state, and CLI secret-capture behavior were not queried or tested. Neon CLI password reset prints the credential; that operational output-handling requirement must be addressed before the role can be considered ready. The Phase 2.6.3 runbook remains manually gated and should be updated only in a later separately scoped change if the operator wants these exact role checks incorporated there.

## Change and execution record

- File created: `docs/data/phase-2.6.3.2-migration-role-feasibility.md`.
- Migration, fixture, runtime code, scripts, and environment files were not modified.
- No database connection, role change, SQL execution, migration, fixture run, or data operation occurred.
- No tests requiring database access were run. Formatting and repository diff checks are reported in the completion summary.
- No Git staging, commit, or push was performed.
