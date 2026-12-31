# Phase 3 spatial analysis: local candidate context

## Scope

`scripts/gis/spatial_analysis.py` exposes deterministic indicators for a supplied WGS 84 candidate point and positive metric radius. It consumes Feature-like records grouped by existing layer (`cafes`, `education`, `offices-commercial`, `transport`, `roads`). It returns JSON-compatible layer summaries, provenance fields, exclusions, and limitations. No composite suitability score is produced.

`scripts/gis/geojsonl_loader.py` validates real GeoJSONL rows without rewriting the source. It reports malformed records, null/empty/invalid geometry, unsupported geometry types, and coordinate-range issues separately. Valid parsed features retain their complete source properties and OSM identity. It calculates a SHA-256 and the EPSG:4326 bounds of usable geometries for each exact input file. The GeoJSONL files do not have per-file manifests; source name and snapshot time are extracted only when consistent feature properties provide them, otherwise reported as unavailable.

Run the local CLI from the repository root:

```powershell
.\.venv\Scripts\python.exe scripts/gis/analyze_candidate.py `
  --longitude -7.62 --latitude 33.59 --radius-m 1000 `
  --layers cafes education offices-commercial transport roads `
  --output "$env:LOCALAPPDATA\BLASA\pytest-temp\candidate-analysis.json"
```

The output path must be new; existing files are refused. JSON keys are sorted, no wall-clock field is emitted, and input hashes are included. Exit `0` means all selected files were readable with no source-quality gaps; exit `3` means a report was produced but selected input gaps were found; exit `2` means invalid parameters or an operational output/input failure. Missing layer records have `included_feature_counts_within_radius: null`, never zero. An available layer with no matching feature reports an empty count object.

## Coordinate systems and geometry

- Input candidate and source geometries: EPSG:4326 longitude/latitude.
- Measurement: transform in-memory geometry copies to EPSG:32629; source objects are not mutated or serialized.
- Radius and distances: metres.
- Road context: clipped mapped LineString/MultiLineString length in metres inside a circular buffer. This is not a route, sidewalk, pedestrian-accessibility, footfall, or demand measure.
- Point, line, polygon, and multipart POIs use exact geometry distance after projection; no representative-point proxy is used. Source geometry remains unchanged.
- Null, malformed, empty, invalid, and unsupported geometry are excluded and tallied. No geometry is imputed.
- Source geometry validity is counted by the loader. For road-length analysis, valid non-line road features are separately counted as `unsupported_for_road_length`; they remain valid source records.

## Indicators

- For cafés and POI layers: per-category count of mapped features whose exact projected geometry distance to the candidate is `<= radius_m`, and exact nearest geometry distance per category (even if outside the radius). This handles points, lines, polygons, and multipart geometries without centroid/representative-point bias.
- For roads: sum of lengths of valid line features intersected with the buffer; overlapping source lines are not deduplicated.
- Counts are counts of OSM representations, not unique businesses or demand. Multiple representations/categories can refer to related real-world places.

## Provenance and limitations

Each layer result retains the supplied source SHA-256 and snapshot timestamp, plus source and analysis CRS. Callers must supply these from the source manifest/feature provenance. Coverage is not inferred from a provisional boundary, and no demographic, footfall, or official administrative boundary data is used. Missing input layers are not silently substituted; callers should report them as unavailable rather than passing fabricated empty data.

## Output shape

Top-level fields: `analysis`, `score` (always null), `candidate`, `radius_m`, `analysis_crs`, `boundary_status`, `layers`, `provenance`, and `limitations`. Each non-road layer includes input count, per-category in-radius counts, exclusion counts, nearest distances, and coverage note. Roads include input count, exclusions, mapped line length, coverage note, and explicit interpretation. Distances and road length are rounded to two decimal metres.

## Remaining Phase 3 work

Synthetic verification covers loading, malformed rows, missing and empty inputs, null/unsupported geometry, CRS checks, provenance, deterministic serialization, CLI failure, metric radius behavior, inclusive radius boundary, exact polygon/multipart distance, and missing-vs-zero distinction. Real-input verification has run across the current five analysis layers; the CLI reports source hashes and counts and exits `3` because roads (16) and transport (3) contain null geometries. Seven-layer inventory counts separately reconcile to 61,583. This is still not an application/API integration or a validated commercial-suitability model. Do not create scores until coverage and indicator semantics are reviewed.

## Phase 3.2 validation and API readiness

On the current data, usable-geometry bounds (west, south, east, north) were: cafés `[-7.7940679, 33.4854592, -7.45632, 33.6499952]`; education `[-7.7750895, 33.4776989, -7.4493276, 33.6399282]`; offices/commercial `[-7.80051, 33.4819728, -7.4546474, 33.6482444]`; roads `[-7.8189702, 33.4363982, -7.4245361, 33.6755998]`; transport `[-7.7999632, 33.4821153, -7.4502861, 33.6417424]`. These are observed extents of selected OSM representations, not verified city coverage. The extraction envelope selects intersecting features without clipping, so feature bounds can extend outside the envelope. Roads have 16 null geometries and transport 3; the other selected layers have none. No invalid or out-of-range usable geometries were reported in this CLI pass.

An uninstrumented local run on the five analysis files (60,667 records) took approximately 11.27 seconds to load and hash the inputs and 9.29 seconds for one 1,000 m candidate analysis on the current Windows environment. These are one-run observations, not a stable benchmark. The full `tracemalloc` run across six candidate/radius combinations was stopped because instrumentation plus repeated geometry parsing/projection made it too slow; peak memory was not established. The current algorithm reparses and transforms every feature for every candidate, so it is not suitable for a request-time Vercel function. A future serving design should preload/cache immutable projected geometries in a long-lived worker or use a spatially indexed service/database after a separately approved database phase.

The shared TypeScript package defines a versioned Zod request/response/error contract (`candidateAnalysis*V1Schema`). Requests bound WGS 84 coordinates and cap radius at 5,000 m. Missing layer metrics are nullable; an available layer with no matches uses empty count maps. Errors use stable codes. There is no endpoint yet: current Vercel functions are TypeScript/Node, while the engine and dependencies are Python and its GeoJSONL inputs are ignored local processed data, not deployable function assets. Loading roughly 60k local rows per function request or bundling ignored datasets would be unreliable and needlessly change deployment architecture. A future API requires an explicit data-serving architecture (for example, approved database-backed data or separately packaged/versioned static assets) and should not silently return zeros.
