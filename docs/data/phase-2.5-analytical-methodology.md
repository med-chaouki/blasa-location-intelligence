# Phase 2.5 — Initial café analytical methodology

## Purpose and status

This is a descriptive methodology proposal for a future initial release. It defines transparent measures from the current OSM snapshot; it does not implement analysis, create scores or establish a complete Casablanca business inventory. No metric should be published as current until the study boundary, dataset version and coverage treatment are disclosed.

## Geographic and measurement conventions

- Store source geography as EPSG:4326 longitude/latitude.
- Perform local metric distance, area and buffer operations in EPSG:32629. Reassess the projection before expanding far beyond Casablanca.
- Keep Commune de Casablanca, Préfecture de Casablanca, Méchouar, prefectures d’arrondissement and arrondissements distinct. The available OSM boundaries are provisional.
- Use the same boundary release, OSM snapshot, feature filters, geometry rules, radius and CRS for candidates being compared.

## Indicator definitions

### 1. Café inclusion and counting

The initial source class is the exact OSM predicate `amenity=cafe`. Keep restaurants, fast food, bars, pubs, bakeries and `shop=coffee` in separate review classes. A `cafe=yes` tag alone is not a confirmed café.

Report counts as **mapped OSM café-tagged source objects**. Count distinct OSM `(osm_type, osm_id)` within the selected layer, and retain node and way/polygon totals separately. Never describe this as the number of all cafés or all operating cafés. Do not merge a nearby node and area solely because their names or positions are similar. If a future reviewed entity grouping is created, retain source object IDs and publish the grouping rule and unresolved cases.

### 2. Nearby café counts and radius

Transform candidate coordinates and source geometry to EPSG:32629 before measuring a user-selected radius in metres. For points, include the mapped object when its point is within the radius. For polygonal café features, include the polygon when it intersects the radius buffer and report the polygon treatment separately. Deduplicate only repeated rows for the same OSM object within the same selected class; do not conflate node/way objects into one establishment.

Display the metric name, radius, snapshot date, boundary status and inclusion rule. An absent mapped object is unknown coverage, not confirmed zero supply.

### 3. Boundary-edge treatment

Do not clip original source geometry. For a candidate radius, the source extraction must extend at least that far beyond the analysis boundary and candidate, with sufficient margin for the relevant geometry or network operation. The current provisional rectangle is not an approved boundary and is not proof that all radius destinations are captured. If an analysis buffer touches or extends beyond available coverage, mark the result **edge-truncated / incomplete** and do not report it as complete. Keep candidate positions outside the provisional boundary identifiable.

### 4. Education proximity

Count mapped, tagged education objects by explicit category (for example school, kindergarten, college, university, language, music and driving school). Preserve campus polygons and point representations separately. OSM tags do not consistently establish public/private status, active operation, enrollment, capacity or pedestrian access. Describe this only as proximity to mapped tagged education features.

### 5. Commercial context

Keep `office=*` points, `shop=*` points and `landuse=commercial/retail` polygons as separate measures. A polygon’s area is not an establishment count. These tags do not establish tenants, operating status, floor area, employees, sales, demand or commercial intensity. Report mapped feature counts and polygon area separately with their denominators and category filters.

### 6. Public transport

The current layer contains platforms, stop positions, station tags, bus stops and stop-area relations. Straight-line distance to a mapped feature is only **proximity to an OSM transport representation**. It is not a deduplicated stop count, route availability, frequency, service span, station access or travel time. The 838 review flags and 436 candidate pairs are not confirmed duplicates. Do not collapse facilities until a reviewed grouping rule uses relationships, modes, route references, direction and service evidence.

### 7. Candidate comparison

Comparisons are methodologically comparable only when radius, OSM snapshot, boundary/version, categories, geometry inclusion rule, CRS and missing-data treatment match. If radii differ, show a prominent warning and permit metadata comparison only; do not normalize or fabricate results. Never calculate a composite opportunity or success score from these provisional data.

## Coverage and uncertainty labels

Use explicit states such as:

- **Mapped observation:** a source object satisfying a stated tag rule was present in this snapshot.
- **Provisional extent:** the geography is a candidate boundary or rectangular extraction envelope, not an authoritative study area.
- **Incomplete coverage:** a buffer touches extraction limits, geometry is null, or relevant class coverage is not established.
- **No mapped match:** the query returned no tagged source object; this is not a verified zero on the ground.
- **Unknown status:** operating status, access, hours or other attributes are absent or unverified.

Show snapshot date, source attribution, missing attribute counts and known overlap/duplicate-review flags. OSM feature density describes mapping representation, not actual commercial demand.

## Claims BLASA can and cannot make from current OSM data

BLASA can report reproducible counts and distances to **mapped, tag-selected source objects** for a specified snapshot, geometry rule, radius and provisional extent. It can show known missingness and boundary uncertainty.

BLASA cannot claim all cafés are mapped, that café-tagged objects are open, that a mapped zero means no café exists, that roads imply pedestrian access, that transport objects represent unique stops or active service, that office/shop tags measure employment, or that any spatial pattern predicts commercial success. The current data does not support demographic demand estimates or authoritative neighborhood-level indicators.
