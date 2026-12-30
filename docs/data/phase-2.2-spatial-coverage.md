# Phase 2.2 spatial coverage assessment

## Method

This review uses 2 km square cells in EPSG:32629. Each row is assigned to the cell containing its representative point when that point is inside the OSM commune candidate. It also reports row density per square kilometre in each OSM arrondissement candidate. Densities describe OSM feature representation in this snapshot. They do not measure population, commercial demand, pedestrian access or ground truth.

The 16 OSM arrondissement candidate polygons cover the OSM commune candidate with zero measured gap and negligible floating-point overlap. This is an internal OSM consistency check. The polygons are not verified official boundaries. Full methods and row-level results are in [spatial-grid.csv](../../data/processed/quality-review/spatial-grid.csv), [subdivision-density.csv](../../data/processed/quality-review/subdivision-density.csv) and [boundary-membership.csv](../../data/processed/quality-review/boundary-membership.csv).

## Candidate-boundary membership

The following counts compare full geometries to OSM relation 4072985. “Outside” means the feature does not intersect that OSM candidate. Cross-boundary features remain uncut. These are provisional comparisons, not official-area exclusions.

| Layer | Fully inside | Outside | Crosses/touches | Null geometry | Missing name |
| --- | ---: | ---: | ---: | ---: | ---: |
| cafes | 654 | 40 | 0 | 0 | 141 |
| roads | 45300 | 9676 | 237 | 16 | 44355 |
| transport | 1819 | 172 | 0 | 3 | 99 |
| education | 502 | 37 | 0 | 0 | 101 |
| offices-commercial | 2115 | 96 | 0 | 0 | 483 |
| cafe-review | 746 | 17 | 0 | 0 | 179 |
| boundaries | 111 | 5 | 37 | 0 | 87 |

Most boundary spillover occurs in the larger road layer. There are 237 road features crossing or touching the OSM commune candidate and 16 with null geometry. The selected extract envelope contains the whole OSM candidate; the selected OSM candidate itself has no area outside the rectangular extraction envelope. The full selected geometries can extend outside the extract envelope because selection retains intersecting features uncut.

## Cell coverage and concentrations

The OSM candidate intersects 82 cells of 2 km by 2 km, after considering partial cells along its boundary. Counts of zero representative points are cafes 32, roads 4, transport 16, education 31, offices/commercial 21 and café-review 37. A zero is an observed absence from the selected OSM rows in that cell. It does not establish that no feature exists there. It may reflect land use, water, mapping completeness, tags or boundary choices.

## Comparison by OSM arrondissement candidates

| Layer | Subdivisions | Lowest rows/km² | Highest rows/km² |
| --- | ---: | --- | --- |
| cafes | 16 | Arrondissement de Hay Mohammadi (0.7216) | Arrondissement de Sidi Belyout (19.7593) |
| roads | 16 | Arrondissement de Sidi Moumen (134.6544) | Arrondissement du Maârif (459.2834) |
| transport | 16 | Arrondissement d'Anfa (4.6747) | Arrondissement d'Al Fida (21.6128) |
| education | 16 | Arrondissement des Roches noires (0.8163) | Arrondissement du Maârif (6.7791) |
| offices-commercial | 16 | Arrondissement de Sbata (2.6534) | Arrondissement du Maârif (48.6642) |

Road rows/km² count mixed road ways, road nodes and relations. They are not network length. The density table also gives summed mapped road-line kilometres per square kilometre, but those lengths are not routable or pedestrian-accessible network measures. Rows may represent construction, service roads, crossings or duplicate topology.

## Missing attributes

These are actual empty/missing tag counts from layer rows. Some fields do not apply to every object. Review fields are not evidence of business or service status.

- **cafes** — `name` 141 missing, `opening_hours` 656 missing, `cuisine` 642 missing, `access` 694 missing.
- **roads** — `name` 44355 missing, `highway` 0 missing, `foot` 54292 missing, `access` 54088 missing, `surface` 27609 missing, `sidewalk` 54962 missing.
- **transport** — `name` 99 missing, `ref` 1085 missing, `network` 235 missing, `operator` 874 missing, `public_transport` 8 missing.
- **education** — `name` 101 missing, `operator` 505 missing, `operator:type` 480 missing, `school` 538 missing.
- **offices-commercial** — `name` 483 missing, `office` 1708 missing, `shop` 668 missing, `landuse` 2040 missing.
- **cafe-review** — `name` 179 missing, `opening_hours` 702 missing, `cuisine` 548 missing.
- **boundaries** — `name` 87 missing, `admin_level` 0 missing, `ref:MA:HCP` 119 missing, `boundary` 0 missing.

## Interpretation

Cell concentrations show where this OSM snapshot has more tagged feature rows. They do not indicate commercial demand or opportunity. Empty cells cannot be described as confirmed zero-feature areas. The OSM city polygon and the rectangle should not be presented as a final Casablanca administrative study boundary.
