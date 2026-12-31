# BLASA project decisions

## Existing technical and data decisions

- Keep the existing React, TypeScript, Vite, Tailwind, Vercel, Neon/PostGIS, and Python GIS architecture.
- Store geographic data in EPSG:4326; use EPSG:32629 for local metric analysis.
- Treat the OSM Casablanca commune representation as provisional. No authoritative commune boundary has been established.
- Treat OSM café features as mapped candidates, not a verified business census or demand measure.
- Preserve raw source files and reviewed outputs; generated outputs must be versioned and protected from accidental overwrite.
- Keep database migration, ingestion, production changes, and secret handling behind explicit approval gates.

## Current workflow decisions

- `pnpm dev:vercel` is the development command and must remain available.
- Root and API environment files may exist; their contents are not to be inspected in project-status work. Keep credentials server-side and out of Git.
- Never stage broadly while unrelated worktree changes or inaccessible temporary directories exist.
