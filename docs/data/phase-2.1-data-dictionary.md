# Phase 2.1 data dictionary

## Files and scope

The raw `data/raw/osm/morocco.osm.pbf` is the unchanged Geofabrik Morocco snapshot. Its checksum and timestamp are in [source-manifest.json](source-manifest.json). Derived files under `data/processed/casablanca-provisional/` are newline-delimited GeoJSON Features in EPSG:4326, using longitude then latitude. The selection envelope is documented in the [acquisition report](phase-2.1-acquisition-report.md). Intersecting geometries are not clipped. These are candidate OSM representations, not verified establishments.

| File | Selection |
| --- | --- |
| cafes.geojsonl | `amenity=cafe` only |
| roads.geojsonl | Selected highway classes and sidewalk/crossing tags, including walking-related features |
| transport.geojsonl | Tagged stops, platforms, stations and selected transport facilities |
| education.geojsonl | Schools, colleges, universities, kindergartens and selected specialist schools |
| offices-commercial.geojsonl | Office and shop tags, commercial and retail land use |
| cafe-review.geojsonl | Restaurants, fast food, bars, pubs, bakeries, coffee retail and ancillary `cafe=yes` for review |
| boundaries.geojsonl | OSM administrative features for inspection only |
| quality-summary.json | Counts and checks calculated by the extractor |

One OSM object may produce multiple rows or categories. Do not sum these as businesses. `shop=coffee` is retail, and a restaurant or bakery is not automatically a café. Exact predicates are in the extraction script.

## Feature properties

| Property | Meaning |
| --- | --- |
| `osm_type`, `osm_id` | Original OSM primitive type and numeric ID, jointly identifying an object |
| `tags` | Original tag key/value pairs, including names and any lifecycle or hours tags |
| `category` | Selection rule that produced this row |
| `possible_duplicate` | Review flag, never a merge or proof of duplication |
| `source`, `source_sha256`, `snapshot_timestamp_utc` | Snapshot provenance |
| `members` | Relation member type, reference and role where applicable |
| `geometry` | Node point, way line or polygon, or assembled relation polygon. A locally referenced unassembled relation can have null geometry. |

Geometry is assembled from source coordinates. Original primitive structure and way node references remain in the PBF. Relation assembly can fail if members are absent or invalid. Non-area relations are included only when a directly referenced extracted member is local. Source objects with unusable geometry may be omitted and counted in processing errors.

## Review and interpretation

Possible duplicates are flagged within a layer when representative points are within 20 metres and normalized names match, or within 5 metres when primitive types differ. This heuristic can flag unrelated features and miss duplicates. No features are merged. Distance checks use WGS 84 / UTM zone 29N, EPSG:32629, suitable for metric work around Casablanca. The original output remains geographic.

Missing opening hours or lifecycle tags do not establish operating status. Roads do not establish pedestrian access or routability. Tag semantics and access restrictions require further review. OSM administrative levels and identifiers are not verified official boundaries.
