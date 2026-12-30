# BLASA — Project Overview and Architecture

This document describes the repository as it exists now: the application foundation, the work completed through Phase 2, how the data pipeline works, and what remains unverified. It is an implementation overview, not an approval to run a migration or ingest data.

## Product

BLASA is a location-intelligence decision-support application, initially focused on cafés in Casablanca, Morocco. Its intended purpose is to help users explore mapped locations, assess candidate locations, compare candidates and understand the sources and limitations behind indicators. It must not imply that mapped OSM features are a complete business register or that descriptive spatial indicators predict business success.

The intended study area is the **Commune de Casablanca**, but its boundary remains provisional. The Préfecture de Casablanca, Méchouar, prefectures d’arrondissement, arrondissements, Casablanca-Settat region and a possible wider metropolitan area are separate extents and must not be substituted for one another.

## Architecture at a glance

```mermaid
flowchart LR
  subgraph Browser[Browser]
    UI[React + TypeScript + Vite]
    Map[MapLibre GL JS]
    Local[Browser local storage\nDrafts, pins, theme]
    UI --> Map
    UI <--> Local
  end

  subgraph Vercel[Vercel deployment]
    Static[Static app\napps/web/dist]
    API[TypeScript Functions\napi/]
    Server[Server-only PostgreSQL pool\nserver/database.ts]
    Static --> UI
    API --> Server
  end

  subgraph Neon[Neon PostgreSQL]
    PG[(neondb)]
    GIS[PostGIS extension]
    PG --- GIS
  end

  Server -->|DATABASE_URL at server runtime| PG

  subgraph Offline[Offline GIS workflow]
    PBF[Versioned OSM PBF\ndata/raw/osm]
    Extract[PyOsmium extraction\nscripts/gis]
    Layers[Provisional GeoJSONL\ndata/processed]
    QA[Review artifacts and reports]
    PBF --> Extract --> Layers --> QA
  end
```

The GIS workflow is offline and does not sit in the deployed request path. The current frontend does not load these processed OSM files as production analysis data. The database migration is a reviewed schema definition; it must not be described as deployed until its execution is independently confirmed.

## Repository map

```text
apps/web/                 React application, styles, map, screens, UI tests
api/                      Vercel TypeScript functions
server/                   Server-only PostgreSQL pool and database helpers
packages/shared/          Shared Zod response schemas and inferred types
assets/design-references/ Original design tokens and supplied reference assets
data/raw/osm/             Preserved Geofabrik Morocco PBF snapshot
data/processed/           Provisional derived GIS layers and QA review outputs
scripts/gis/              Acquisition, extraction, validation, review and tests
docs/architecture/        Architecture and design handoff documentation
docs/data/                Phase 2 source, quality, boundary and database records
docs/gis-methodology/     Indicator and source-handling strategy
db/migrations/            Reviewed PostGIS staging migration definition
```

Raw source data and processed data are kept in separate directories. Large OSM files and generated processed layers are excluded from Git; scripts and documentation remain in the repository. The PBF has a read-only filesystem attribute locally, but that alone is not tamper-proof immutability. Its SHA-256 manifest is the integrity reference.

## Application and API

### Frontend

The frontend is a React 19, TypeScript and Vite application in `apps/web`. Tailwind CSS provides styling, Inter provides typography, and Lucide supplies icons. MapLibre GL JS renders the interactive map against a real OpenFreeMap basemap. The supplied design ZIP contributed SVG branding and semantic tokens; it did not contain a native Figma document. Reference example cafés and scores were not imported as real data.

The implemented screen areas are:

- **Explore:** map-first Casablanca exploration and search/navigation controls.
- **Evaluate:** candidate placement, coordinate entry and a selected analysis radius. These are inputs for future analysis, not completed spatial results.
- **Compare:** comparison of saved candidates, including a warning when radii differ.
- **Saved Analyses:** browser-local drafts with create, edit and save-as flows.
- **Methodology / Data Sources:** explanations of sources and limitations.

Light/dark theme preference, map camera state, pins and drafts are held in browser local storage. They do not sync between devices. There is no authentication. `mapLayers.ts` prepares a layer registry for future data; it does not imply that café or spatial-analysis layers are populated.

### API and database access

Vercel discovers TypeScript functions in `api/`. `GET /api/health` checks function runtime availability without requiring PostgreSQL. `GET /api/database-health` uses the server helper to check extension availability and whether PostGIS is enabled. The helper in `server/database.ts` lazily creates a small `pg` pool from the server-side `DATABASE_URL`; the browser bundle does not read this variable. The database health endpoint intentionally returns an unavailable response when the connection fails and does not reveal the connection string.

`packages/shared/src/index.ts` defines Zod response schemas shared by the API and app. The current API is health-oriented; it does not yet expose GIS features or run location analysis.

### Hosting configuration

`vercel.json` installs with pnpm, builds with `pnpm build` and serves `apps/web/dist`. Vercel functions are discovered under `api/`. The project has been configured for Node.js 22.x in Vercel according to the project work history. Deployment health and current Neon connectivity should still be verified in the target Vercel environment rather than inferred from repository configuration.

## GIS data workflow

### Source snapshot

The acquired source is a Geofabrik Morocco OSM PBF snapshot recorded in `docs/data/source-manifest.json`:

- Resolved snapshot URL: `morocco-261228.osm.pbf`.
- OSM replication timestamp: `2026-12-28T21:21:02Z`.
- File size: 245,450,531 bytes.
- SHA-256: `a95654f0084cc8f562d4a076e7731b2655d35f2fb5900322daa8c2cf42ed0be9`.
- License: ODbL 1.0; attribution is `© OpenStreetMap contributors`.

The snapshot covers Morocco. It does not itself define the BLASA study area. Keep the original PBF unchanged and use the dated URL and checksum when restoring it; the `latest` URL is mutable.

### Extraction and review

`scripts/gis/extract_candidates.py` uses PyOsmium to read OSM nodes, ways, relations and assembled areas. It preserves OSM primitive type and ID, original tags, category rule, relation members where available, source checksum and snapshot timestamp. It selects full features intersecting a rectangular WGS 84 envelope; it does not clip them. The envelope is an exploration extent, not an administrative boundary.

It writes separate provisional layers for cafés, roads/walking-related tags, transport, education, offices/commercial features, café-classification review and administrative boundary candidates. The review workflow in `review_quality.py` adds café candidate pairs, transport candidate pairs, spatial grids and provisional-subdivision summaries. It does not automatically merge records or certify a feature as an active business.

The seven source-layer files contain **61,583 rows** in total. These are tagged OSM representations, not unique businesses or ground-truth totals. Among notable limits:

- Cafés are selected by `amenity=cafe`; 694 rows do not establish current operation or complete café coverage.
- Transport has 838 possible-duplicate flags represented by 436 heuristic pairs; these are not confirmed duplicate groups.
- The road layer includes points, lines, polygons and null relation geometries. It has not been validated as a connected pedestrian graph.
- Offices/commercial rows mix individual POI features and land-use polygons.
- Boundary candidates include different administrative levels and are not official boundaries.

Metric QA calculations use EPSG:32629 (WGS 84 / UTM zone 29N), suitable locally around Casablanca. Source GeoJSON is stored/exchanged as EPSG:4326. Regional work should reassess projection suitability.

## Neon and PostGIS foundation

The intended database is Neon PostgreSQL database `neondb` with PostGIS. The reviewed migration `db/migrations/0001_postgis_staging_foundation.sql` defines schema `blasa_gis` and three tables:

1. `source_snapshot` — source URL, timestamps, license/attribution, manifest metadata and a checked SHA-256.
2. `osm_feature` — append-only OSM source observations, original IDs/types/tags, category, optional relation members and heterogeneous EPSG:4326 geometry.
3. `boundary_candidate` — provisional/rejected boundary registry with linked OSM features constrained to the `boundaries` layer and normalized geometry equality checks.

The migration includes restrictive foreign keys, source/category/snapshot uniqueness, B-tree, GIN and GiST indexes, and append-only triggers for historical source tables. Its status constraint does not allow `verified_official`. Triggers can still be overridden by table owners or superusers; a separate least-privilege runtime role is needed.

**Execution status:** the migration is a reviewed SQL file, not a verified live schema. No claim of table creation or migration success is made here. Before ingestion, validate it on the isolated Neon branch, verify actual constraints/indexes/triggers and PostGIS, and review runtime grants. Do not load OSM rows until that gate is complete.

## Phase history and current state

| Phase                                 | Work completed                                                                                                                                      | Current limit / next gate                                                                                             |
| ------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| 0 — Foundation                        | React/TypeScript/Vite, Tailwind, Vercel functions, server-side PostgreSQL pool and health endpoints established.                                    | Historical connectivity reports do not replace a current environment check. No app data tables are claimed.           |
| 1 — Design and UI                     | Design reference inspected; branding/tokens reused; responsive application screens, MapLibre map, themes, local drafts and navigation implemented.  | The map is a basemap and candidate UI; there is no real café inventory or analysis output.                            |
| 1.1–1.2 — QA and stabilization        | Draft lifecycle, coordinate entry, comparison radius warning, persistence, keyboard/mobile behavior and related regression coverage were addressed. | UI test results must be run in the current checkout before release.                                                   |
| 2.0 — Research                        | Source inventory, data strategy and quality-risk register documented.                                                                               | Source rights and coverage must be rechecked when acquiring optional datasets.                                        |
| 2.1 — Acquisition                     | Morocco OSM PBF acquired, hashed and extracted into provisional source layers.                                                                      | Extraction envelope is not an official Casablanca extent; output writers can overwrite derived files.                 |
| 2.2 — QA review                       | Boundary comparison, café review, transport review and spatial coverage artifacts produced.                                                         | Heuristics are review aids; mapped feature density is not demand or completeness.                                     |
| 2.3 — Boundary validation             | OSM candidates compared to published area figures; discrepancies and missing authority evidence documented.                                         | Commune boundary remains provisional; 384 km² municipal-plan figure is unreconciled.                                  |
| 2.4 — PostGIS foundation              | Three-table migration drafted and reviewed, with no ingestion design hidden in the migration.                                                       | Server-side parsing/execution remains a separate isolated-branch validation step.                                     |
| 2.4.1 — Branch validation preparation | A separate Neon validation branch was created in project history.                                                                                   | The on-disk validation report is an earlier blocked report. Branch creation alone does not prove migration execution. |

## Known limits before analytical release

1. Obtain an authoritative, reusable commune geometry with effective date and identifiers. Keep commune, prefecture, Méchouar, arrondissement units, region and any metro extent separate.
2. Assess OSM completeness and positional quality using an authorized local reference sample. Missing tags or mapped features cannot be interpreted as zero businesses.
3. Validate transport grouping and a pedestrian network before reporting stop counts, service access or walk-time results.
4. Separate point POIs from land-use polygons and define category-specific counting rules.
5. Validate the PostGIS migration on the isolated branch and implement least-privilege database roles before ingestion.
6. Review ODbL attribution/share-alike implications and each non-OSM source’s terms before combining or publishing data.
7. Keep indicators descriptive and comparable; do not create unsupported demand or commercial-success scores.

## Local development

Prerequisites are Node.js 22.x, pnpm 10.18.3 and (for offline GIS work) the Python dependencies listed in `scripts/gis/requirements.txt`.

```sh
pnpm install --frozen-lockfile
pnpm dev
```

The repository also defines `pnpm dev:vercel`, `pnpm build`, `pnpm typecheck`, `pnpm lint`, `pnpm format:check` and `pnpm test`. Vercel local development can load local environment files; keep database credentials server-side and out of documentation, source code and client-prefixed `VITE_` variables. The GIS scripts can read the local PBF and write derived artifacts, so run them only when intentionally preparing a new versioned output.

## Related documentation

- [Current repository README](../../README.md)
- [Architecture note](ARCHITECTURE.md)
- [Design handoff](DESIGN_HANDOFF.md)
- [Phase 2 source inventory](../data/phase-2-data-source-inventory.md)
- [Phase 2.1 acquisition report](../data/phase-2.1-acquisition-report.md)
- [Phase 2.2 quality decision](../data/phase-2.2-quality-decision.md)
- [Phase 2.3 boundary validation](../data/phase-2.3-boundary-validation.md)
- [Phase 2.4 PostGIS foundation](../data/phase-2.4-postgis-foundation.md)
