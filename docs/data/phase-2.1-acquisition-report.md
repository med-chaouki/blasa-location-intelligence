# Phase 2.1 acquisition and boundary validation

## Decision

The Commune de Casablanca study boundary remains **provisional**. No geometry with both verified official provenance and clear reuse terms was obtained. The extraction uses the rectangle west −7.80, south 33.48, east −7.45, north 33.70 in WGS 84 longitude/latitude. This is a processing envelope chosen for exploration, not the commune, prefecture, or metropolitan boundary. Features intersecting it are retained in full. No administrative clipping or business census is claimed.

## Boundary investigation

| Candidate | Issuer and evidence | Identifier and date | CRS and reuse | Outcome |
| --- | --- | --- | --- | --- |
| Commune de Casablanca | HCP regional census publications identify communes and provide communal profiles [HCP RGPH 2024](https://www.hcp.ma/reg-casablanca/RGPH-2024_r14.html). The [Bulletin officiel census decree](https://communenador.ma/sites/default/files/inline-files/%D8%A7%D9%84%D9%85%D8%B1%D8%B3%D9%88%D9%85%20%D8%B1%D9%82%D9%85%202.24.1009%20%D8%A8%D8%A7%D9%84%D9%85%D8%B5%D8%A7%D8%AF%D9%82%D8%A9%20%D8%B9%D9%84%D9%89%20%D8%A7%D9%84%D8%A3%D8%B1%D9%82%D8%A7%D9%85%20%D8%A7%D9%84%D9%85%D8%AD%D8%AF%D8%AF%20%D8%A8%D9%87%D8%A7%20%D8%B9%D8%AF%D8%AF%20%D8%A7%D9%84%D8%B3%D9%83%D8%A7%D9%86%20%D8%A7%D9%84%D9%82%D8%A7%D9%86%D9%88%D9%86%D9%8A%D9%8A%D9%86%20%D8%A8%D8%A7%D9%84%D9%85%D9%85%D9%84%D9%83%D8%A9.pdf#page=77) identifies the commune. | Census geographic code 06.141.01.0, RGPH 2024. Geometry effective date unverified. | No vector CRS or vector reuse terms verified. | Request a dated, licensed commune geometry from the municipality or competent mapping authority. |
| Préfecture de Casablanca | [HCP administrative nomenclature](https://www.hcp.ma/file/232115/#page=35) and [regional communal profiles](https://www.hcp.ma/reg-casablanca/docs/docs/Fiches%20communales%20-%20Prefecture%20Casablanca%20modifiees.pdf#page=14) document the prefecture. | HCP nomenclature code 141, not a verified geometry ID. Census materials provide context, not a boundary effective date. | Published documents, no verified vector CRS or open geometry license. | Distinct administrative extent, not a substitute for the commune. |
| Casablanca arrondissements | The [municipal arrondissement page](https://sbata.casablancacity.ma/fr/article/297/les-arrondissements-de-la-commune-de-casablanca) and HCP census tables document the subdivision. A [CasaSIG service listing](https://www.casasig.ma/arcgis/rest/services/ReseauRoutier/Arrondissements/MapServer/info/iteminfo) was indexed, but direct metadata requests failed TLS certificate verification. | Census examples Mers-Sultan 06.141.01.13, Hay-Mohammadi 06.141.01.25, Sidi Moumen 06.141.01.53. RGPH 2024, geometry effective dates unknown. | Service CRS and reuse terms unverified. | No authoritative reusable geometry confirmed. Do not treat indexed service titles as permission. |

[ANCFCC cartography](https://www.ancfcc.gov.ma/produits-et-formalit%C3%A9s/produits/cartographie/) describes mapping products. Obtain the correct issuing authority, version, CRS, administrative identifiers and written reuse terms before adopting a geometry. Municipal, prefectural and wider metropolitan extents must be tracked separately.

## Alternatives

- [geoBoundaries Morocco ADM2 metadata](https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/) identifies dataset MAR-ADM2-96644757, 75 units, represented year 2017, source OpenStreetMap/Wambacher, ODbL 1.0, source updated January 2023. [GeoJSON access](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/MAR/ADM2/geoBoundaries-MAR-ADM2.geojson). GeoJSON is conventionally WGS 84; actual coordinates and geometry were not inspected. ADM2 is not a commune or arrondissement dataset. The metadata does not establish official authority.
- OSM administrative relations in the acquired snapshot are candidates only. Their IDs, tags and geometries are retained in the provisional boundaries layer. OSM admin levels are tagging conventions, not proof of legal status. Compare names and references against official documents before assigning a level.
- The third-party [morocco-communes geometry documentation](https://github.com/zkousama/morocco-communes/blob/main/data/v1/geometry/README.md) describes OSM-derived commune and arrondissement geometries and HCP references. Its simplification and ODbL provenance do not establish official authority. It is a discovery aid only.

No official vector was available for a geometric overlay. The comparison above concerns provenance, administrative level and published metadata. It does not establish boundary agreement or positional accuracy.

### Observed OSM candidates

The pinned snapshot contains [relation 4072985](https://www.openstreetmap.org/relation/4072985), tagged as the commune with admin level 8 and HCP reference 06.141.01.0, and [relation 2523504](https://www.openstreetmap.org/relation/2523504), tagged as the prefecture with admin level 5 and reference 06.141. Both assembled to valid MultiPolygons. All 24 and 23 ring-way members respectively were present, with no missing referenced nodes or odd endpoint degrees. These checks establish source completeness for the tested rings, not legal authority.

The OSM geometries differ by approximately 0.422 km² in symmetric difference in EPSG:32629. Their projected areas are approximately 216.112 km² and 216.534 km² respectively. These are measurements of the OSM representations, not official area figures. Do not substitute one for the other.

The snapshot also contains 16 level-10 arrondissement relations with HCP-like references. Several references have trailing periods in OSM and must be reviewed before matching. Examples include [Anfa](https://www.openstreetmap.org/relation/2801287), [Mers Sultan](https://www.openstreetmap.org/relation/2801453) and [Sidi Moumen](https://www.openstreetmap.org/relation/2801372). OSM also represents Méchouar separately. The [inspection script](../../scripts/gis/inspect_boundaries.py) records candidate IDs, references, validity and bounds in the ignored processed directory. No OSM relation was adopted as the official study boundary.

## Snapshot

The [Geofabrik Morocco directory](https://download.geofabrik.de/africa/morocco/) supplied the public PBF recorded in [source-manifest.json](source-manifest.json). The resolved dated URL, retrieval time, byte size, SHA-256, HTTP metadata and PBF replication timestamp are recorded there. The unchanged original is read-only locally and ignored by Git. A latest URL is mutable, so use the resolved dated URL and recorded checksum when restoring the snapshot. Geofabrik's extract envelope is not an administrative boundary.

OpenStreetMap data is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Attribute [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) in derived products and review attribution, database sharing and derivative database obligations before public distribution. Geofabrik is the extract distributor. No license is inferred for official documents or external boundary services.

## Reproduction

From the repository root, create a Python virtual environment and install `scripts/gis/requirements.txt`. Run `python scripts/gis/acquire_osm.py` only if the original and manifest do not already exist. The script refuses to replace them. Run `python scripts/gis/extract_candidates.py` to verify the hash, parse the PBF and write provisional GeoJSONL layers and a quality summary under `data/processed/casablanca-provisional/`. See the [data dictionary](phase-2.1-data-dictionary.md) and [quality report](phase-2.1-quality-report.md).

For the existing pinned manifest, restore a missing snapshot with `python scripts/gis/acquire_osm.py --restore`. This uses the dated URL and checks the recorded size, hash and timestamp before installing the file. A partial download is retained on failure for inspection.

After extraction, run `python scripts/gis/validate_layers.py`, `python scripts/gis/inspect_boundaries.py` and `python scripts/gis/write_quality_report.py`. Run regression tests with `python -m unittest discover -s scripts/gis -p "test_*.py"`. The inspection script checks member availability in the original PBF. Generated quality tables are reproducible from the local outputs.

On Windows, from the repository root

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/gis/requirements.txt
# Only if the pinned PBF is missing
.\.venv\Scripts\python.exe scripts/gis/acquire_osm.py --restore
.\.venv\Scripts\python.exe scripts/gis/extract_candidates.py
.\.venv\Scripts\python.exe scripts/gis/validate_layers.py
.\.venv\Scripts\python.exe scripts/gis/inspect_boundaries.py
.\.venv\Scripts\python.exe scripts/gis/write_quality_report.py
.\.venv\Scripts\python.exe -m unittest discover -s scripts/gis -p "test_*.py"
```
