# Phase 2.6.3.1 — Migration role and privilege audit

## Status and scope

This is a static privilege audit of `db/migrations/0001_postgis_staging_foundation.sql`, the rollback-only fixture, the Phase 2.6.3 runbook, and Phase 2.5 role policy. No Neon or PostgreSQL connection was made; none of the SQL below was executed. This document recommends an operator verification, not role creation or a grant.

The migration is one transaction (`BEGIN` through `COMMIT`). It checks that PostGIS already exists, then creates schema `blasa_gis`, three tables, their identity sequences, two PL/pgSQL functions, constraints, indexes, five triggers, and comments. It does not create roles, grant privileges, create an extension, or ingest rows.

## Privileges required by this migration

The following are PostgreSQL object privileges or ownership requirements derived from the actual statements. Effective privileges can be direct or inherited; the audit should show which applies.

| Migration action                                               | PostgreSQL requirement                                                                                                                                                                                    | Applied to this migration                                                                                                                                                                                     |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Connect and run the transaction                                | Effective `CONNECT` on `neondb`; no special privilege for `BEGIN` or `COMMIT`                                                                                                                             | Needed to connect. `CONNECT` may already be inherited from `PUBLIC`; verify rather than assume.                                                                                                               |
| Query `pg_extension`                                           | Catalog visibility for the read-only PostGIS presence check                                                                                                                                               | The migration does not install or alter PostGIS.                                                                                                                                                              |
| Temporary tables                                               | No `TEMPORARY` privilege is required                                                                                                                                                                      | Do not grant it for this migration.                                                                                                                                                                           |
| `CREATE SCHEMA blasa_gis`                                      | Effective `CREATE` on database `neondb`                                                                                                                                                                   | Required because the schema is created by the migration. The executing role becomes schema owner.                                                                                                             |
| `CREATE TABLE`, identity columns, functions, indexes, comments | `CREATE` on `blasa_gis`; table/function ownership for subsequent alterations                                                                                                                              | The schema owner has the needed schema control. Tables, identity sequences, and functions are owned by the role that creates them; indexes follow their table ownership.                                      |
| Foreign keys                                                   | `REFERENCES` on referenced tables, or ownership of those tables                                                                                                                                           | The referenced snapshot/feature tables were created earlier in the same migration by the same role, so ownership satisfies this requirement.                                                                  |
| `CREATE FUNCTION ... LANGUAGE plpgsql`                         | `CREATE` on the destination schema, `USAGE` on language `plpgsql`, and `USAGE` on argument/return types                                                                                                   | Both functions return `trigger`; the migration role must be able to use the language. `plpgsql` and built-in trigger types are normally available, but verify local grants.                                   |
| Geometry column types and `ST_*` calls                         | `USAGE` on the schema and `geometry` type, and `EXECUTE` on the PostGIS routines referenced by the SQL; the PostGIS schema must be visible to the migration's `search_path` because names are unqualified | PostGIS must already be installed. The migration does not require ownership of the extension or privilege to install it. Check the extension schema, its grants, type/function privileges, and `search_path`. |
| `CREATE TRIGGER`                                               | `TRIGGER` on the table and `EXECUTE` on its trigger function                                                                                                                                              | The role owns the new tables and functions, which supplies the object-owner authority.                                                                                                                        |
| `ALTER TABLE ... ENABLE ALWAYS TRIGGER`                        | Ownership of the table (or equivalent owner-role authority)                                                                                                                                               | The migration role owns the table it alters.                                                                                                                                                                  |
| Primary keys, unique/check constraints, and indexes            | Table ownership for altering constraints/indexing; `CREATE` on schema for new indexes                                                                                                                     | The migration role creates and owns each table before adding these objects.                                                                                                                                   |

PostgreSQL grants `EXECUTE` on newly created functions to `PUBLIC` by default unless default privileges have been changed. The migration does not revoke that default. Its two functions are ordinary invoker-security trigger functions, not `SECURITY DEFINER`; they are intended to run through triggers. Whether the project's policy wants to revoke public execution should be a separately reviewed privilege decision. Do not change default privileges or function ACLs as an ad hoc part of this validation.

The relevant PostgreSQL rules are documented in [Privileges](https://www.postgresql.org/docs/18/ddl-priv.html), [CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html), and [CREATE TRIGGER](https://www.postgresql.org/docs/18/sql-createtrigger.html). Neon CLI's connection command accepts explicit branch, project, database, role, and SSL settings; see [Neon connection-string](https://neon.com/docs/cli/connection-string). These references do not establish the actual grants on BLASA's branch.

## Recommended migration-role design

Use a dedicated login role for this one-time validation, distinct from the Vercel application runtime role and any future ingestion role. Verify actual PostgreSQL attributes rather than treating a Neon Console role label or a name such as `neondb_owner` as proof of superuser status.

Recommended attributes and scope:

- `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOREPLICATION`, and `NOBYPASSRLS`.
- No membership in broad owner/admin roles and no role with `ADMIN` membership available to it. Avoid relying on `SET ROLE` to a broader role.
- Effective `CONNECT` on `neondb`.
- A temporary `CREATE` privilege on the `neondb` database, because `CREATE SCHEMA` is in the migration. This privilege is database-wide while held; PostgreSQL has no narrower grant that allows this role to create this not-yet-existing schema. A database owner/authorized grantor can revoke database `CREATE` after successful validation. Revoking it does not remove the schema or ownership of already-created objects.
- `USAGE` on the installed PostGIS schema and geometry type, plus `EXECUTE` on required PostGIS functions, only if the existing grants do not already provide these effective privileges. Do not grant extension ownership or permission to install extensions.
- The migration role owns `blasa_gis` and the objects created there. This leaves it with DDL authority inside this schema; keep its login credential out of the application. The role does not need `CREATEDB`, `CREATEROLE`, superuser, `CREATE` on other schemas, or table-level grants on unrelated schemas.

This is the practical least-privilege route while preserving the non-idempotent migration's own `CREATE SCHEMA` statement. Pre-creating the schema under another role would conflict with that statement and is not part of this plan. If the branch's Neon-managed role policy cannot grant database `CREATE` without elevating the migration role, stop and have an authorized Neon/database administrator review the supported role model; do not substitute a superuser or the application role.

### Separate roles after schema validation

Keep the three responsibilities distinct:

1. **Migration owner:** the dedicated role above, owning the schema and migration objects.
2. **Application runtime:** not an object owner; only `CONNECT`, schema `USAGE`, and minimum required reads. No DDL, trigger alteration, `TRUNCATE`, `UPDATE`, or `DELETE` on historical source tables.
3. **Future ingestion:** distinct from both roles; only approved `INSERT` and required identity/sequence privileges on `source_snapshot` and `osm_feature`. No `UPDATE`, `DELETE`, or `TRUNCATE`. Boundary review/update access is separately scoped.

The current API's `server/database.ts` reads `DATABASE_URL` and creates a small `pg.Pool` for Vercel. That remains the application runtime path; it must not be reused for migration. The migration itself creates none of these roles or grants. Do not ingest until role separation and effective privileges are verified. The Phase 2.5 validation plan contains the project policy details.

## Read-only operator checks

Run these only later, on the independently confirmed validation branch and with a role authorized to inspect role metadata. They are examples for verification; they have not been executed here. If `pg_auth_members` visibility is restricted, use an authorized role auditor rather than assuming no memberships.

### Session identity and role attributes

```sql
SELECT current_database() AS database_name,
       session_user AS login_role,
       current_user AS active_role,
       current_setting('role') AS set_role_state;

SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls, rolinherit
FROM pg_roles
WHERE rolname IN (session_user, current_user)
ORDER BY rolname;

SELECT member.rolname AS member_role,
       granted.rolname AS granted_role,
       m.admin_option, m.inherit_option, m.set_option
FROM pg_auth_members AS m
JOIN pg_roles AS member ON member.oid = m.member
JOIN pg_roles AS granted ON granted.oid = m.roleid
WHERE member.rolname IN (session_user, current_user)
ORDER BY member.rolname, granted.rolname;

WITH RECURSIVE membership_chain AS (
  SELECT m.member AS root_role_oid,
         m.roleid AS granted_role_oid,
         ARRAY[m.member, m.roleid] AS role_path,
         m.admin_option, m.inherit_option, m.set_option,
         1 AS depth
  FROM pg_auth_members AS m
  WHERE m.member IN (
    SELECT oid FROM pg_roles WHERE rolname IN (session_user, current_user)
  )
  UNION ALL
  SELECT chain.root_role_oid,
         m.roleid,
         chain.role_path || m.roleid,
         m.admin_option, m.inherit_option, m.set_option,
         chain.depth + 1
  FROM membership_chain AS chain
  JOIN pg_auth_members AS m ON m.member = chain.granted_role_oid
  WHERE NOT m.roleid = ANY (chain.role_path)
)
SELECT root.rolname AS starting_role,
       granted.rolname AS reachable_role,
       chain.depth, chain.admin_option, chain.inherit_option, chain.set_option
FROM membership_chain AS chain
JOIN pg_roles AS root ON root.oid = chain.root_role_oid
JOIN pg_roles AS granted ON granted.oid = chain.granted_role_oid
ORDER BY starting_role, depth, reachable_role;
```

The migration login must be non-superuser and not the runtime role. Review direct memberships, inherited capabilities, and role switching; `rolsuper = false` alone does not rule out broad inherited access.

### Effective database and schema privileges

```sql
SELECT current_database() AS database_name,
       has_database_privilege(current_user, current_database(), 'CONNECT') AS can_connect,
       has_database_privilege(current_user, current_database(), 'CREATE') AS can_create_schema,
       has_database_privilege(current_user, current_database(), 'TEMPORARY') AS can_create_temp;

SELECT n.nspname AS schema_name,
       pg_get_userbyid(n.nspowner) AS schema_owner,
       has_schema_privilege(current_user, n.oid, 'USAGE') AS has_usage,
       has_schema_privilege(current_user, n.oid, 'CREATE') AS has_create
FROM pg_namespace AS n
WHERE n.nspname IN ('public', 'blasa_gis')
ORDER BY n.nspname;
```

Before migration, no `blasa_gis` row is expected. Afterward, it should be owned by the migration role. `can_create_schema` should be true immediately before migration and false after the temporary database `CREATE` grant is revoked, unless an independently reviewed policy intentionally retains it.

### PostGIS extension, schema, type, language, and routines

```sql
SELECT e.extname, e.extversion,
       pg_get_userbyid(e.extowner) AS extension_owner,
       n.nspname AS extension_schema,
       current_setting('search_path') AS configured_search_path,
       has_schema_privilege(current_user, n.oid, 'USAGE') AS schema_usage,
       n.nspname = ANY (current_schemas(true)) AS schema_in_search_path
FROM pg_extension AS e
JOIN pg_namespace AS n ON n.oid = e.extnamespace
WHERE e.extname = 'postgis';

SELECT n.nspname AS type_schema, t.typname,
       has_type_privilege(current_user, t.oid, 'USAGE') AS type_usage
FROM pg_type AS t
JOIN pg_namespace AS n ON n.oid = t.typnamespace
WHERE t.typname = 'geometry';

SELECT n.nspname AS function_schema, p.proname,
       pg_get_function_identity_arguments(p.oid) AS arguments,
       has_function_privilege(current_user, p.oid, 'EXECUTE') AS can_execute
FROM pg_proc AS p
JOIN pg_namespace AS n ON n.oid = p.pronamespace
WHERE p.proname = ANY (ARRAY[
  'postgis_full_version', 'st_geometrytype', 'st_srid',
  'st_isvalid', 'st_equals', 'st_multi', 'st_isempty'
])
ORDER BY n.nspname, p.proname, arguments;

SELECT lanname,
       has_language_privilege(current_user, oid, 'USAGE') AS can_use_language
FROM pg_language
WHERE lanname = 'plpgsql';
```

The extension schema must be in `search_path` for the migration's unqualified PostGIS type/function references, or an authorized operator must resolve that configuration before execution. Do not change the extension schema, install PostGIS, or alter extension ownership during this validation.

### Object ownership after migration

```sql
SELECT c.relkind, c.relname AS relation_name,
       pg_get_userbyid(c.relowner) AS owner
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'blasa_gis'
  AND c.relkind IN ('r', 'S', 'i', 'I')
ORDER BY c.relkind, c.relname;

SELECT p.proname,
       pg_get_userbyid(p.proowner) AS owner,
       p.prosecdef AS security_definer,
       EXISTS (
         SELECT 1
         FROM aclexplode(COALESCE(p.proacl, acldefault('f', p.proowner))) AS acl
         WHERE acl.grantee = 0 AND acl.privilege_type = 'EXECUTE'
       ) AS public_execute
FROM pg_proc AS p
JOIN pg_namespace AS n ON n.oid = p.pronamespace
WHERE n.nspname = 'blasa_gis'
ORDER BY p.proname;
```

Expected: the `blasa_gis` schema, its three tables, three identity sequences, indexes, and two trigger functions are owned by the migration role. The existing PostGIS extension retains its existing owner. Review function ACL output: PostgreSQL's default `PUBLIC EXECUTE` behavior is separate from the requirement to create/attach triggers and should be an explicit security-policy decision.

## Runbook review

The Phase 2.6.3 runbook's branch-pinned Neon CLI commands, direct-by-default `connection-string` use, `--ssl verify-full`, process-only validator environment, explicit checksum comparison, `psql -X -v ON_ERROR_STOP=1`, no-retry rule, and read-only failure inspection are appropriate. Its role step already says to stop unless a dedicated non-superuser migration role and its permissions have been reviewed.

Before operator use, add this audit's role checks to that preflight checklist: verify the active/session role, no superuser or broad membership, effective database `CREATE` and PostGIS access, and the expected ownership. CLI/Neon labels must not be used as substitutes for PostgreSQL `rolsuper` and effective privilege checks. No command in the runbook should create or alter roles; the role/grant setup needs separate authorized review.

## Remaining risks and verdict

- Actual Neon role attributes, memberships, database ACLs, PostGIS schema grants, search path, and whether the dedicated role exists are unknown because this audit did not connect.
- A non-superuser can run the migration only if the effective database and PostGIS privileges above are sufficient. Do not infer this from the role name or Neon Console label.
- Database `CREATE` is necessarily database-wide while granted. Keep it temporary and revoke it after successful validation; preserve schema/object ownership for the migration role.
- The fixture and migration have not been server-executed. This audit does not validate their runtime behavior or authorize execution.

**Verdict: READY FOR OPERATOR ROLE VERIFICATION.** After the read-only checks establish the role, grants, extension access, and search path, the procedure can be reconsidered for a separately approved isolated validation. No production execution is authorized.
