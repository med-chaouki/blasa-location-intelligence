# Phase 2 — Casablanca acquisition strategy

## Decision

Start with a versioned OSM baseline and a separately validated study boundary. Treat cafés as mapped candidates, not a census of businesses. The [source inventory](phase-2-data-source-inventory.md) records evidence and unresolved rights. This strategy proposes future work only. No data has been acquired.

## Study area and coordinate policy

1. Obtain the current Commune de Casablanca boundary and identifiers from the responsible authority. Request prefecture and arrondissement boundaries separately, with dates, CRS and reuse terms. Compare against HCP administrative names and the OSM/geoBoundaries candidates.
2. Adopt a versioned study-area polygon only after validating the level, source and date. Keep prefecture and region separate. Define any metropolitan expansion with a documented list of communes or a documented functional criterion. Treat neighborhood names as navigation labels until boundaries are validated.
3. For edge-sensitive indicators, acquire a surrounding buffer at least as large as the maximum search radius or network travel extent. Include outside destinations where appropriate and mark truncated results. Never clip the graph at the city line before routing.
4. Retain original CRS and source metadata. Exchange WGS 84 longitude/latitude in GeoJSON and map interfaces. Use [WGS 84 / UTM zone 29N, EPSG:32629](https://epsg.io/32629) for local metric distances, areas and buffers. Its units are metres and Casablanca lies in its zone. Web Mercator is for display. Validate any Moroccan national-grid datum and transformation against control points before reprojection.
5. For regional expansion, reassess projection suitability and distortion. A documented PostGIS geography distance is another option for geodesic checks. Do not calculate metre buffers on degree coordinates.

## Recommended acquisition sequence

| Order | Action                                                                                                                          | Decision gate                                                                                                                     |
| ----- | ------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Request official commune geometry and terms. Compare administrative names with HCP and provisional OSM/geoBoundaries outlines.  | Record authoritative level, date and license. If unavailable, keep a clearly labeled provisional scope and defer official claims. |
| 2     | After approval, acquire one Geofabrik Morocco PBF snapshot. Record timestamp, URL and checksum. Clip to study area plus buffer. | Review ODbL obligations and attribution. Keep original IDs, tags and geometry.                                                    |
| 3     | Extract café, amenity, road, transit, education and office candidates from the same snapshot.                                   | Review tag mappings, duplicates, missing attributes and spatial gaps before reporting any indicators.                             |
| 4     | Request current authorized GTFS and school registers. Compare OSM against official sources where rights permit.                 | Confirm publisher, dates, rights and stop or school identity. Old school lists and expired feeds remain historical.               |
| 5     | Add HCP RGPH 2024 aggregates at their published levels.                                                                         | Match administrative codes and dates. Show contextual totals at that level only.                                                  |
| 6     | Evaluate Overture Places as an optional second POI source.                                                                      | Check source-level licenses, local usefulness and overlap before conflation. Keep provenance and rights separable.                |
| 7     | Conduct a stratified local validation exercise with authorized observations.                                                    | Agree acceptable completeness, positional accuracy and freshness thresholds before publishing comparisons.                        |

## Preparation plan

Use Python, GeoPandas and Shapely offline. Preserve immutable raw snapshots and generate reproducible derived layers in a later approved phase. Record source release, retrieval time, checksum, license, attribution, CRS, bounding geometry, transformations and processing version. Keep raw IDs and original tags alongside normalized categories. Avoid publishing unnecessary contact information.

For cafés, start with amenity=cafe and review borderline cases separately. Retain nodes and areas, resolve duplicate representations and use an interior point for polygon display. Preserve uncertain and lifecycle-tagged records for review. Never assume an absent opening-hours tag means closed.

For walking, construct a connected, mode-specific graph using access, crossings, bridges, tunnels and direction restrictions where documented. Distinguish straight-line buffers from network distance. For transit, consolidate related platforms into stations only under a documented rule. Use service dates and exceptions for GTFS-derived frequency.

For offices, distinguish point establishments from land-use polygons and buildings. For education, distinguish school campuses, individual buildings and private institutions where possible. Other POIs should be selected for a stated indicator and not merged into a generic demand count.

## Future publication controls

Provide a data dictionary and layer-specific quality report. Store version and coverage with every indicator. Show missing data explicitly. Use the same boundary, radius, snapshot, method and inclusion rules for candidate comparisons. Keep indicators descriptive and avoid presenting them as forecasts of commercial success.

Before combining databases, review ODbL share-alike and other source terms with the project owner. Separate source layers and provenance help review but do not by themselves settle derivative-database obligations. No production ingestion is approved by this research document.
