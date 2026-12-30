# Phase 2.4.1 — Isolated Neon branch validation report

## Result: blocked before migration

The migration was **not executed**. The target branch could not be confirmed as separate from production, so the explicit stop condition was applied.

## Branch identity

- Neon project ID: `wild-lab-46439610` (non-secret identifier from the project configuration)
- Target branch name/ID: **unconfirmed**
- Production branch exclusion: **not verified**
- Direct, non-pooled connection identity: **not verified**

The local `.neon` project pointer names `production`; it is not evidence of an isolated target, and it was not changed. No connection string was requested or displayed.

## Access attempts

1. Read-only `neon branches list --project-id wild-lab-46439610` failed locally because the CLI could not open its credential-refresh lock under the local Neon configuration directory (`EPERM`). No branch data was returned.
2. Retried the same read-only branch listing using the existing local CLI authentication. The CLI could not reach the Neon authorization server to refresh the stored session (`fetch failed`) and terminated before returning branch data.

No alternative branch identity evidence was available. No Neon MCP connector was configured in this environment.

## Migration and database validation

| Check                                              | Result                                   |
| -------------------------------------------------- | ---------------------------------------- |
| Migration file reviewed as requested               | Not executed; no target branch confirmed |
| PostGIS availability on target                     | Not checked                              |
| Schema/tables/keys/constraints/indexes             | Not checked                              |
| Trigger definitions and enabled status in database | Not checked                              |
| Append-only behavior                               | Not tested                               |
| SHA-256 validation                                 | Not tested                               |
| Boundary layer restriction                         | Not tested                               |
| Boundary normalization/equality                    | Not tested                               |
| Transaction rollback                               | Not tested                               |
| Source data ingestion                              | None; zero rows were ingested            |

The migration file and environment configuration were not modified. No database connection was opened, no DDL or test SQL was sent, no OSM data was read for loading, and no credentials were printed or written.

## Required next step

Refresh Neon CLI authentication, then retry read-only branch discovery. If the CLI requests browser sign-in, complete it there. The branch list must identify a non-production branch by name and ID before obtaining that branch's **direct, non-pooled** connection through a secret-safe mechanism. Keep the application's existing `DATABASE_URL` unchanged. If an isolated branch still cannot be confirmed, stop without migration execution.

After identity is confirmed, apply only `db/migrations/0001_postgis_staging_foundation.sql` on that branch and run the controlled transactional checks from the approved validation plan. Do not ingest OSM features. Production remains out of scope.
