# BLASA

BLASA is a location intelligence platform for evaluating café locations in Casablanca, Morocco. It supports decisions through transparent spatial indicators and does not predict business success.

## Architecture

The repository contains a React application in `apps/web`, Vercel functions in `api`, shared TypeScript schemas in `packages/shared`, and a server-only PostgreSQL connection module in `server`. Offline GIS preparation belongs in `scripts`. See [architecture](docs/architecture/ARCHITECTURE.md) and [data strategy](docs/gis-methodology/DATA_STRATEGY.md).

The stack uses React, TypeScript, Vite, Tailwind CSS, a shadcn/ui-style component foundation, Zod, PostgreSQL via `pg`, and Vercel Functions. MapLibre GL JS and Recharts are deferred until needed. Python 3.12, GeoPandas and Shapely are intended for offline processing.

## Prerequisites

Install Node.js 22.12 or newer and pnpm 10.18.3. Python 3.12 is needed only for offline GIS work. A Neon project is optional for the initial frontend and health check.

## Install and develop

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Open the URL printed by Vite. The page is a foundation placeholder. To run the frontend and Vercel functions together, use `pnpm dev:vercel` and open the URL printed by Vercel. The Vercel CLI may request login or project linking depending on your local setup.

```sh
pnpm build
pnpm typecheck
pnpm lint
pnpm format:check
```

## Health endpoint

`GET /api/health` returns HTTP 200 with `{"status":"ok","service":"blasa-api"}`. Other methods return 405. This checks the function runtime only and does not connect to the database.

## Environment variables

Copy `.env.example` to `.env.local` for local use. Vite reads files under `apps/web` by default, so place the public `VITE_APP_NAME` value in `apps/web/.env.local` if overriding the default. Vercel development can load root environment files. Keep `DATABASE_URL` in the server environment. Variables prefixed with `VITE_` are included in client code and must contain public values only.

## Neon and PostGIS

The repository is linked locally to the Neon production branch. Run `neon deploy` to apply the checked-in `neon.ts` configuration and refresh the local environment file. The local Vercel launcher loads `.env` and `.env.local` when present. The pooled `DATABASE_URL` is used by the server-side connection pool.

`GET /api/database-health` queries PostgreSQL's extension catalogs and returns 200 with the PostGIS availability and enabled flags when connected, or 503 when unavailable. The homepage displays the connection result. The regular `/api/health` endpoint remains independent of the database.

Use the existing Neon project and database `neondb`. Copy its pooled PostgreSQL connection string into `DATABASE_URL` in the local `.env.local` file. The connection pool is initialized on demand by `server/database.ts`. The basic health endpoint does not require a database.

In the Neon SQL editor, check availability:

```sql
SELECT name, default_version, installed_version
FROM pg_available_extensions
WHERE name = 'postgis';
```

If available and not installed, enable it in the target database using an account with the required privileges:

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
SELECT PostGIS_Version();
```

If no availability row is returned, check Neon’s supported extensions for the project’s PostgreSQL version. No schema or migration is created in Phase 0.

## Deploy to Vercel

Import the repository into Vercel as a project with the repository root as the root directory. The checked-in `vercel.json` installs with pnpm, builds the web application and serves `apps/web/dist`. Vercel discovers the functions under `api`. In Project Settings → Environment Variables, set `DATABASE_URL` to the pooled Neon connection string for the intended environment. Set `VITE_APP_NAME` if desired. Deploy on the Hobby plan if the project meets Vercel’s current plan terms. Confirm the homepage, `/api/health` and `/api/database-health` after deployment.

## Current limitations

There is no map, authentication, café dataset, spatial analysis or database schema yet. The health endpoint does not test database connectivity. Next, integrate the BLASA Figma design reference after it is provided, then define data sources and indicator methodology before implementing analysis.
