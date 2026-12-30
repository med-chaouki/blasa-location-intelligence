# Phase 2.2 quality decision

## Overall decision

The data can support a traceable **provisional staging review** with source IDs, raw tags, geometry type, snapshot timestamp and checksum retained. It is not ready for authoritative commune-wide business totals, transport deduplication, walking accessibility analysis or location scoring. The municipal study extent remains unresolved. No database ingestion was run.

## Layer decisions

| Layer | Decision | Evidence |
| --- | --- | --- |
| Cafés (`amenity=cafe`) | Ready for provisional storage | 694 distinct source objects with preserved original tags and IDs; 675 nodes, 19 polygons. 553 named, 38 hours-tagged, no lifecycle tags. Two candidate Cafe Samowa node/way records remain separate. This is a tagged source layer, not a verified open-business inventory. |
| Café classification review | Not suitable for ingestion as cafés | 763 rows represent 762 objects across restaurants, fast food, bars, pubs, bakeries, coffee retail and `cafe=yes`. One object occurs in both the café and review layers, and one review object emits two category rows. Keep as a separate review queue. |
| Roads and walking infrastructure | Requires further review | 55,229 rows, 16 null relation geometries, 237 geometries crossing/touching the candidate boundary, and 9,676 entirely outside it. Highway tags alone do not establish foot access or routability. |
| Public transport | Requires further review | 1,994 rows and 838 duplicate-review flags. The exact source rule yields 436 pairs. Platforms, stop positions, station features and stop-area relations may represent distinct child facilities and services. Three rows have null geometry. |
| Education | Ready for provisional storage | 539 rows retain OSM IDs, tags and geometry. 37 are outside the candidate commune, 101 lack names, and selection includes driving and specialist schools. Keep categories explicit and apply boundary selection after authority is resolved. |
| Offices and commercial POIs | Requires further review | 2,211 rows combine office points, shops and land-use polygons. 483 lack names; 96 lie outside the candidate. Tags do not establish active businesses, employment or commercial use. |
| Administrative boundaries | Not suitable for ingestion as authoritative boundaries | 153 OSM boundary candidates include lines, polygons, and relations. Commune and prefecture differ by 0.422 km², exactly the OSM Méchouar candidate. Provenance and licensing for an official vector remain unverified. |

“Ready for provisional storage” refers only to traceable source observations. It does not authorize business-status claims, analytical use, or attribution of official administrative membership.


## Confirmed findings

- The extraction extent is a rectangle in EPSG:4326. Intersecting OSM features retain their complete geometry.
- The commune and prefecture OSM candidates are valid MultiPolygons. Their measured symmetric difference is 0.422070 km². The prefecture-minus-commune difference matches OSM Méchouar relation 4748610 to within numerical precision.
- The pinned snapshot contains 694 distinct `amenity=cafe` objects: 675 nodes and 19 ways.
- The separate café-review file has 763 category rows and 762 distinct objects. One object is emitted under two review categories, and one object is present in both the café and review files.
- Café records contain 553 names, 38 opening-hours tags and zero recognized lifecycle tags.
- The 838 transport flags exactly match the endpoints of 436 candidate pairs under the Phase 2.1 rule.
- The raw PBF checksum and derived-layer checks passed. The review inputs were unchanged while review artifacts were written.

## Potential duplicates

- Cafe Samowa has a node and a way with the same name. Their geometry-to-geometry distance is about 10.9 m. Representative-point distance is about 24.3 m, so the Phase 2.1 20 m representative-point rule did not flag them.
- A restaurant node and way in the review set are about 0.8 m apart geometrically.
- All 838 flagged transport objects participate in the 436 candidate pairs. A pair is a review lead, not a duplicate determination. Ten pairs share an explicit stop-area relation.
- No records were deleted, merged or collapsed.

## Ambiguous classifications

- `amenity=cafe` is a confirmed source-tag match, not a verified business type or operating status.
- Restaurants, fast food, bars, pubs, bakeries, coffee retail and the single `cafe=yes` record remain review classes. The café and review files overlap because one OSM object has both café and bakery tags.
- Educational rows include driving and specialist schools. Commercial rows combine shops, offices and land-use polygons. Their tags do not establish active use.
- Transport platforms, stop positions, stations and stop-area relations can describe different parts of an interchange or different services.

## Unverified assumptions and limits

- Neither OSM boundary candidate has verified official authority, legal effective date or approved reuse terms. The rectangular envelope is not a Casablanca administrative boundary.
- Zero selected OSM rows in a cell does not establish that no feature exists there. The dataset does not measure ground completeness or commercial demand.
- Missing lifecycle or opening-hours tags do not establish that a business is open or closed.
- Highway geometry and tags do not establish pedestrian access or route connectivity.
- Candidate duplicate flags do not establish that two objects represent one facility. A name, distance or shared stop-area relation alone is insufficient to collapse features.
- The review interprets GeoJSON as EPSG:4326 and uses EPSG:32629 for local metric calculations. Source accuracy and boundary positional accuracy were not independently verified.

## Reproducibility and integrity

The SHA-256 of the immutable PBF matched the manifest. Independent validation re-read all seven Phase 2.1 GeoJSONL files and confirmed their original feature, category and geometry-type counts. Review input hashes were recorded and checked before and after review. All source geometries were interpreted as EPSG:4326 GeoJSON; metric areas and distances were computed in EPSG:32629. Original raw and processed files were not overwritten.

Six focused GIS tests passed. They cover the rectangular extent, café/review tag overlap, transport distance and name rules, and full-geometry boundary membership. The transport audit reproduced the exact 838 flagged endpoints.

## Next actions before ingestion

1. Obtain and license a dated commune vector from the responsible authority. Confirm commune, prefecture, Méchouar and arrondissement levels and codes separately.
2. Review the café CSV, beginning with mixed tags and cross-primitive pairs. Decide how provisional OSM “café” labels are represented without claiming current operation.
3. Review transport pair CSV and explicit stop-area relation membership. Build groups only after retaining separate platform, stop-position, station and route references.
4. Decide a study-area rule after the boundary is confirmed. Keep source rows crossing the boundary identifiable and preserve original geometries.
5. Record ODbL attribution and assess derivative database obligations before publishing data.

The original files under `data/processed/casablanca-provisional/` remain the Phase 2.1 source layer outputs. Phase 2.2 review artifacts are separate under `data/processed/quality-review/`.
