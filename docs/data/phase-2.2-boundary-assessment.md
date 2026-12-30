# Phase 2.2 boundary assessment

## Extent under review

The Phase 2.1 selection is a rectangle in EPSG:4326, west -7.8, south 33.48, east -7.45, north 33.7. The extractor selects full OSM geometries that intersect this envelope. It does not clip features to the rectangle. The envelope is not an administrative boundary.

## OSM commune and prefecture candidates

The pinned snapshot has commune candidate relation 4072985, tagged with HCP reference 06.141.01.0 and admin_level 8, and prefecture candidate relation 2523504, tagged 06.141 and admin_level 5. Both assemble as valid MultiPolygons. All source outer and inner ring way members and referenced nodes were present in the member check.

| Measurement in EPSG:32629 | Value |
| --- | ---: |
| Commune candidate area | 216.111610 km² |
| Prefecture candidate area | 216.533680 km² |
| Commune candidate outside prefecture | 0.000000000 km² |
| Prefecture candidate outside commune | 0.422070 km² |
| Symmetric difference | 0.422070 km² |

The prefecture candidate difference exactly matches OSM Méchouar relation 4748610, whose candidate polygon measures 0.422070 km². Symmetric difference between the prefecture-minus-commune geometry and this Méchouar geometry is 0.000000000 km². This is an observation about these OSM relations. It does not establish legal boundary authority.

The OSM envelope contains the commune candidate in full. Among selected rows, geometry-level membership against that OSM polygon is summarized below. Rows classified outside are potential out-of-study-area data if the commune candidate is eventually adopted. The boundary itself remains provisional.

| Layer | Fully within candidate | Outside candidate | Crosses/touches | Null geometry |
| --- | ---: | ---: | ---: | ---: |
| cafes | 654 | 40 | 0 | 0 |
| roads | 45300 | 9676 | 237 | 16 |
| transport | 1819 | 172 | 0 | 3 |
| education | 502 | 37 | 0 | 0 |
| offices-commercial | 2115 | 96 | 0 | 0 |
| cafe-review | 746 | 17 | 0 | 0 |
| boundaries | 111 | 5 | 37 | 0 |

The “outside” count is based on the complete extracted geometry and this OSM candidate. It is not a count outside an official commune. Some line and polygon rows cross the candidate boundary, so representative-point counts alone would understate truncation or spillover.

## OSM arrondissement candidate comparison

The pinned snapshot contains 16 level-10 relations whose HCP-like references match the expected two-digit suffix pattern. Their union covers the commune candidate with no measurable gap. Their summed overlap is within floating-point rounding of zero. These results show internal consistency in this OSM snapshot only. They do not verify official subdivision geometry or code dates. OSM references with punctuation were normalized only for this candidate review and remain unchanged in the source layer.

Area-normalized row counts by arrondissement candidate are in [subdivision-density.csv](../../data/processed/quality-review/subdivision-density.csv). These are mapping counts. They do not measure demand, access or true facility prevalence.

## Authoritative alternatives and evidence status

- The [HCP 2024 regional census page](https://www.hcp.ma/reg-casablanca/RGPH-2024_r14.html) and [2024 communal profiles](https://www.hcp.ma/reg-casablanca/docs/docs/Fiches%20communales%20Region%20Casablanca-Settat.pdf) provide current statistical and thematic map context. The HCP describes maintaining geographic databases and administrative boundaries for census work, but a reusable boundary file, its identifier, CRS and reuse terms were not found in the reviewed public material.
- The municipality describes its 16 arrondissements on [CasablancaCity](https://www.casablancacity.ma/fr/article/297/les-arrondissements-de-la-commune-de-casablanca). The indexed [CasaSIG ArcGIS item](https://www.casasig.ma/arcgis/rest/services/ReseauRoutier/Arrondissements/MapServer/info/iteminfo) is a promising lead. Direct service metadata access failed local TLS certificate verification. Service publisher, geometry, CRS, effective date and licensing therefore remain unverified here.
- [ANCFCC mapping products](https://www.ancfcc.gov.ma/produits-et-formalit%C3%A9s/produits/cartographie/) include administrative cartography. The public product information does not give a directly downloadable Casablanca commune or arrondissement vector with reuse terms.
- A [public procurement notice](https://www.marchespublics.gov.ma/bdc/entreprise/consultation/show/339879) requests current official regional administrative vector layers. It confirms a procurement requirement, not public availability or a license for the requested data.
- [geoBoundaries Morocco ADM2](https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/) describes 75 OSM/Wambacher-sourced units under ODbL, represented year 2017 with source update date January 2023. ADM2 is not evidence of a Casablanca commune boundary.
- Third-party OSM-derived [Morocco communes boundaries](https://communes.pages.dev/fr/docs/downloads/) are available under ODbL. Their provenance does not make them official.

## Decision and next boundary action

Do not label either OSM polygon official or use the prefecture polygon as a silent replacement. Request a dated vector boundary from Commune de Casablanca or the competent authority, plus source authority, official code, effective date, CRS, precision/generalization description and explicit reuse permission. Preserve commune, prefecture, Méchouar, prefectures d'arrondissement and arrondissement geometries as distinct levels. Until then, cite all spatial statistics as provisional OSM-candidate comparisons.
