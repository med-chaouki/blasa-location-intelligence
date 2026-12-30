# Phase 2.2 review artifact dictionary

Review files are derived from the pinned Phase 2.1 GeoJSONL layers. They are under the ignored `data/processed/quality-review/` directory and do not replace the Phase 2.1 layers. `review-summary.json` records the source PBF SHA-256, the SHA-256 for every processed layer, the analysis CRS and calculated summaries.

| File | Contents |
| --- | --- |
| `cafe-classification.csv` | One row per cafe or café-review category row, including source object reference, category, tagged classification, name, opening hours, lifecycle tags, geometry type, nearby cross-primitive candidates and complete source tags. A single OSM object can have multiple category rows. |
| `transport-features.csv` | One row per transport source row, with OSM type and ID, category, name, network, operator, ref, original duplicate flag, relation members and tags. |
| `transport-candidate-pairs.csv` | 436 undirected proximity/name candidate pairs. Fields include pair endpoints, tags/category summary, distance, rule, shared stop-area references and mode flags. Pairs can share endpoints. |
| `boundary-membership.csv` | Per row, intersection of its full geometry with the provisional OSM commune candidate, representative-point membership and a matching OSM arrondissement candidate code. It is not an official boundary assignment. |
| `spatial-grid.csv` | Every 2 km square intersecting the candidate commune polygon, per thematic layer, with partial candidate polygon area and the number of inside representative points. Zero means no selected OSM row representative point was counted in that cell. |
| `subdivision-density.csv` | Per OSM arrondissement candidate and thematic layer, candidate intersection area, representative-point row counts and rows/km². The roads layer also has mapped line kilometres and line kilometres/km². |
| `review-summary.json` | Machine-readable totals, candidate-boundary comparisons, missing selected attributes, spatial cell counts, café classification counts, transport pair counts and input fingerprints. |

Coordinates are read as RFC 7946 GeoJSON longitude/latitude (EPSG:4326). Distances and areas are measured after projection to WGS 84 / UTM zone 29N (EPSG:32629). Grid boundaries are multiples of 2,000 metres in the projected coordinate system.

Candidate pair rows are review leads. They do not identify a canonical business or stop. Keep source object type and ID in any later staging schema. Rows tagged with different categories may refer to one OSM object.

Reproduce with `.venv\Scripts\python.exe scripts/gis/review_quality.py` from the repository root. The script checks the raw checksum and hashes of all Phase 2.1 input layers before and after it writes this directory. Run focused tests with `.venv\Scripts\python.exe -m unittest discover -s scripts/gis -p "test_*.py"`.
