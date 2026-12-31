# BLASA project status

## Current baseline

Repository branch: `phase-2`. The project is a pnpm workspace with a React/TypeScript/Vite web app, Vercel API functions, shared package, GIS scripts, PostGIS migration/validation assets, and documentation. `pnpm dev:vercel` remains the development entry point.

Existing user worktree changes are present in the migration and Phase 2 documentation, with untracked validation, database scripts, and documentation. Git reports access denied for three root-level temporary directories (`tmpajde6h3a`, `tmpi4kur_c3`, `tmpnd6lrg4k`). Preserve all of these; do not stage broadly or alter the directories.

## Reported or documented as implemented

- Five product screens, MapLibre, themes, responsive navigation, and local saved drafts (Phase 1 records).
- GIS acquisition, validation, and output-safety workflow (Phase 2/2.5 records).
- PostGIS staging migration and rollback-only lineage fixture, pending explicitly approved isolated execution.
- Read-only Neon validator and offline tests. A live preflight success was supplied by the operator; this report does not independently establish branch metadata or repeat that connection.

## Baseline limitations

- Repository enumeration via `rg` was blocked by a local Windows pipe permission error; no inaccessible temporary directory was opened.
- No complete baseline test/build matrix has been run in this discovery step.
- Raw PBF and processed-file checksums/counts have not been independently reconciled in this session.
- Neon branch metadata, live role state, and server-side migration behavior are not independently verified.

## Approval gates

- Never execute migration/DDL/DML or ingest data into Neon without separate explicit approval naming the exact operation and validation target.
- No production changes, secret inspection, or secret output.
- No staging or commit without separate approval. Preserve unrelated work.

## Prioritized next work

1. Reconcile local GIS manifest and actual source files without overwriting them.
2. Audit Phase 2.5 writer coverage and run offline GIS tests.
3. Run application baseline checks and fix safe regressions.
4. Resolve database branch/role evidence with read-only operator metadata, then prepare a separate migration proposal. Do not execute it.

## Data and GIS verification update

- Manifest `data/raw/osm/morocco.osm.pbf` exists at 245,450,531 bytes. Its locally calculated SHA-256 is `a95654f0084cc8f562d4a076e7731b2655d35f2fb5900322daa8c2cf42ed0be9`, matching both manifest fields.
- Seven provisional GeoJSONL files parse as JSONL without invalid JSON. Counts: boundaries 153; cafe-review 763; cafes 694; education 539; offices-commercial 2,211; roads 55,229; transport 1,994. Total: 61,583.
- Null geometries: roads 16, transport 3, other five layers 0. Geometry type summaries and property keys were inspected. Geometry topology/coordinate validation was not rerun.
- No `run-manifest.json` was found under the available processed tree. Consequently, per-layer checksums cannot be reconciled to an output-run manifest from this checkout. Existing run history/provenance remains incomplete.
- GIS suite: system Python could not import `pyproj`, `shapely`, or `osmium`. Repository `.venv` suite now passes using the authorized dedicated temporary parent.
- Temporary-directory probe at `%LOCALAPPDATA%\BLASA\pytest-temp` verified create, write, read, enumerate, and delete on a child directory and file. No permissions or global settings were changed.
- Exact test command: with `TEMP` and `TMP` set to `%LOCALAPPDATA%\BLASA\pytest-temp` only in the test process, run `\.venv\Scripts\python.exe -m unittest discover -s scripts/gis -p 'test_*.py' -v`. Result: **27 tests passed, 0 failures, 0 errors** (2.659 seconds). Complete verbose output was captured at `%LOCALAPPDATA%\BLASA\pytest-temp\gis-unittest-output.txt`.
- Phase 2.5 runtime checks for overwrite refusal, explicit overwrite, failed-write preservation, run-directory creation/refusal, output-path validation, manifest hashing, and selected Phase 2.2 report reference all passed in that suite. Broader guarantees outside tested paths remain code-inspection findings, not exhaustive runtime proof.
- The 19 null geometries are OSM relation representations in the roads/transport source layers (for example road route and public-transport stop-area relations) that preserve relation tags/member references but have no assembled geometry. This is consistent with the staging model retaining source relations without fabricated geometry. Policy: retain them in source/provenance layers; exclude null geometry from spatial predicates, buffers, distance and map rendering; do not impute geometry. Consumers should count/report these separately as geometry-unavailable. Existing validation reports nulls; no source rows were modified.
- Phase 2.5 code inspection shows extraction, validation, boundary inspection, review, and report tools use `output_safety` helpers. Focused tests passed for existing-file refusal, explicit overwrite, failed-write preservation, run-directory refusal/creation, path validation, and manifest hashing.

## Phase 3 spatial-analysis milestone

- Added `scripts/gis/spatial_analysis.py`, `scripts/gis/geojsonl_loader.py`, and `scripts/gis/analyze_candidate.py`. The loader preserves parsed source features/OSM IDs, computes file SHA-256, validates documented EPSG:4326 CRS, coordinate ranges and geometry, and distinguishes missing, unreadable, empty, incomplete, and no-usable-geometry inputs. The CLI uses deterministic sorted JSON, refuses output overwrite, includes gaps rather than treating missing files as zero, and exits 3 when selected source gaps are reported.
- Replaced deprecated `shapely.ops.transform` with Shapely's supported `shapely.transform(..., interleaved=False)` API in implementation and tests.
- Real-file integration counts for the seven GeoJSONL files: boundaries 153; cafe-review 763; cafes 694; education 539; offices-commercial 2,211; roads 55,229; transport 1,994; total 61,583. The five analysis layers were loaded in the CLI. Cafés 694/694, education 539/539, and offices-commercial 2,211/2,211 have usable geometries. Roads 55,229 records with 16 null geometries; transport 1,994 with 3 null geometries. These are data gaps, not fabricated or dropped records.
- Per-file SHA-256 values are calculated and emitted in CLI JSON. Source name/timestamp are taken from consistent feature properties. No per-layer run manifest exists; no manifest was invented. The PBF manifest remains separately verified. Final CLI output for candidate `(-7.62, 33.59)`, radius 1,000 m, all five analysis layers is `%LOCALAPPDATA%\BLASA\pytest-temp\casablanca-phase32-analysis.json`; status was `data_gaps_present`, score null, exit code 3 due to the 19 null geometries. This is real-input mechanical integration, not validation of suitability semantics or completeness.
- The five input layer extents and null-geometry findings are recorded in `docs/gis-methodology/phase-3-spatial-analysis.md`. Selected OSM feature bounds extend beyond the extraction envelope because intersecting features were not clipped; that does not establish complete city coverage.
- Added synthetic tests for loader integrity, malformed/missing/empty/null/unsupported data, CRS, provenance, deterministic serialization, CLI success/error semantics, valid non-line road-source geometries, inclusive radius boundaries, and exact line/polygon/multipart distance.
- Final full GIS suite: **40 passed, 0 failed, 0 errors**, repository `.venv`, process-scoped TEMP/TMP under the authorized directory. Full output: `%LOCALAPPDATA%\BLASA\pytest-temp\gis-phase32-final.txt`.
- Shared Zod API contract tests: **4 passed**. Targeted TypeScript compile completed without diagnostics.
- Latest uninstrumented sample for 60,667 features: **12.15 s** load/hash, **17.58 s** for one 1,000 m candidate, and **40.29 s** total for three sequential candidates. One run only; memory peak remains unverified. Repeated parse/projection makes the current path unsuitable for request-time API use.
- No Vercel endpoint was added. Existing API handlers are TypeScript/Node, engine is Python, and processed source files are ignored local data. Shared v1 Zod contract is ready for a future serving architecture decision.
- Exact-distance tests use a near polygon edge and multipart geometry independently, and check an inclusive radius boundary. No application endpoint or suitability score exists yet. Road lines are context only, not pedestrian accessibility.

## Phase 3.3–3.4 serving decision

- Added `docs/architecture/analytical-data-serving.md` comparing three serving strategies and documenting Vercel constraints, benchmarks, API contract compatibility, update workflow, and failure/security behavior.
- Historical Phase 3.3 state: Option A was the leading hypothesis and no production architecture was recommended. Phase 3.4.1 below supersedes the earlier “prototype blocked” status with a passing local café-only feasibility prototype. The production architecture decision remains open.
- No external service was provisioned or priced. No endpoint, database, production, or deployment change occurred. All-layer parity remains NOT VERIFIED; do not recommend the artifact architecture for production yet.

## Phase 3.4.1 TypeScript spatial stack feasibility

- Added a one-layer, local-only Python → indexed FlatGeobuf → TypeScript prototype for the real café layer. Python/pyogrio writes EPSG:32629 mixed Point/Polygon geometry and a FlatGeobuf spatial index. TypeScript uses `flatgeobuf` for bbox candidate filtering, `proj4` for runtime WGS84 candidate projection, and JSTS `DistanceOp` for exact full-geometry distance and inclusive radius checks. No Vercel endpoint was added.
- Verified café input: 694 rows; 675 Point/node and 19 Polygon/way features; 694 valid geometries; 0 null/empty/invalid/unsupported/malformed features. Snapshot timestamp `2026-12-28T21:21:02Z`; source SHA-256 `43021550f95f477e4e9b8e6429b9b9813c8f047916f344652688117605a46d13`.
- Local artifact is ignored at `.local-artifacts/phase-3.4.1/cafes-v6/cafes.fgb`, with JSON manifest alongside it. Binary size 384,840 bytes and checksum `fd08b8b287ddba4b6d830081393f35502811915b101d4e7bc9e454b2476ae34c`. Rebuilds v2 through v6 had the same binary checksum. The manifest includes source path/hash/date/counts, availability, coverage note, OSM license and attribution, eligibility/exclusion counts, CRS, transformation, generator checksum, tool versions, categories, projected extent, and artifact checksum.
- Real-data parity: 7 candidate/radius cases matched the Python reference's exact feature count and nearest category distance to 0.01 m. A 50 m zero-match case verified the adaptive indexed search still returns the global nearest feature (138.55 m). Synthetic TypeScript tests cover point, polygon, multipart line, exact boundary inclusion, outside-radius rejection, deterministic results, invalid inputs, and malformed properties. Python writer tests cover null/invalid/malformed exclusion provenance and overwrite refusal.
- Performance sample: artifact builds measured about 3.4–4.1 s; cold manifest/artifact read plus checksum was 13.8 ms in the latest sample, with one-process RSS delta about 0.4 MB (earlier sample 18.9 ms / 0.9 MB). At `(-7.62, 33.59)` / 1 km, the index yielded 162 bbox candidates and JSTS accepted 145 exact matches; latest index and exact times were about 4.8 ms and 3.6 ms. Warm five-query means were about 3.1 ms indexed selection and 2.3 ms exact geometry. A previous single run was much slower (up to 43 ms and 75 ms for a 2 km case), so local timing is noisy and not a production claim.
- Exact workspace packages: `flatgeobuf` 4.8.0 (BSD-3-Clause), `jsts` 2.12.1 (EPL-1.0 or EDL-1.0), and `proj4` 2.23.1 (MIT). Python GIS requirements now pin `pyogrio==0.13.0` (wheel GDAL 3.12.4). The `.local-artifacts/` directory is ignored. `tsconfig.json` enables `.ts` import specifiers needed by the existing Node strip-types scripts under no-emit typechecking.
- Full GIS suite after the final prototype changes: **42 passed, 0 failed, 0 errors** using the repository `.venv`, with TEMP/TMP process-scoped to the authorized `%LOCALAPPDATA%\BLASA\pytest-temp`. Output: `%LOCALAPPDATA%\BLASA\pytest-temp\gis-phase341-tests-final-v5.txt`. Offline TypeScript tests: **8 passed** (4 shared contract, 4 prototype). Root TypeScript check passed. Prettier passed for changed TS/JSON/Markdown files. `git diff --check` passed with only the repository's existing line-ending notices.
- Known limits: only cafés are prototyped; no road clipping or other layer indicator has TypeScript parity. Empty/no-usable source publication and an API unavailable-artifact contract remain unimplemented. The local artifact directory is not packaged for Vercel. No all-layer serving recommendation or API endpoint is authorized by this prototype result.

## Phase 3.4.2 — all-layer artifact and parity prototype

- Added a separate versioned Python FlatGeobuf set builder, TypeScript indexed-query consumer, four-case all-layer parity harness, benchmark CLI, and offline synthetic/writer tests. The café-only Phase 3.4.1 implementation remains available and was not replaced.
- Built ignored local release `.local-artifacts/phase-3.4.2/dataset-v3/` from unchanged GeoJSONL inputs. It has five EPSG:32629 FlatGeobuf layers and a UTF-8 manifest. Counts: cafés 694; education 539; offices/commercial 2,211; transport 1,991 usable of 1,994 source rows (3 null); roads 55,213 usable of 55,229 rows (16 null). Total usable geometry rows: 60,648. No source dataset was written.
- All-layer parity: four candidate/radius cases for each of five layers (20 comparisons). Counts/categories matched for every layer-case; nearest category distances matched for cafés, education, offices/commercial, and transport; road clipped lengths matched the Shapely reference within 0.02 m for all four cases. Source hashes and timestamps matched. The extraction remains provisional OSM data, not an authoritative or exhaustive Casablanca inventory.
- Road clipping initially differed because JSTS used 8 buffer segments per quadrant while Shapely's default uses 16. Matching the buffer resolution brought all four real road length comparisons within the stated tolerance. Synthetic tests also cover a full line crossing the radius and exclusion of non-line objects from the road-length indicator.
- One local Node process loaded/checksummed all artifacts in about 534 ms with an observed RSS delta of about 38.2 MB, then ran 15 queries over three candidate/radius pairs. In that sample, the 1,000 m query took about 1.21 s for roads; offices/commercial took about 0.22 s at 500 m. A full-extent indexed query for multi-category global-nearest calculations reduced repeated work while preserving parity. These are single-run diagnostics, not production latency or total-memory bounds. Repeated/concurrent requests and Vercel behavior remain unmeasured.
- The local consumer validates manifest version, fixed layer names, CRS, counts, bounds, artifact size and SHA-256 before query. Valid zero matches stay distinct from source exclusions. The builder fails closed if a layer is absent or has no usable geometry; roads/transport with null rows remain `available_with_exclusions`. A future service must map missing/corrupt artifacts to `ANALYSIS_UNAVAILABLE`, never zero.
- Artifact delivery remains unresolved for Vercel: the generated artifacts are ignored local files and are not packaged by the current deployment. Documentation proposes immutable release versions and a per-process verified-set cache, but no external storage, endpoint, or production caching code was added. No suitability score is produced.
- Verification: full GIS suite **47 passed, 0 failed, 0 errors** using `.venv` and the process-scoped authorized `%LOCALAPPDATA%\BLASA\pytest-temp`; offline Node geometry/artifact suite **9 passed**; root TypeScript no-emit check passed. The all-layer parity harness passed 20/20 comparisons. Prettier and `git diff --check` are recorded after the final docs/format pass.

## Phase 3.5 — Vercel artifact delivery and runtime feasibility

- Reviewed `vercel.json`, the root `api/` handlers, TypeScript/runtime config, the current 37.9 MB five-layer artifact set, and official Vercel function packaging/filesystem limits. The existing Vercel configuration builds `apps/web/dist` and has no per-function `includeFiles` rule or analysis endpoint.
- The current Node prototype can read/query the local artifact set; local load/checksum is about 534 ms and observed RSS delta is about 38.2 MB. These results make a Node function plausible by runtime and raw artifact size, but do not prove a Vercel bundle, cold start, concurrency, or response-time target.
- Deployment blocker: `.local-artifacts/` and the GeoJSONL inputs are excluded from Git. Therefore, `includeFiles` pointing at the local artifact path would not produce a valid Git-backed remote build. No Vercel build was run because the CLI may pull project settings/environment variables when local project configuration is unavailable. No environment values/config were read or changed.
- Documented three delivery paths: include a reproducible deployment input in a single function; publish immutable versions to selected object storage; or rebuild at Vercel build time after approved source-data delivery. No storage was selected/provisioned. Missing/corrupt artifact behavior remains specified as `ANALYSIS_UNAVAILABLE`, never zero.
- The existing web production build passed through Vite. It retains a MapView JS chunk warning at about 1.01 MB minified / 269 KB gzip. This is separate from the Vercel serverless function bundle, which was not built or measured.
- Outcome: Phase 3.5 feasibility review is complete, but production artifact delivery is not ready. No API endpoint, `vercel.json` include rule, storage client, or deployment was added. Next gate: select the data delivery source, then inspect an actual local Vercel function bundle and cold/warm/concurrent runtime before endpoint implementation.
