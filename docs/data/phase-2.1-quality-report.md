# Phase 2.1 quality report

## Scope and interpretation

These are observed OSM feature rows intersecting the provisional WGS 84 envelope (-7.80, 33.48, -7.45, 33.70), not verified businesses or an official commune inventory. Full geometries are retained, including portions outside the envelope. A source object can contribute to multiple categories. Absence of a feature does not establish absence on the ground.

Snapshot replication time: 2026-12-28T21:21:02Z. SHA-256: `a95654f0084cc8f562d4a076e7731b2655d35f2fb5900322daa8c2cf42ed0be9`. The independent validator re-read the layers and confirmed checksum, row counts, category counts and geometry types.

## Counts and checks

| Layer | Rows | Distinct OSM objects | Geometry types | Missing name | Hours present | Lifecycle tags | Duplicate flags | Invalid | Null/empty | Out of range |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cafes | 694 | 694 | Point 675, Polygon 19 | 141 | 38 | 0 | 0 | 0 | 0 | 0 |
| roads | 55229 | 55229 | LineString 49163, MultiPolygon 30, Point 5950, Polygon 70, null 16 | 44355 | 0 | 119 | 0 | 0 | 16 | 0 |
| transport | 1994 | 1994 | LineString 7, MultiPolygon 2, Point 1904, Polygon 78, null 3 | 99 | 1 | 2 | 838 | 0 | 3 | 0 |
| education | 539 | 539 | MultiPolygon 3, Point 188, Polygon 348 | 101 | 21 | 0 | 0 | 0 | 0 | 0 |
| offices-commercial | 2211 | 2208 | Point 1956, Polygon 255 | 483 | 147 | 0 | 52 | 0 | 0 | 0 |
| cafe-review | 763 | 762 | Point 757, Polygon 6 | 179 | 61 | 0 | 6 | 0 | 0 | 0 |
| boundaries | 153 | 153 | LineString 85, MultiPolygon 62, Polygon 6 | 87 | 0 | 0 | 0 | 0 | 0 | 0 |

Coordinates are EPSG:4326 longitude/latitude. Range checks test global valid longitude/latitude bounds. Duplicate flags use representative points in EPSG:32629 and a 20 m same-name or 5 m cross-primitive heuristic. Flags count rows, not pairs. No records were merged. Lifecycle checks cover explicit lifecycle keys on selected objects only. Missing hours or lifecycle tags cannot establish operating status.

## Missing attributes

Counts below are missing or empty values, including keys that may be inapplicable to a category.

- **cafes** — `name` 141, `opening_hours` 656, `cuisine` 642, `access` 694
- **roads** — `name` 44355, `highway` 0, `foot` 54292, `access` 54088, `surface` 27609, `sidewalk` 54962
- **transport** — `name` 99, `ref` 1085, `network` 235, `operator` 874, `public_transport` 8
- **education** — `name` 101, `operator` 505, `operator:type` 480, `school` 538
- **offices-commercial** — `name` 483, `office` 1708, `shop` 668, `landuse` 2040
- **cafe-review** — `name` 179, `opening_hours` 702, `cuisine` 548
- **boundaries** — `name` 87, `admin_level` 0, `ref:MA:HCP` 119, `boundary` 0

## Geographic distribution

Occupied 0.05° grid cells use each feature's representative point. Cells can extend beyond the envelope for large intersecting features. Sparse or empty cells may reflect water, land use, mapping effort or extraction scope. These observations do not prove coverage gaps on the ground.

| Layer | Occupied cells | Most populated cells (west, south → rows) |
| --- | ---: | --- |
| cafes | 18 | `-7.65,33.55` → 315; `-7.70,33.55` → 62; `-7.60,33.55` → 61 |
| roads | 34 | `-7.65,33.55` → 10720; `-7.70,33.55` → 6512; `-7.60,33.55` → 6425 |
| transport | 23 | `-7.65,33.55` → 399; `-7.60,33.55` → 364; `-7.55,33.55` → 204 |
| education | 22 | `-7.65,33.55` → 152; `-7.70,33.55` → 81; `-7.60,33.55` → 57 |
| offices-commercial | 23 | `-7.65,33.55` → 1119; `-7.70,33.55` → 206; `-7.60,33.55` → 199 |
| cafe-review | 19 | `-7.65,33.55` → 465; `-7.70,33.55` → 66; `-7.60,33.55` → 54 |
| boundaries | 32 | `-7.65,33.55` → 33; `-7.60,33.55` → 27; `-7.70,33.55` → 13 |

## Category counts

Counts are selection rows. Review classes remain separate from cafés.

### cafes

| Category | Rows |
| --- | ---: |
|`amenity=cafe` | 694 |

### roads

| Category | Rows |
| --- | ---: |
|`highway=residential` | 25677 |
|`highway=footway` | 7526 |
|`highway=service` | 6922 |
|`highway=crossing` | 5950 |
|`highway=tertiary` | 2186 |
|`highway=secondary` | 1595 |
|`highway=primary` | 1410 |
|`highway=unclassified` | 845 |
|`highway=living_street` | 795 |
|`highway=track` | 756 |
|`highway=trunk` | 577 |
|`highway=pedestrian` | 502 |
|`highway=path` | 210 |
|`highway=steps` | 171 |
|`highway=motorway` | 101 |
|`highway=construction` | 4 |
|`highway=cycleway` | 2 |

### transport

| Category | Rows |
| --- | ---: |
|`public_transport=platform` | 1777 |
|`public_transport=stop_position` | 184 |
|`public_transport=station` | 22 |
|`highway=bus_stop` | 6 |
|`public_transport=stop_area` | 3 |
|`railway=station` | 1 |
|`railway=tram_stop` | 1 |

### education

| Category | Rows |
| --- | ---: |
|`amenity=school` | 428 |
|`amenity=college` | 37 |
|`amenity=university` | 31 |
|`amenity=driving_school` | 21 |
|`amenity=kindergarten` | 10 |
|`amenity=language_school` | 8 |
|`amenity=music_school` | 4 |

### offices-commercial

| Category | Rows |
| --- | ---: |
|`shop=supermarket` | 374 |
|`office=government` | 135 |
|`office=telecommunication` | 128 |
|`shop=convenience` | 110 |
|`shop=clothes` | 103 |
|`landuse=commercial` | 97 |
|`landuse=retail` | 72 |
|`office=company` | 71 |
|`shop=bakery` | 66 |
|`shop=sports` | 66 |
|`shop=butcher` | 50 |
|`shop=hairdresser` | 49 |
|`shop=optician` | 42 |
|`shop=hardware` | 41 |
|`office=insurance` | 39 |
|`shop=car_repair` | 39 |
|`shop=furniture` | 38 |
|`shop=travel_agency` | 32 |
|`shop=car` | 30 |
|`shop=mall` | 25 |
|`shop=telecommunication` | 25 |
|`shop=shoes` | 23 |
|`shop=florist` | 22 |
|`shop=electronics` | 21 |
|`shop=books` | 20 |
|`shop=jewelry` | 18 |
|`office=educational_institution` | 16 |
|`office=diplomatic` | 15 |
|`office=estate_agent` | 14 |
|`office=financial` | 13 |
|`shop=beauty` | 13 |
|`shop=pastry` | 13 |
|`shop=cosmetics` | 12 |
|`shop=dry_cleaning` | 12 |
|`shop=motorcycle` | 12 |
|`shop=doityourself` | 11 |
|`office=yes` | 10 |
|`shop=gift` | 10 |
|`shop=medical_supply` | 10 |
|`shop=perfumery` | 10 |
|`office=consulting` | 9 |
|`shop=alcohol` | 9 |
|`shop=mobile_phone` | 9 |
|`shop=photo` | 9 |
|`shop=chemist` | 8 |
|`shop=coffee` | 8 |
|`shop=variety_store` | 8 |
|`shop=yes` | 8 |
|`office=ngo` | 7 |
|`shop=car_parts` | 7 |
|`shop=chocolate` | 7 |
|`shop=dairy` | 7 |
|`shop=department_store` | 7 |
|`shop=kiosk` | 7 |
|`shop=computer` | 6 |
|`shop=greengrocer` | 6 |
|`shop=lighting` | 6 |
|`shop=pet` | 6 |
|`shop=stationery` | 6 |
|`office=it` | 5 |
|`shop=copyshop` | 5 |
|`shop=laundry` | 5 |
|`shop=money_lender` | 5 |
|`shop=musical_instrument` | 5 |
|`shop=trade` | 5 |
|`shop=watches` | 5 |
|`office=employment_agency` | 4 |
|`shop=confectionery` | 4 |
|`shop=interior_decoration` | 4 |
|`shop=ticket` | 4 |
|`shop=tobacco` | 4 |
|`shop=toys` | 4 |
|`office=lawyer` | 3 |
|`office=research` | 3 |
|`office=security` | 3 |
|`shop=appliance` | 3 |
|`shop=bathroom_furnishing` | 3 |
|`shop=fabric` | 3 |
|`shop=grocery` | 3 |
|`shop=houseware` | 3 |
|`shop=kitchen` | 3 |
|`shop=seafood` | 3 |
|`shop=tiles` | 3 |
|`shop=tyres` | 3 |
|`office=architect` | 2 |
|`office=chamber` | 2 |
|`office=construction_company` | 2 |
|`office=energy_supplier` | 2 |
|`office=logistics` | 2 |
|`office=notary` | 2 |
|`office=water_utility` | 2 |
|`shop=deli` | 2 |
|`shop=electrical` | 2 |
|`shop=lottery` | 2 |
|`shop=massage` | 2 |
|`shop=nuts` | 2 |
|`shop=repair` | 2 |
|`shop=second_hand` | 2 |
|`office=accountant` | 1 |
|`office=advertising_agency` | 1 |
|`office=coaching` | 1 |
|`office=commercial` | 1 |
|`office=electricité` | 1 |
|`office=engineer` | 1 |
|`office=foundation` | 1 |
|`office=it_office` | 1 |
|`office=media` | 1 |
|`office=moving_company` | 1 |
|`office=newspaper` | 1 |
|`office=physician` | 1 |
|`office=religion` | 1 |
|`shop=animal` | 1 |
|`shop=baby_goods` | 1 |
|`shop=bed` | 1 |
|`shop=bicycle` | 1 |
|`shop=bookmaker` | 1 |
|`shop=boutique` | 1 |
|`shop=camera` | 1 |
|`shop=carpet` | 1 |
|`shop=collector` | 1 |
|`shop=craft` | 1 |
|`shop=e-cigarette` | 1 |
|`shop=estate_agent` | 1 |
|`shop=event_planner` | 1 |
|`shop=fashion_accessories` | 1 |
|`shop=garden_centre` | 1 |
|`shop=herbalist` | 1 |
|`shop=hvac` | 1 |
|`shop=leather` | 1 |
|`shop=motorcycle_repair` | 1 |
|`shop=music` | 1 |
|`shop=nutrition_supplements` | 1 |
|`shop=outdoor` | 1 |
|`shop=paint` | 1 |
|`shop=spices` | 1 |
|`shop=tailor` | 1 |
|`shop=tattoo` | 1 |
|`shop=wallpaper` | 1 |
|`shop=wholesale` | 1 |

### cafe-review

| Category | Rows |
| --- | ---: |
|`amenity=restaurant` | 466 |
|`amenity=fast_food` | 172 |
|`shop=bakery` | 66 |
|`amenity=bar` | 47 |
|`shop=coffee` | 8 |
|`amenity=pub` | 3 |
|`cafe=yes` | 1 |

### boundaries

| Category | Rows |
| --- | ---: |
|`admin_level=9` | 38 |
|`admin_level=10` | 35 |
|`admin_level=5` | 22 |
|`admin_level=11` | 20 |
|`admin_level=6` | 20 |
|`admin_level=8` | 13 |
|`admin_level=7` | 3 |
|`admin_level=2` | 1 |
|`admin_level=4` | 1 |

## Limitations

The envelope has no verified administrative status. OSM mapping is uneven and may contain stale or overlapping representations. Public transport platforms and stop positions are different objects and may refer to one stop. Road proximity does not establish pedestrian access. Shop and office tags do not establish employment or commercial activity. No analytical scores were computed.

Extraction diagnostics: `{"unassembled_local_relation": 19}`. Unassembled local relations retain their tags and members with null geometry. See the boundary member check and acquisition report for the authority limitation.
