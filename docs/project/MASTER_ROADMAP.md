# BLASA master roadmap

This roadmap distinguishes completed local work from production and data gates that remain open. Database changes, artifact publication, production configuration, and deployments require operation-specific approval.

## Completed work

- [x] **Phase 1 — Design system and application foundation:** five screens, responsive navigation, MapLibre basemap, theme support, local drafts, and Phase 1.2 stabilization are implemented. The app does not yet serve analytical results.
- [x] **Phase 2.0–2.5 — Data research, acquisition, quality review, and pipeline safeguards:** the PBF checksum and seven-layer record counts are documented; the provisional extent, null geometries, ambiguous records, and missing per-layer run manifests are recorded. Raw and reviewed datasets remain excluded from Git.
- [x] **Phase 2.6 review work — Migration and preflight preparation:** the staging migration, lineage fixture, dedicated-role audit, and read-only validator have received static reviews. This does not mean the migration was executed or OSM data ingested.
- [x] **Phase 3.1–3.2 — Local analysis engine and contract:** deterministic CLI, data-quality states, EPSG:32629 metric calculations, synthetic/reference tests, and versioned shared Zod contract are documented.
- [x] **Phase 3.3–3.4.2 — Serving research and artifact parity prototype:** the five local FlatGeobuf layers passed the recorded Python parity suite. Artifact loading is not in a Vercel API.
- [x] **Phase 3.5 — Vercel feasibility and delivery decision:** owner selected immutable, versioned GitHub Release assets. Local release preparation exists, but assets are not published and function bundle/runtime behavior is not verified.
- [x] **Git promotion to `main`:** the owner reported `a1066cd` on `main`; the corresponding Production deployment showed Ready, but both health functions returned `FUNCTION_INVOCATION_FAILED`.

## Current release blockers

- [ ] **Function packaging/runtime:** local fixes now emit built JS/declarations for `@blasa/shared` and correct the database route's import to the existing TypeScript module. Local import and app smoke checks pass, but neither Vercel function bundling nor a fresh Production deployment has verified the fix. Existing deployed 500 cause remains unconfirmed.
- [ ] **Release asset publication:** the owner approved publication and draft release `blasa-spatial-dataset-v3` exists, but asset upload failed before an HTTP response. The draft has no assets. Publish and verify the eight prepared assets before implementing an endpoint.

## Next work, in order

1. Build/inspect a local Vercel-compatible function bundle without pulling environment values. If clean, request owner approval to push the local runtime fix to `main` and trigger Production, then verify both health routes and review sanitized logs if either fails.
2. Review the exact prepared GitHub Release v3 files, OSM attribution and ODbL obligations; request approval to publish the immutable release. Confirm downloaded release bytes against the prepared checksums before implementing a consumer.
3. **Boundary and caveat policy:** retain a clearly provisional Commune de Casablanca extent unless authoritative reusable geometry, authority, identifiers, effective date, and reuse terms are verified. Never describe OSM as a complete café inventory or demand data.
4. **Analysis API:** after runtime and published-artifact gates pass, add a Node route using the existing shared Zod single-candidate v1 contract, exact immutable artifact version, verified checksums, module-scope load cache, and stable unavailable/error states. Keep the suitability score `null`.
5. **Compare contract/UI:** add a separate 2–3-candidate batch contract that pins a shared dataset version and one common radius/layer selection; keep mixed-radius comparisons metadata-only with an explicit warning. Then wire Explore/Evaluate/Compare without changing existing v1 semantics.
6. **Release validation:** test the deployed artifact load, cold/warm requests, 1–3 candidates, concurrency, corrupt/missing versions, response limits, UI flows, keyboard/accessibility behavior, and production error states.
7. **Database work remains separate:** validate the reviewed migration on the isolated Neon branch and review grants before any future ingestion. Do not use this gate to authorize production schema changes or OSM ingestion.

## Method and data constraints

- EPSG:4326 is source/storage CRS; EPSG:32629 is used for local metric analysis.
- Preserve source geometries, OSM identity, provenance, null-geometry counts, snapshot dates, and coverage limitations.
- Keep scores null until transparent indicators, weights, coverage, confidence, and validation are approved.
- Do not infer foot access from road proximity, demographic demand without valid demographic data, official boundaries from OSM candidates, or zero counts from missing data.
- Preserve the existing development command `pnpm dev:vercel`.

## Current local implementation update

- Shared-package build now emits `packages/shared/dist/index.js` and declarations; root build/typecheck/test/dev scripts compile the shared package first. `api/database-health.ts` imports the actual `server/database.ts` source. Direct Node import/handler smoke checks passed without connecting to a database. This is local evidence only and does not prove Vercel runtime behavior.
- Current local checks: 20 offline Node tests passed; root and web TypeScript checks, Vite build, targeted ESLint, and applicable Prettier checks passed. Vite still reports the existing large MapView chunk advisory. `pnpm` execution is still blocked by its global store lock in this environment. Prior full GIS suite: 47 passed; it was not rerun for these web/API packaging changes.
- UI/source caveats now explicitly identify the boundary as provisional, place labels as approximate centers, and local OSM candidate layers as not connected to the app. OSM data remains neither a complete café register nor market-demand evidence.
- Compare schema design and the exact pre-endpoint file list are documented in `docs/architecture/analytical-data-serving.md`. No API endpoint or artifact downloader has been added.
