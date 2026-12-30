# BLASA architecture

This page is the short architecture index. For the current implementation, data workflow, completed phases and remaining gates, see [Project Overview](PROJECT_OVERVIEW.md).

## Runtime architecture

- `apps/web` is the React, TypeScript and Vite browser application. It renders the MapLibre map and user interface; local drafts and preferences stay in browser storage.
- `api` contains Vercel TypeScript functions. The API health route does not require a database. The database health route uses the shared server helper.
- `server/database.ts` creates a lazy `pg` pool from server-only `DATABASE_URL`. Database credentials must never enter client-side `VITE_` variables.
- `packages/shared` contains Zod response schemas and inferred TypeScript types shared between the app and API.
- `vercel.json` builds the frontend into `apps/web/dist`; Vercel discovers functions under `api`.

## Offline geospatial workflow

`data/raw/osm/` holds the versioned source snapshot. `scripts/gis/` contains acquisition, extraction and review code. Derived candidate layers and quality-review artifacts live under `data/processed/`. This workflow is not part of the Vercel request path. The Casablanca study boundary remains provisional, and no current layer should be described as a complete business inventory or authoritative administrative dataset.

## Database status

`db/migrations/0001_postgis_staging_foundation.sql` defines an empty PostGIS staging schema. It is a reviewed migration definition; this document does not claim that it has been executed or that source data has been ingested. See the [Phase 2.4 foundation record](../data/phase-2.4-postgis-foundation.md) and the [Project Overview](PROJECT_OVERVIEW.md) for the current validation status.
