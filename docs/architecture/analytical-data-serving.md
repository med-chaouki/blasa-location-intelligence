# Phase 3.3–3.5 — Analytical data serving architecture

## Decision

**Do not add an analysis endpoint or select a production serving architecture yet.** Option A (offline, versioned artifacts consumed by a TypeScript API) remains the leading hypothesis. Phase 3.4.1 established that a one-layer local prototype is feasible, but the production gate still requires all-layer parity, artifact delivery, and API/runtime evaluation.

The current Python CLI is the correctness reference. It does not imply that counts, buffers, or candidate results can be precomputed. Candidate coordinate, requested layers, and radius must remain dynamic. Offline work may validate/project geometries, preserve provenance, build bounding boxes/index inputs, and calculate stable quality summaries.

## Current evidence

- Vercel config builds `apps/web/dist`; current API handlers are TypeScript Node functions. There is no Python function config, analysis endpoint, caching layer, or data artifact packaging rule.
- GIS dependencies are `osmium 4.4.0`, `shapely 2.2.0`, and `pyproj 3.8.0`; the spatial engine is Python. Shared v1 Zod request/response/error contracts exist.
- Seven GeoJSONL layers total 61,583 rows. The five analysis files total 60,667 rows and about 38 MB on disk, dominated by the 34.4 MB roads file. The files are under `data/processed/`, excluded by `.gitignore`; they are not deployable assets in the current source checkout.
- Uninstrumented Windows benchmark for all five layers: load plus hashing about 12.15 s; one candidate / 1,000 m analysis about 17.58 s; two more candidates about 22.72 s; three candidate total about 40.29 s. The engine currently reparses and projects source geometries for each candidate. These are one-run local observations, not production SLOs.
- Memory peak was not measured. A `tracemalloc` run across six analyses was stopped because the instrumentation and repeated work were too slow.
- Before Phase 3.4.1, the environment had no TypeScript artifact reader or Python FlatGeobuf writer. The local prototype now pins `flatgeobuf` 4.8.0, `jsts` 2.12.1, and `proj4` 2.23.1 in the workspace, plus `pyogrio` 0.13.0 in the GIS requirements. The Python wheel reports GDAL 3.12.4. No Vercel endpoint or runtime dependency on the artifact has been added.
- A real CLI run has per-layer hashes/extents and reports 19 null geometries as data gaps. An available layer with zero matches is distinct from a missing layer.

## Alternatives

| Strategy                                                                                            | Latency and memory                                                                                                                              | Deployment and operations                                                                                                                                             | Data updates / correctness                                                                                                        | Assessment                                                                                                               |
| --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| A. Offline preprocessing into indexed, versioned artifacts; TypeScript API computes dynamic results | Could remove repeated parsing/projection and use bounding-box selection. Runtime memory and exact query latency are unknown until prototype.    | Fits the current Node API, but requires a reliable reader/index, artifact delivery, and deployment packaging. Current ignored files cannot simply be assumed present. | Rebuild from immutable source snapshots; include source hashes, CRS, quality counts, and schema version. Must pass Python parity. | Leading hypothesis only; not recommended for production until prototype passes. Never precompute radius-specific counts. |
| B. TypeScript analysis over raw GeoJSONL                                                            | With current roughly 38 MB files, every cold process must load/parse data and project/index it. Repeated candidate requests need a cache/index. | Few runtime languages, but requires packaging/deploying ignored data and introducing a geometry/index dependency. Cold-start work remains substantial.                | Raw source remains canonical; duplicated TypeScript geometry semantics can diverge from Python reference.                         | Not recommended as-is.                                                                                                   |
| C. Separately hosted Python analysis service                                                        | Can keep Shapely/PyProj and preload/cache spatial indexes; candidate computation stays dynamic. Network hop and service cold start apply.       | New service, deployment, monitoring, authentication, availability, cost, and data synchronization. Not provisioned or priced here.                                    | Rebuild/reload versioned data snapshot; Python remains the reference implementation.                                              | Technically straightforward, operationally disproportionate before traffic/latency needs are established.                |

## Vercel considerations

Current official docs describe Node.js and Python runtimes; Hobby functions have a 2 GB maximum memory and 300-second maximum duration under current Fluid Compute limits. Python function bundles have a 500 MB uncompressed size limit, compared with 250 MB for Node.js. These ceilings do not establish acceptable latency, cold-start behavior, data availability, or cost for BLASA. See [function limits](https://vercel.com/docs/functions/limitations), [Python runtime](https://vercel.com/docs/functions/runtimes/python), and [runtime selection](https://vercel.com/docs/functions/runtimes).

Changing an API route to Python could technically reduce porting, but it would create a mixed-runtime app and still need data packaging, startup/index memory measurement, and cache/version behavior. A separately hosted service adds an external operational dependency. No hosting costs were quoted because no provider/plan/design was selected.

## Phase 3.4.1 prototype result: one-layer feasibility passed

A local-only café prototype now writes an indexed FlatGeobuf artifact from the real, unchanged `cafes.geojsonl`. FlatGeobuf's TypeScript reader performs an indexed rectangle query; JSTS computes exact full-geometry distance after candidate selection; proj4 transforms runtime WGS84 candidate coordinates to EPSG:32629. Bbox hits are never counted directly.

Verified source and artifact facts:

- Source: 694 café features, 675 Point/node records and 19 Polygon/way records. All 694 geometries passed the existing loader's validity/range checks; no null, empty, invalid, malformed, or unsupported records were observed for this layer. Snapshot timestamp: `2026-12-28T21:21:02Z`; source SHA-256: `43021550f95f477e4e9b8e6429b9b9813c8f047916f344652688117605a46d13`.
- One mixed-geometry FlatGeobuf layer with type `Unknown` was written in EPSG:32629. OSM type/id, category, and the complete normalized source-properties JSON are retained. The artifact has a FlatGeobuf packed Hilbert R-tree and a separate JSON manifest with source hash/date/counts, geometry/exclusion counts, CRS transformation, generator script checksum, tool versions, and artifact checksum.
- Artifact file: `.local-artifacts/phase-3.4.1/cafes-v6/cafes.fgb` (ignored, local derived output); 694 features; 384,840 bytes; SHA-256 `fd08b8b287ddba4b6d830081393f35502811915b101d4e7bc9e454b2476ae34c`. Separate v2–v6 builds produced the same binary checksum. The build refuses to reuse an existing version directory.
- The query first asks the index for a candidate square and then applies JSTS distance `<= requested radius` to full geometries. For globally correct nearest distance when there is no requested-radius match, it expands the indexed search until each source category has a provable nearest within the search square or the search square covers the manifest's full geometry extent. The nearest result is never inferred from a bbox hit alone. `bboxCandidateCount` and `indexSearchRadiusM` describe that final index window; exact match counts still use only the requested `radiusM`.
- The 1 km query at `(-7.62, 33.59)` returned 162 bbox candidates and 145 exact within-radius OSM representations; nearest café geometry was 138.55 m. These are source snapshot observations, not verified business totals or demand.
- Seven real candidate/radius combinations matched the Python engine's exact included-feature counts and nearest distance rounded to 0.01 m, including a 50 m zero-match case that still returned the same 138.55 m global nearest distance. Tested radii were 50, 250, 500, 750, 1,000, and 2,000 m. Synthetic TypeScript tests cover exact radius inclusion, just-outside exclusion, polygons, multipart lines, deterministic results, input failure, and a bbox hit whose exact geometry is outside the radius. Python writer tests cover null, empty, invalid, unsupported, and malformed exclusions and existing-output refusal.
- For the 50 m zero-match case, adaptive nearest search used a 200 m index window and returned 3 bbox candidates; the exact count at the requested radius stayed zero.
- For the 50 m zero-match case, adaptive nearest search used a 200 m index window and returned 3 bbox candidates; the exact count at the requested radius stayed zero.
- Road clipping was not ported or evaluated in this prototype. Do not infer pedestrian accessibility from these café results.

Local artifact generations measured about 3.4–4.1 seconds and produced 384,840 bytes versus a 356,026-byte source file (about 8.1% larger). The latest Node load plus checksum sample was 13.8 ms with an observed RSS delta of about 0.4 MB (earlier sample: 18.9 ms / 0.9 MB). For the 1 km/145-match case, the latest index selection and exact JSTS times were about 4.8 ms and 3.6 ms; five-query means were about 3.1 ms and 2.3 ms. A prior run measured up to 43 ms and 75 ms for a 2 km case. These single-machine timings are noisy observations, not production latency or memory commitments. FlatGeobuf query iteration can cost more than a simple tree lookup because this reader parses selected features from the indexed byte stream.

The selected packages are ESM-compatible with the repository's Node 24 runtime and built-in TypeScript declarations. FlatGeobuf is BSD-3-Clause, JSTS offers EPL-1.0 or EDL-1.0, and proj4 is MIT. JSTS's release cadence is slower than the other packages, so pinning and parity regression tests remain important. Pyogrio documents FlatGeobuf support and mixed geometry writing using `geometry_type="Unknown"`; null geometries are recorded in the manifest and excluded from indexed geometry output because the spatial-indexed format path does not support them. The artifact manifest carries OSM attribution and the ODbL 1.0 license reference; [OpenStreetMap's copyright page](https://www.openstreetmap.org/copyright) requires credit to OpenStreetMap and its contributors and links to the license details. References: [FlatGeobuf TypeScript API](https://flatgeobuf.org/src/ts/), [FlatGeobuf format and FAQ](https://flatgeobuf.org/), [Pyogrio FlatGeobuf support](https://pyogrio.readthedocs.io/en/latest/introduction.html), [JSTS](https://github.com/bjornharrtell/jsts), and [proj4](https://www.npmjs.com/package/proj4).

The prototype is not a production artifact pipeline. `data/processed` and `.local-artifacts` are not currently deployable application assets. The API has no artifact cache, version rollout, or missing/corrupt-artifact endpoint behavior. A zero-match result is distinct from missing source only while the verified manifest is available; missing/corrupt artifacts must remain an operational unavailable state, not zero. Empty-source artifact publication is not implemented; source availability and no-usable-geometry status must be handled before spatial querying.

Rebuild and query using a new output version (never reuse a populated output directory):

```powershell
.\.venv\Scripts\python.exe scripts/gis/build_cafe_flatgeobuf.py --output-dir .local-artifacts/phase-3.4.1/cafes-v7
node --experimental-strip-types scripts/gis/query_cafe_flatgeobuf.ts --artifact-dir .local-artifacts/phase-3.4.1/cafes-v7 --longitude -7.62 --latitude 33.59 --radius-m 1000
.\.venv\Scripts\python.exe scripts/gis/verify_cafe_flatgeobuf_parity.py --artifact-dir .local-artifacts/phase-3.4.1/cafes-v7
```

The next evidence gate is to prototype each remaining layer, especially lines/road clipping separately, compare all indicators to the Python reference across synthetic and real cases, establish a generated-artifact delivery/cache strategy for Vercel, and run repeated representative benchmarks. Only then decide whether option A is production-suitable.

## Phase 3.4.2 result: local all-layer parity prototype

Phase 3.4.2 adds a separate all-layer artifact set and TypeScript consumer. It does not replace the 3.4.1 café-only prototype or establish a production serving decision.

- The generator reads the five existing GeoJSONL analysis layers and writes versioned `cafes.fgb`, `education.fgb`, `offices-commercial.fgb`, `transport.fgb`, and `roads.fgb` files plus one `manifest.json` into a new, previously absent output directory. It refuses an existing version directory and builds into a sibling staging directory before renaming the completed set.
- The validated local artifact set is `.local-artifacts/phase-3.4.2/dataset-v3/` (ignored by Git). Its five FGB files total about 37.9 MB. It contains 60,648 geometries with usable source geometry: cafés 694, education 539, offices/commercial 2,211, transport 1,991, roads 55,213. The source rows remain 60,667 across these five layers; transport has 3 null geometries and roads has 16. These excluded geometries remain in the source files and in manifest counts, not in spatial artifacts.
- Each layer manifest entry records source relative path, source SHA-256, source snapshot time, source row and usable-geometry counts, exclusions, source CRS, OSM attribution/license, projected bounds, geometry-type counts, category list, artifact size and SHA-256. The set manifest records schema version, dataset version, analysis CRS, generator checksum and toolchain. Property JSON and category values are ASCII-escaped JSON strings in FlatGeobuf fields; TypeScript parses them back to preserve non-ASCII names/tags across the Python/GDAL/FlatGeobuf boundary. The human-readable JSON manifest remains UTF-8.
- All five artifacts store projected geometry in EPSG:32629 with the original source properties/OSM identity retained. FlatGeobuf's packed Hilbert R-tree supplies bounding-box candidates only. TypeScript transforms the candidate from EPSG:4326 and then calculates exact projected full-geometry distance for POI-like layers. Counts are by source category and include OSM representations, not verified businesses.
- The roads layer returns the sum of mapped line length clipped to the requested metric circle. It uses JSTS buffer with 16 segments per quadrant to match Shapely's default `Point.buffer` approximation, followed by full-geometry line/polygon intersection. Valid points and polygons present in the broad roads source layer are excluded from the line-length indicator and reported through `unsupportedForRoadLengthCount`; the 16 null geometries remain in source exclusion metadata. This is mapped line length, not walking accessibility, routability, or service quality.
- The local reference harness compared all five layers across four real candidate/radius cases (20 layer-case comparisons). Count-by-category results matched; nearest-by-category results matched for all four non-road layers; road clipped lengths matched Python/Shapely within 0.02 m in all four cases. Source checksum and timestamp matched for every layer. This is mechanical parity over these inputs/cases, not evidence of completeness, semantic validity of every OSM category, or citywide representativeness.
- The output preserves the source snapshot timestamp `2026-12-28T21:21:02Z` where available. Roads and transport report `available_with_exclusions`, not fully complete. The extraction boundary remains provisional; no official commune membership is assigned, and the data does not establish complete Casablanca coverage.

### Local performance observation

One Node 24 process loaded and checksummed all five artifacts, then queried three candidate/radius pairs (15 layer queries): `(-7.62, 33.59, 250 m)`, `(-7.62, 33.59, 1,000 m)`, and `(-7.60, 33.58, 500 m)`. The observed load plus checksum was about 534 ms, with an RSS increase of about 38.2 MB at that point. Per-candidate timings for cafés / education / offices-commercial / transport / roads were approximately `24/125/147/184/249 ms`, `27/66/178/173/1,214 ms`, and `1/62/216/104/308 ms`. A full-extent indexed query is used for multi-category layers when needed to establish global nearest-by-category values; cafés keep adaptive nearest search. This reduced repeated-index work for broader layers while preserving parity. This is one local run, not a warmed/cold distribution or Vercel SLO. Exact road clipping remains the largest observed query cost; request concurrency, serverless cold starts, total RSS, bundle size, and network artifact fetch time remain unmeasured.

### Artifact delivery, cache, and failure contract

The generator and consumer prove a local format path only. `.local-artifacts` and `data/processed` are ignored local data; the current Vercel build does not package them. No object store, CDN, artifact deployment, or API endpoint is configured.

For a later deployment, publish each completed version as an immutable directory with the manifest and all five layer files. Deploy or configure one exact version identifier; do not point a running function at a mutable `latest` alias. A process may hold one verified artifact-set object keyed by that version for its lifetime, and all candidate queries in that process should reuse it. Replace the cache only with a new deployment/version, not by mutating files under a live cache. Before serving, validate manifest schema/version, expected fixed filenames, source/analysis CRS, counts, file sizes, and all five SHA-256 checksums. Do not accept an artifact path from a request.

Missing manifest/layer, unavailable storage, checksum mismatch, unsupported schema, or load failure must produce a stable unavailable error (`ANALYSIS_UNAVAILABLE` in the existing shared contract), never zero matches. A valid layer with an empty exact result returns an available layer with zero matches. The current full-set builder intentionally aborts if a layer is missing or has no usable geometry; null and other known exclusions in an otherwise usable layer remain explicit in provenance. A future endpoint must map those states distinctly and must not emit a score.

### Rebuild and local query

Use a new version directory for every build; never overwrite or reuse an existing version:

```powershell
.\.venv\Scripts\python.exe scripts/gis/build_spatial_flatgeobuf.py --output-dir .local-artifacts/phase-3.4.2/dataset-v4
node --experimental-strip-types scripts/gis/query_spatial_flatgeobuf.ts --artifact-dir .local-artifacts/phase-3.4.2/dataset-v4 --layer cafes,education,offices-commercial,transport,roads --longitude -7.62 --latitude 33.59 --radius-m 1000
.\.venv\Scripts\python.exe scripts/gis/verify_spatial_flatgeobuf_parity.py --artifact-dir .local-artifacts/phase-3.4.2/dataset-v4
node --experimental-strip-types scripts/gis/benchmark_spatial_flatgeobuf.ts .local-artifacts/phase-3.4.2/dataset-v4
```

The local artifact set is not an endorsed production architecture. Before adding a Vercel endpoint, decide and verify an artifact delivery path, perform repeated cold/warm and concurrent-request benchmarks, establish bundle/RSS/response-size limits, and exercise missing/corrupt-version behavior through the eventual API adapter.

## Phase 3.5 result: Node function feasible, delivery blocked

The detailed Vercel delivery/runtime review is in [phase-3.5-vercel-artifact-delivery.md](phase-3.5-vercel-artifact-delivery.md). It confirms that a root Node function can read included project files and that the local 37.9 MB artifact set is arithmetically below the standard 250 MB uncompressed function limit. The set remains ignored and absent from the Git deployment input, however, so this does not prove it can be delivered. No `includeFiles` setting, analysis route, object storage, Vercel build, or deployment was added. The next gate is to choose an artifact delivery source and inspect an actual local Vercel function bundle before implementation.

## API contract

`packages/shared/src/index.ts` defines v1 Zod schemas. Requests have bounded EPSG:4326 candidate coordinates, radius up to 5,000 m, and unique layer names. Responses carry per-layer availability, counts, exclusions, source metadata/hash, CRS, coverage note, a provisional boundary status, limitations, and `score: null`. `null` counts mean unavailable; empty count maps mean available with zero matches. Stable errors are `INVALID_REQUEST`, `ANALYSIS_UNAVAILABLE`, and `INTERNAL_ERROR`. Internal paths and stack traces are not part of the contract.

## Migration from the current CLI

1. Keep GeoJSONL and PBF as immutable source of truth.
2. Keep prototype geometry packages development-only until the production serving choice passes review.
3. Extend parity to education, office/commercial, and transport; validate road clipping separately against Shapely.
4. Define empty/missing/corrupt artifact semantics and generate all layer manifests without conflating absent data with zero matches.
5. Benchmark repeated cold/warm runs and 1–3 concurrent candidates, then decide whether artifact delivery and caching fit Vercel.
6. Add an API route only after versioned artifact delivery, cache lifecycle, response size, and failure semantics are tested.
7. If all-layer parity fails or artifact packaging remains impractical, retain the CLI and evaluate Python Vercel runtime or a separately hosted Python service as a new architecture decision.

## Security and failure behavior

Do not accept filesystem paths from API input. Load only a configured, versioned artifact. Verify its checksum/schema on initialization; missing/corrupt artifact yields `ANALYSIS_UNAVAILABLE`, never zero counts. Do not include local absolute paths or exception details in responses. Cache only immutable artifact instances and expose artifact/source version in safe metadata. No database connection or database data is part of this design decision.
