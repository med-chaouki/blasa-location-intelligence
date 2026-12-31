# Phase 3.5 — Vercel artifact delivery and runtime feasibility

## Decision

**Node.js runtime feasibility is plausible; artifact delivery is not ready. Do not add an analysis endpoint or Vercel `includeFiles` setting yet.** The local all-layer artifact is ignored by Git and is not present in the input of a normal Git-backed Vercel build. A local `includeFiles` entry would not supply the deployment artifact.

This is a delivery-blocked feasibility result, not an application feature release.

## Repository facts verified

- The root [`vercel.json`](../../vercel.json) builds the web app to `apps/web/dist`. It has no function-specific `includeFiles` rule.
- Root `api/` contains independent TypeScript Node handlers. There is no candidate-analysis handler. The spatial code is in `scripts/gis/`, which is tooling/prototype code rather than a deployed route.
- The all-layer validated artifact set is `.local-artifacts/phase-3.4.2/dataset-v3/`, which `.gitignore` excludes. Its manifest and five FGB files total **37,908,568 bytes** (about 36.1 MiB). A normal deployment built from the current Git tree cannot read that local directory.
- The root TypeScript check covers the API and spatial modules. The direct Node process successfully loads and queries the real local artifacts. This validates Node compatibility and local runtime logic, not the Vercel build trace or deployed filesystem.
- The local Node benchmark recorded approximately 534 ms to read/checksum the full set and about 38.2 MB observed RSS increase. The slowest measured query was road clipping at 1 km, about 1.21 seconds. These observations came from one local process and are not cold-start or concurrency distributions.
- The existing web production build passed through the Vite CLI. It still reports the existing MapView JavaScript chunk at about 1.01 MB minified (about 269 KB gzip), above Vite's 500 KB advisory threshold. This is frontend bundle evidence and is separate from the unmeasured Vercel function bundle.

## Vercel packaging assessment

Vercel Node functions can read files that are included in the function bundle. For non-Next projects and root `api/` handlers, `functions.<route>.includeFiles` is the documented control for files that static tracing does not find. Each root API source file is built as its own function. See [Vercel function runtimes and file access](https://vercel.com/docs/functions/runtimes), [function bundling](https://vercel.com/docs/functions/configuring-functions/advanced-configuration), and [`includeFiles` configuration](https://vercel.com/docs/project-configuration/vercel-json#functions).

The standard uncompressed Vercel function limit is 250 MB, including runtime layers, code, libraries, and included files; the current Hobby memory ceiling is 2 GB. The 37.9 MB data set alone is about 15.2% of the 250 MB limit, leaving roughly 212 MB before code, libraries, runtime layers, and other traced files. That is only arithmetic headroom, not a verified package-size result. See [current function limits](https://vercel.com/docs/functions/limitations).

The local size and timings make a single Node function carrying the full data set technically plausible, but several deployment properties remain unknown:

- Actual function bundle size with FlatGeobuf/JSTS/proj4 and Vercel runtime layers.
- Artifact presence and checksum after a real Vercel build.
- Cold start when all artifacts are read and verified.
- Peak RSS during concurrent requests, especially 1 km road clipping.
- Whether the current output-directory build and root API handlers are emitted together as expected by the linked project settings.

The Node runtime filesystem is read-only except for per-instance `/tmp`. Files must be included in the function bundle to be read from the deployed project. `/tmp` is private to an instance and does not persist after it stops, so it cannot be the source of truth for a dataset. See [Vercel Node.js filesystem behavior](https://vercel.com/docs/functions/runtimes#file-system-support).

## Delivery options

### 1. Include artifacts in one function bundle

This is the smallest runtime design if a reproducible deployment input can provide the exact artifacts. Configure `includeFiles` only on the eventual analysis function, use a fixed version path, and keep the other health functions free of the 37.9 MB files.

**Current blocker:** the `.local-artifacts` directory is ignored, and the source GeoJSONL files are also excluded. A Git deployment has neither the artifacts nor the source needed to regenerate them. Adding a glob now would make local behavior look successful while a remote build has no valid input.

### 2. Fetch an immutable artifact release from object storage

Publish the manifest and five files under a content/version-addressed immutable prefix. The function should use a fixed deployment configuration for that version, verify every size and SHA-256, and cache the loaded `SpatialFlatGeobufSet` in module scope for reuse within a warm instance. Do not accept a URL/path from the request and do not use a mutable `latest` pointer. A new version should be activated by a new deployment/configuration.

This avoids committing large OSM-derived artifacts, but introduces a storage provider, publication pipeline, access policy, cold-download latency, egress/storage cost, and cache failure handling. No storage has been provisioned or selected.

### 3. Rebuild artifacts during Vercel build

The checked-out source tree does not contain the input GeoJSONL or PBF data, so the existing build command cannot reproduce the artifacts. This option would require a separately approved data delivery mechanism and must not put OSM source data or credentials in a browser bundle.

## Required serving behavior

After a delivery option is selected, the eventual function should:

1. Load one exact dataset version and validate the manifest and all five artifact checksums before any query.
2. Keep one module-scope promise/cache per function instance so concurrent first requests do not each load the same files.
3. Compute all requested layers from the same immutable version.
4. Return the existing versioned Zod response contract, including source hashes/dates, availability/exclusions, provisional boundary state, and `score: null`.
5. Map missing/corrupt artifacts or failed download to `ANALYSIS_UNAVAILABLE`, never to zero matches.
6. Treat a valid layer with zero exact matches as available with an empty count map.
7. Avoid returning local paths, raw exceptions, or provider credentials.

These are design requirements only. No route, function cache, storage client, or Vercel config change was made in Phase 3.5.

## Validation limits and next gate

The local Vercel CLI help was inspected (version 41.7.8), but `vercel build` was not run. That command can prompt to pull Vercel project settings and environment variables when local project configuration is unavailable; the repository does not need another environment pull for this feasibility check. No project settings or environment files were read or changed.

Before an endpoint is justified:

1. Select an artifact delivery source that the deployment build can actually access.
2. Define publication and rollback rules for immutable dataset versions.
3. Run a Vercel local build with no environment pull and inspect the generated function bundle/trace to prove all required artifacts are present and within limits.
4. Test cold and warm function loads, 1–3 candidate requests, concurrent requests, and missing/corrupt versions under the actual Vercel local runtime.
5. Only then implement the endpoint and map its errors to the shared API schema.

No Neon connection, SQL, migration, external storage provisioning, deployment, or source-data mutation was used for this phase.
