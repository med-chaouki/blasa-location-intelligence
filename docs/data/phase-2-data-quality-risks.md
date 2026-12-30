# Phase 2 — Data quality risks

## Risk register

| Risk                        | Impact | Mitigation and evidence required                                                                                                                                                   |
| --------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Uncertain study boundary    | High   | Obtain official commune and prefecture geometries, dates and identifiers. Label provisional boundaries and report edge buffers.                                                    |
| Incomplete café mapping     | High   | Compare with an authorized independent sample and local observations. Stratify by area and measure omissions before interpreting counts. Do not infer zero from no mapped records. |
| Stale or closed businesses  | High   | Retain lifecycle tags and observation dates. Review uncertain records and publish freshness limitations. OSM edit time is not a business verification date.                        |
| Duplicate features          | High   | Match source IDs, names, geometry and category. Review nearby candidates manually. Avoid collapsing distinct branches or café-within-building records.                             |
| Inconsistent classification | High   | Define café inclusion rules and keep restaurants, bakeries and coffee retail separate. Record ambiguous cases and taxonomy version.                                                |
| Boundary mismatch           | High   | Compare code, level, date and geometry. A neighborhood label or geoBoundaries ADM2 does not establish a commune boundary.                                                          |
| Licensing uncertainty       | High   | Verify exact resource terms, attribution and share-alike before reuse. Hold unlicensed transit and municipal data until permission is established.                                 |
| Transit service changes     | High   | Check GTFS calendars, exceptions and publication dates. OSM stop positions alone cannot establish frequency. The cataloged tram/busway feed dates need renewal verification.       |
| Walking network gaps        | High   | Check disconnected components, crossings, access and grade separation. Validate sample routes. Report Euclidean distance when routing is unsupported.                              |
| Demographic scale mismatch  | High   | HCP aggregate data do not establish neighborhood or buffer populations. Display at published levels and avoid fabricated small-area estimates.                                     |
| Positional and CRS errors   | High   | Verify source CRS and coordinate order, inspect outliers, transform into EPSG:32629 for local metric analysis and compare control locations.                                       |
| Uneven source coverage      | Medium | Audit by area and class after acquisition. Distinguish unmapped, unknown and observed zero. Compare like-for-like snapshots.                                                       |
| Office proxy limitations    | Medium | Land use is not employment. Track office POIs, commercial land and buildings separately. Avoid unsupported worker counts.                                                          |
| Source dependence           | Medium | OSM-derived boundary and transport sources are not independent validation. Track provenance and shared lineage.                                                                    |
| Snapshot and edge effects   | Medium | Pin versions, buffer study boundaries and report truncation. Compare candidates using identical definitions and data dates.                                                        |

## Acceptance checks before analytical use

- Document geographic extent, source license, attribution, release and checksum for each layer.
- Validate geometry, CRS, coordinate ranges, duplicate IDs and null attributes. Review invalid geometry and outliers before repair.
- Assess coverage by study-area subdivision using a defensible reference sample. Set thresholds with the project owner before interpreting results.
- Check a sample of candidate locations and route connectivity against authorized observations. Record uncertainty and unresolved discrepancies.
- Verify temporal compatibility and service validity. Reject expired feeds for current service indicators.
- Document missingness and denominators. If evidence is insufficient, show unavailable indicators and retain metadata for review.

## Residual uncertainty

This review did not inspect feature-level records. Local completeness, positional accuracy, authoritative polygon availability and the current validity of individual businesses remain unknown. The [inventory](phase-2-data-source-inventory.md) records source-specific limitations and license status.
