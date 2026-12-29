# Architecture

The Vite application in `apps/web` produces static assets. Vercel discovers TypeScript functions under `api` and serves them alongside the frontend. Shared Zod schemas and inferred types live in `packages/shared`. The root server module provides a lazily initialized PostgreSQL pool for future functions.

The workspace uses pnpm to manage dependencies and the lockfile. The frontend uses a minimal Tailwind and shadcn/ui component foundation. MapLibre and Recharts will be added when their workflows are designed.

The API uses REST endpoints. The health function reports runtime availability without requiring Neon. Database queries and spatial operations are future work. PostGIS availability must be checked in the target Neon database.

Python 3.12 is reserved for offline GIS preparation using GeoPandas and Shapely. It is outside the deployed request path. Raw and processed data remain separate from small, documented samples.

Deploy the repository root to Vercel. The build outputs static assets to `apps/web/dist`. Server environment variables are read at runtime. The frontend uses only public Vite variables.
