# Phase 2.3 — Casablanca boundary validation

## Decision

**The study boundary remains provisional.** The preserved OSM commune candidate has strong agreement with the sum of published HCP/Agence Urbaine areas, but that is only an area check. It does not verify the boundary's position, shape, legal status, or suitability for reuse. Per-unit comparisons contain substantial differences that cancel in the total. A municipal planning document also reports a conflicting 384 km² figure for Casablanca. No authoritative reusable commune geometry with documented CRS, effective date, and reuse terms was obtained in this phase.

Do not label the OSM relation official, do not substitute the prefecture boundary for the commune, and do not describe derived counts as an official Casablanca inventory.

## Scope and source evidence

The administrative concepts remain separate:

- **Commune de Casablanca candidate:** OSM relation 4072985, `admin_level=8`, HCP-like reference `06.141.01.0`; this is the proposed BLASA study area, still provisional.
- **Préfecture de Casablanca candidate:** OSM relation 2523504, `admin_level=5`, reference `06.141`; this is a different administrative level and includes the separately mapped OSM Méchouar candidate.
- **Méchouar candidate:** OSM relation 4748610, `admin_level=8`; keep separate from the commune.
- **Eight prefectures d'arrondissement:** HCP's 2024 table gives an area for each. They are not the 16 arrondissements.
- **Sixteen arrondissements:** separate lower-level OSM candidates; the Phase 2.2 review found their union internally covers the OSM commune candidate. That is an internal consistency observation, not independent validation.

The [HCP Casablanca-Settat 2024 territory and population table](https://www.hcp.ma/reg-casablanca/attachment/2921850/#page=8) explicitly identifies its source as HCP (RGPH 2024) and the Agence Urbaine. It reports 216.56 km² for the Casablanca Préfecture, 0.46 km² for Méchouar, and eight prefecture-of-arrondissement areas summing to 216.10 km². These are published rounded statistics, not a vector boundary or a license grant.

The [Commune de Casablanca Plan d'Action 2023–2028](https://www.casablancacity.ma/storage/photos/48/PAC%20Casablanca%202023-2028%20%5Bversion%20franc%CC%A7aise%20comple%CC%80te%5D1.pdf#page=18) reports “Superficie : 384 km²” alongside the 8 prefectures d'arrondissement and 16 arrondissements. The document does not clarify how this 384 km² extent relates to the HCP/Agence Urbaine 216.10/216.56 km² administrative figures. This discrepancy is unresolved; neither number is silently preferred as a geometry.

The municipal [arrondissement information page](https://www.casablancacity.ma/fr/article/297/les-arrondissements-de-la-commune-de-casablanca) confirms the 16-unit structure, but does not provide a downloadable boundary geometry with metadata and reuse terms. CasaSIG remains a lead only: service geometry, authority, effective date, CRS, and license were not verified. A third-party administrative-boundary source with restrictive reuse terms was not downloaded or used.

## Reproducible area checks

The unchanged Phase 2.1 PBF was re-hashed against `docs/data/source-manifest.json`; both SHA-256 values are `a95654f0084cc8f562d4a076e7731b2655d35f2fb5900322daa8c2cf42ed0be9`. Areas below were calculated from the existing provisional GeoJSONL boundary layer after projection from EPSG:4326 to EPSG:32629. EPSG:32629 is used as a local metric calculation CRS; this choice does not make any input boundary authoritative.

| Candidate measurement | OSM candidate | HCP / Agence Urbaine reference | Difference |
| --- | ---: | ---: | ---: |
| Commune vs sum of 8 prefectures d'arrondissement | 216.111610 km² | 216.10 km² | +0.011610 km² (+0.0054%) |
| Préfecture de Casablanca | 216.533680 km² | 216.56 km² | −0.026320 km² (−0.0122%) |
| Méchouar | 0.422070 km² | 0.46 km² | −0.037930 km² (−8.25%) |

The prefecture candidate minus the commune candidate is 0.422070 km² and matches the OSM Méchouar polygon in the Phase 2.2 overlay check. This is consistency among OSM candidates. The HCP area values are rounded and have no spatial geometry with which to measure positional agreement.

### Prefectures d'arrondissement: per-unit comparison

| Unit | HCP km² | OSM km² | Difference km² | Difference % of HCP |
| --- | ---: | ---: | ---: | ---: |
| Aïn Chock | 39.34 | 39.409 | +0.069 | +0.18% |
| Hay Hassani | 40.88 | 40.678 | −0.202 | −0.49% |
| Aïn Sebaâ–Hay Mohammadi | 26.34 | 27.057 | +0.717 | +2.72% |
| Al Fida–Mers Sultan | 7.44 | 7.486 | +0.046 | +0.62% |
| Ben M'sick | 7.68 | 10.268 | +2.588 | +33.70% |
| Casablanca-Anfa | 37.34 | 39.514 | +2.174 | +5.82% |
| Moulay Rachid | 18.80 | 13.334 | −5.466 | −29.07% |
| Sidi Bernoussi | 38.28 | 38.365 | +0.085 | +0.22% |
| **Sum** | **216.10** | **216.112** | **+0.012** | **+0.0054%** |

The sum is close while individual discrepancies are large, especially Ben M'sick and Moulay Rachid. This cancellation is why the overall area match cannot validate the component polygons. The table compares same-named OSM `admin_level=9` candidates to HCP's rounded administrative-unit areas; it does not establish whether the OSM rings or HCP area values have the correct effective date or definition. The per-unit output is preserved in the ignored review artifact [phase-2.3-boundary-validation.json](../../data/processed/quality-review/phase-2.3-boundary-validation.json).

## Geographic agreement and limits

Phase 2.2's geometry review found that OSM commune relation 4072985 lies within OSM prefecture relation 2523504 and that their 0.422070 km² difference corresponds to the OSM Méchouar relation. The 16 OSM `admin_level=10` candidate geometries were internally consistent with the candidate commune. These comparisons reuse the same OSM snapshot and are not independent evidence.

The numerical Phase 2.3 cross-check does **not** compute Hausdorff distance or symmetric difference against an official boundary because none was acquired. No official commune outline is available here to identify spatially misplaced edges or certify feature inclusion. The 384 km² figure is an area-definition conflict, not enough information to infer an alternative polygon or extent.

## Acquisition and licensing status

- **OSM snapshot:** retained unchanged at `data/raw/osm/morocco.osm.pbf`; manifest checksum matched. OSM data is ODbL 1.0; attribution is `© OpenStreetMap contributors`. See [OpenStreetMap's copyright and attribution page](https://www.openstreetmap.org/copyright). Candidate boundaries are OSM-derived and must remain labeled as such.
- **HCP/Agence Urbaine table:** used as a cited statistical area cross-check only. The accessed table does not state an open-data license or permission to redistribute a derived administrative boundary. No geometry was copied from it.
- **Municipal PAC:** used to identify the unresolved 384 km² statement. No geometry was extracted from its map.
- **Authoritative boundary geometry:** not acquired. Boundary permission, CRS, scale/generalization, effective date, official code, and responsible custodian remain unverified.

## Next action needed to close validation

Request from Commune de Casablanca / CasaSIG and, if needed, the competent HCP or Agence Urbaine office:

1. A dated vector for the commune, the Préfecture de Casablanca, Méchouar, eight prefectures d'arrondissement, and 16 arrondissements as separate levels.
2. Official identifiers and effective dates, with a statement of how the 384 km² planning figure relates to the HCP/Agence Urbaine values.
3. Source CRS, coordinate precision, topology/scale or generalization notes, and confirmation of the boundary's intended administrative meaning.
4. Written reuse terms that cover BLASA's commercial use and any redistribution of source or derived geometry.

After receipt, validate topology and compare the supplied commune geometry to OSM using projected area, intersection-over-union, symmetric difference, and boundary-distance measures. Preserve the supplied file unchanged and record its checksum. Until then, keep the study area provisional and use no official-boundary wording.

## Reproduction and checks

Run from the repository root:

```powershell
.venv\Scripts\python.exe scripts\gis\validate_boundaries_phase23.py
.venv\Scripts\python.exe -m unittest discover -s scripts\gis -p test_boundaries_phase23.py -v
```

The script verifies the raw PBF checksum, reads the existing provisional boundary layer, and writes only to `data/processed/quality-review/`. It does not alter the PBF or original extracted layers. Three focused tests passed. The installed Shapely version emitted a deprecation warning for `shapely.ops.transform`; the result was correct, but the script should be updated to the current Shapely transform API when the GIS environment is next refreshed.
