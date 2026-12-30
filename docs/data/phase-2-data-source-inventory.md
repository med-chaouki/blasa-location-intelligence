# Phase 2.0 — Casablanca data source inventory

Research reviewed 29 December 2026. This is a documentation review of provider pages and metadata. No datasets were downloaded, no feature counts or local completeness were measured, and no individual POIs were validated. Attributes below are documented or expected fields, not proof that they are populated in Casablanca.

## Geographic scope

Use **Commune de Casablanca** as the proposed initial study area, subject to obtaining and validating its current boundary. The commune, **Préfecture de Casablanca**, and **Casablanca-Settat** region are distinct administrative concepts. The functional metropolitan area may cross those boundaries and has no single adopted BLASA definition. An arrondissement is an administrative subdivision; a named neighborhood may have informal or overlapping limits. Do not infer equivalence from a shared name.

Record the source, administrative level, identifier, effective date, geometry and approval status of each boundary. Request the commune and prefecture geometries from the responsible authority. Until validated, label any working outline provisional. A metro study would require an explicit separate membership list or commuting definition. Use a documented buffer outside the study boundary for edge effects, and label it separately.

## Source register

Each item distinguishes documented availability from proposed use. Licensing must be checked against the exact release and resource before reuse.

### OSM Morocco extract — primary candidate

- **Source and access** — [Geofabrik Morocco](https://download.geofabrik.de/africa/morocco/index.html), [PBF endpoint](https://download.geofabrik.de/africa/morocco-latest.osm.pbf), [extract technical notes](https://download.geofabrik.de/technical.html). Country extract, to be clipped to the approved study area.
- **Format and currency** — OSM PBF, plus derived GeoPackage and Shapefile options. The index displayed recent modifications when reviewed. Record the actual extract timestamp and checksum at acquisition.
- **Rights** — [OSM ODbL and attribution](https://www.openstreetmap.org/copyright). Credit © OpenStreetMap contributors with a license link. Assess share-alike obligations for publicly used derivative databases and produced works before combining sources.
- **Limits and suitability** — Community mapping is uneven and may be stale. Prefer PBF for original tags, IDs and geometry. Use as a baseline, never as a complete business register. No Casablanca coverage estimate was established.

The following layers inherit the extract, license and unverified local completeness above. Tag fields are optional.

| Layer                 | Candidate tags and attributes                                                                                                                                                                                         | Geometry and suitability                                                                                                                                                       |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Cafés and amenities   | [amenity=cafe](https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dcafe), name, name:ar, name:fr, opening_hours, cuisine, address, access, lifecycle tags. Restaurants, fast food and bakeries remain separate classes. | Nodes or polygons. First candidate café inventory. A café inside another business may be missing or differently tagged. Do not treat coffee retail as a café automatically.    |
| Boundaries and places | boundary=administrative, admin_level, name, ref, wikidata, relation members, [place](https://wiki.openstreetmap.org/wiki/Key:place) values.                                                                           | Relations/polygons and place points. Useful for cross-checks and search, not proof of official neighborhood boundaries. Validate level semantics locally.                      |
| Roads and walking     | [highway](https://wiki.openstreetmap.org/wiki/Key:highway), footway, path, pedestrian, steps, sidewalk, foot, access, crossing, surface, bridge and layer.                                                            | Lines, nodes and relations. Candidate walking graph. Sidewalks and crossings may be incomplete and access may be unknown. Road centerlines alone do not establish walkability. |
| Public transport      | [Public transport tagging](https://wiki.openstreetmap.org/wiki/Public_transit), highway=bus_stop, railway=tram_stop or station, public_transport=platform, stop_position, stop_area, routes, name, operator.          | Nodes, ways, relations. Baseline stop locations. Platforms and stopping positions can describe the same stop; service frequency is generally not established.                  |
| Education             | [amenity](https://wiki.openstreetmap.org/wiki/Key:amenity) values school, kindergarten, college, university; name, operator, access.                                                                                  | Points or campus polygons. Candidate education destinations. Distinguish campus from buildings and public from private only when tagged.                                       |
| Offices and commerce  | [office](https://wiki.openstreetmap.org/wiki/Key:office), shop, landuse=retail or commercial, building use, name, operator.                                                                                           | Points, polygons and lines. Office POIs and commercial land use are different measures. Individual tenants and floors are often absent.                                        |
| Other POIs            | amenity=hospital, clinic, marketplace, pharmacy, place_of_worship; leisure and tourism tags where relevant.                                                                                                           | Points or polygons. Select purpose-specific classes and report their definitions. Avoid mixing unrelated amenities into one demand measure.                                    |

### Overpass API — exploratory access to OSM

- **Access** — [Overpass documentation and fair-use guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html), [OSM export](https://www.openstreetmap.org/export). Same OSM source and ODbL obligations as above.
- **Coverage and format** — Queryable OSM features within a supplied area, JSON or XML with tags and geometry depending on output settings. Currency depends on instance replication. Useful for small checks after approval.
- **Limits** — Public instances have quotas and discourage use as an application backend. No query or extract was run in this phase. Prefer the versioned country extract for repeatable bulk work.

### geoBoundaries gbOpen Morocco ADM2 — provisional boundary cross-check

- **Access** — [Morocco ADM2 metadata](https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/), [API documentation](https://www.geoboundaries.org/api). Metadata links to GeoJSON, simplified GeoJSON and archive formats.
- **Coverage and attributes** — Morocco administrative level 2 as defined by the provider, with boundary identifiers and names. Metadata lists OpenStreetMap/Wambacher as source, represented year 2017, source update January 2023. Build date is separate from boundary vintage.
- **Rights** — Metadata specifies ODbL 1.0. Credit geoBoundaries and underlying OSM contributors, link the license and evaluate derivative obligations.
- **Limits and suitability** — Not an authoritative current commune boundary. Do not assume ADM2 equals the Casablanca commune or neighborhood. Compare names and geometry with official administrative records before any use.

### HCP RGPH 2024 — official contextual statistics

- **Access** — [HCP legal population publication](https://www.hcp.ma/Population-legale-du-Royaume-du-Maroc-repartie-par-regions-provinces-et-prefectures-et-communes-selon-les-resultats-du_a3974.html), [Casablanca-Settat commune profiles](https://www.hcp.ma/reg-casablanca/RGPH-2024_r14.html), [interactive platform](https://www.hcp.ma/Plateforme-interactive-du-RGPH-2024_a4026.html).
- **Coverage and format** — Morocco, with published regional, prefectural/provincial and commune aggregates. Census reference year 2024. Publications and interactive tables/maps contain demographic and socioeconomic indicators; formats and granularity vary. No neighborhood-level population geometry was verified.
- **Rights** — Public access does not establish a blanket redistribution license. Confirm HCP terms and attribution for each resource before reuse. Microdata are not publicly released online according to [HCP](https://www.hcp.ma/file/248403/#page=19).
- **Limits and suitability** — Use for contextual aggregates only after matching geographic codes and vintages. Do not allocate commune totals to neighborhoods or buffers as observed population.

### Morocco Open Data school list — official, historical

- **Access** — [Public school list](https://www.data.gov.ma/data/fr/dataset/liste-des-etablissements-scolaires-publics), [school list by cycle](https://data.gov.ma/data/fr/dataset/listes-des-etablissements-scolaires-publics). Ministry of National Education publication on the national portal.
- **Coverage and format** — National public schools. Catalog describes names, addresses and contact fields, with CSV resources including an April 2011 list. Coordinates were not established from the catalog.
- **Rights** — [Portal reuse license summary](https://www.data.gov.ma/index.php/fr/node/14) describes an ODbL-adapted license with attribution and share-alike. Check the exact resource's license and full terms before reuse. Avoid unnecessary contact fields.
- **Limits and suitability** — Old and potentially incomplete, especially private schools. Use for historical cross-checking only. Request a current geocoded register from the ministry before treating it as a current layer.

### Casa Tramway / Busway and GTFS catalog — candidate only

- **Access** — [Operator information](https://www.casatramway.ma/propos/qui-sommes-nous), [Morocco GTFS catalog](https://sites.gtfs.zone/countries/ma/en/). The catalog lists a Casablanca tram/busway GTFS archive and a separate Alsa bus feed. It is a discovery index, not a license grant.
- **Coverage and format** — Casablanca services as described by the catalog. GTFS typically contains stops, routes, trips and service calendars in CSV files inside ZIP. The catalog listed tram/busway service through 27 December 2026 and the bus feed as expired when reviewed. These are catalog-reported dates, not independently validated feed contents.
- **Rights** — Feed-specific terms were not verified. Ask the publisher for a current feed and explicit reuse, redistribution and attribution terms. Do not apply the catalog's license to feed contents.
- **Limits and suitability** — No archive was downloaded. Verify validity dates, service exceptions, stop coordinates and operator authority before using. Prefer authorized current GTFS for service-aware analysis and use OSM as a separately labeled location source.

### Overture Places — optional independent comparison

- **Access** — [Places guide](https://docs.overturemaps.org/guides/places/), [schema](https://docs.overturemaps.org/schema/reference/places/place/), [access guide](https://docs.overturemaps.org/getting-data/), [licensing](https://docs.overturemaps.org/attribution/).
- **Coverage and format** — Global theme, published as GeoParquet in cloud storage. Point geometry, names, taxonomy, addresses, confidence, operating status and sources may be present. Monthly releases are documented. Casablanca coverage was not verified.
- **Rights** — Source-dependent CDLA Permissive 2.0, Apache 2.0 or other listed terms such as CC0. Preserve source notices, license copies and change notices where required. Check the release's source-level metadata and attribution page.
- **Limits and suitability** — Overture reports duplicates and incomplete properties. Confidence is not a measure of local coverage or proof a business is open. Use later for independent candidate review, subject to license review and deduplication. Combining with OSM may create an ODbL derivative database.

### OMPIC business register — restricted acquisition lead

- **Access** — [OMPIC legal and financial databases](https://www.ompic.ma/fr/Services/Bases-de-donnees-legales-et-financieres), [register services](https://www.ompic.ma/fr/services-rcc). OMPIC describes access through DirectInfo and information products for registered businesses.
- **Coverage and format** — Morocco's registered enterprises, with identification, activity and address information in described products. A bulk geocoded spatial format, coordinate availability and release date were not verified.
- **Rights** — Access can involve paid services. No open redistribution license was established. Request terms and permission for the intended use before obtaining or processing records.
- **Suitability** — Potential future business validation or commercial context. Registered addresses may differ from operating locations and do not establish employment or café footfall.

### Municipal and other official sources — acquisition leads

- **Access** — [Commune of Casablanca](https://casablanca.ma/), [Morocco Open Data portal](https://www.data.gov.ma/), [HCP regional office](https://www.hcp.ma/reg-casablanca/index.php). The municipal site returned a maintenance notice during review. No downloadable current official municipal boundary or commercial parcel layer was verified.
- **Coverage, format and rights** — Request current commune, arrondissement and prefecture polygons, source CRS, effective dates and identifiers from the relevant authority. Formats and licensing remain unconfirmed. Public map display alone does not grant reuse.
- **Suitability** — High priority for authoritative boundaries and official validation. The portal's general license is not evidence that every external municipal document is covered. Obtain written permission where terms are unclear.

## Evidence and gaps

The source pages above establish published descriptions and access routes. No local feature inventory, current café register, full transit feed, neighborhood demographic dataset, or official municipal polygon was verified. In particular, an OSM tag's existence in documentation does not establish its presence or completeness in Casablanca.
