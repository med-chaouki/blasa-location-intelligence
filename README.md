# BLASA

BLASA is a location-intelligence decision-support application, initially focused on cafés in Casablanca, Morocco. It is designed to help users explore mapped locations, evaluate and compare candidate locations, and understand the methods and limits behind spatial indicators. It does not predict business success.

The current application includes Explore, Evaluate, Compare, Saved Analyses and Methodology/Data Sources screens, a MapLibre GL JS basemap, light and dark themes, and browser-local draft and preference storage. Candidate coordinates and radii are UI inputs; they are not completed spatial analysis. No fabricated café inventory or scores are presented as production results.

## Architecture and project status

See [Project Overview and Architecture](docs/architecture/PROJECT_OVERVIEW.md) for the full repository map, system diagram, data workflow, phase history and remaining gates. The concise [architecture index](docs/architecture/ARCHITECTURE.md) links to implementation details.

The stack is React, TypeScript, Vite, Tailwind CSS, MapLibre GL JS, Vercel TypeScript Functions, shared Zod schemas, and PostgreSQL access through `pg`. Offline geospatial preparation uses Python and the dependencies in `scripts/gis/requirements.txt`.

The Casablanca study boundary remains provisional. The acquired OSM snapshot and derived candidate layers are documented in `docs/data/`; OSM rows are not verified business totals. `db/migrations/0001_postgis_staging_foundation.sql` is a reviewed empty-schema migration definition. Do not infer from its presence that it has been applied or that OSM data has been ingested.

## Prerequisites

- Node.js 22.x
- pnpm 10.18.3
- Python for offline GIS workflows

## Install and run

```sh
pnpm install --frozen-lockfile
pnpm dev
```

To run the Vercel development server with its functions:

```sh
pnpm dev:vercel
```

The MapLibre basemap requires WebGL and internet access. Database credentials belong only in server-side environment configuration. Do not put them in source code, docs or `VITE_` variables.

## Checks

```sh
pnpm build
pnpm typecheck
pnpm lint
pnpm format:check
pnpm test
```

`GET /api/health` checks function runtime availability without PostgreSQL. `GET /api/database-health` checks PostgreSQL/PostGIS connectivity and can return unavailable when the configured server-side connection cannot be reached.

## GIS data

Raw source snapshots are stored separately from derived outputs. The acquisition report, source manifest, data dictionary, quality findings, boundary decision and PostGIS design are indexed under [`docs/data`](docs/data/phase-2-data-source-inventory.md). Do not treat the provisional map extent as an official commune boundary or OSM density as real-world demand.
