# Data strategy

## Current data state

BLASA's intended study area is the Commune de Casablanca, but its boundary remains provisional. No authoritative reusable commune geometry has been verified. Approximate named-place centers in the interface are navigation points, not official neighborhood polygons.

The repository records one Geofabrik Morocco OpenStreetMap (OSM) PBF snapshot and seven derived GeoJSONL layers. The documented inventory totals 61,583 OSM feature records. The five analysis inputs total 60,667 source rows; 19 have null geometries (16 roads and 3 transport relations). A separate local Phase 3.4.2 artifact set contains 60,648 usable geometries. Those OSM rows are source representations, not a verified café register, business totals, or commercial-demand observations.

The source layers and generated FlatGeobuf artifacts are local, Git-ignored data. They are not delivered by the current web application or Vercel build. The app currently serves the basemap and UI, not the local analysis artifacts. See the acquisition, quality, and serving-architecture reports for the exact snapshot, checksums, methods, and limitations.

## Acquisition and preservation

- Keep original PBF snapshots immutable. Record provider URL, retrieval time, source replication timestamp, checksum, license, and attribution in the source manifest.
- Keep raw and processed data separate. Generate new versioned outputs; refuse accidental overwrite. Preserve OSM primitive type/ID and original tags.
- Record an input file checksum for each derived layer run. The current inventory notes that per-layer run manifests are absent, so those historical checksums cannot be reconciled to a producing run.
- Preserve null, malformed, invalid, unsupported, and incomplete records in quality reporting. Do not invent geometry or interpret an unmapped area as a confirmed zero.

## Geographic scope and interpretation

- Do not substitute Préfecture de Casablanca, arrondissement units, the Casablanca-Settat region, or a wider metro extent for the intended commune boundary. Document any alternative extent separately.
- Until an authoritative boundary is verified, label all commune-level scope and outputs provisional. Do not assign authoritative administrative membership.
- OSM coverage is variable and incomplete. Café feature counts are counts of mapped OSM representations; duplicates and classification ambiguity remain possible. They are not verified business totals or demand.
- Do not infer business operating status from absent lifecycle tags. Do not infer walking access from road proximity; a pedestrian network and routing method are needed for accessibility claims.
- The 19 null-geometry road/transport relation records remain in source data and provenance. Exclude them from spatial predicates and report the exclusion counts; do not impute geometries.

## Indicators and serving

Define every indicator before release: source and snapshot, geometry eligibility, CRS, units, radius/boundary method, category handling, deduplication policy, missing-data behavior, and known limitations. Compare candidates using the same immutable data version and method. Metric operations use EPSG:32629; source geometries remain EPSG:4326.

The local engine and five-layer FlatGeobuf artifacts have passed documented parity checks, but no artifact delivery source is selected and no API serves them. Keep candidate coordinates and radius dynamic. Distinguish unavailable layers from available layers with zero matches. Keep the suitability score null until a transparent, validated methodology is approved. Candidate radii are straight-line geometric buffers, not walking routes.

Review ODbL attribution/share-alike implications and the exact terms of any non-OSM source before publication or combination. Do not publish artifacts or provision storage without explicit approval of the source, access policy, and release process.
