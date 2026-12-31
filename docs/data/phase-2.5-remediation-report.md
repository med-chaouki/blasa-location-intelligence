# Phase 2.5 — Data pipeline safeguards and remediation report

## Summary

Phase 2.5 addresses specific audit findings without changing the frontend or connecting to Neon. Existing reviewed PBF, processed layers, review artifacts and historical reports were not regenerated. GIS writers now create timestamped run directories or report names by default and refuse to reuse existing paths. Boundary validation now checks geometry eligibility in the local GIS pipeline and in the reviewed SQL definition.

## Audit findings

| Finding                                | Phase 2.5 result                                    | Evidence / remaining limit                                                                                                                                                                                                                                                 |
| -------------------------------------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| H-03 — Processed output overwrite risk | **Resolved in GIS writer behavior**                 | Extraction, validation, boundary inspection, review and Phase 2.3 output use new run directories. Report writers use timestamped names or require explicit `--overwrite`. Existing artifacts were preserved.                                                               |
| H-05 — Database validation safety      | **Partially resolved**                              | A branch-specific, one-time validation plan and role strategy are documented. No connection or SQL was performed. Password rotation is still required; database validation remains open for Phase 2.6 approval.                                                            |
| M-01 — Boundary geometry validity      | **Implemented locally / static SQL change**         | GeoJSON inspection tests geometry type, emptiness, validity and coordinate ranges. Migration now constrains boundary candidates to valid, non-empty EPSG:4326 MultiPolygons and checks linked source geometry. CRS metadata cannot be proven from coordinate ranges alone. |
| M-02 — External boundary lineage       | **Documented; storage enforcement remains partial** | Required authority, identifier, dates, CRS, URL, terms, original checksum and processing-history fields are specified. The current three-table migration cannot independently compare an external file feature geometry with the registry geometry.                        |
| M-03 — Phase 2.3 path consistency      | **Resolved in new documentation**                   | Phase 2.5 refers to the actual consolidated `phase-2.3-boundary-validation.md`; historical Phase 2.3 material is preserved.                                                                                                                                                |
| M-04 — Phase 2.4 status consistency    | **Resolved by addendum**                            | `phase-2.4-validation-status-addendum.md` distinguishes branch creation from connection checks and migration execution. It makes no claim of successful migration. The earlier report remains unchanged.                                                                   |

The analytical methodology is documented for café, education, commercial and public transport proximity, edge handling, comparison consistency and uncertainty. No scoring, demographic indicator, pedestrian accessibility model or transit deduplication was implemented.

## Files changed or added

### GIS scripts and tests

- Added `scripts/gis/output_safety.py` for unique run directories, exclusive file creation and run metadata.
- Updated `extract_candidates.py`, `validate_layers.py`, `inspect_boundaries.py`, `review_quality.py` and `validate_boundaries_phase23.py` to write new versioned outputs and record provenance metadata.
- Updated `acquire_osm.py` so future newly acquired manifests include pipeline metadata; existing snapshot and manifest were left unchanged.
- Updated `write_quality_report.py` and `write_phase22_reports.py` to use timestamped outputs by default. Canonical report replacement requires explicit `--overwrite`.
- Added `scripts/gis/boundary_validation.py`, `test_boundary_validation.py` and `test_output_safety.py`.
- Updated the PostGIS migration’s boundary-candidate validity checks.

### Documentation

- `phase-2.5-output-safety.md`
- `phase-2.5-database-validation-plan.md`
- `phase-2.5-boundary-lineage-and-validation.md`
- `phase-2.5-analytical-methodology.md`
- `phase-2.4-validation-status-addendum.md`
- This report.

## Preserved files and scope

The original PBF, source manifest, Phase 2.1 processed layers, Phase 2.2 review artifacts, Phase 2.3 JSON and historical Phase 2.3/2.4.1 reports were not rewritten. No external dataset was downloaded. No environment file or credential was accessed or changed. No new dependency was added. No database connection, SQL execution, migration or ingestion occurred.

## Verification

- Python GIS test suite: **20 tests passed** using the repository Python environment.
- Tests cover synthetic extraction/review behavior, provisional boundary geometry eligibility, output directory uniqueness, no-overwrite behavior and explicit overwrite behavior. Temporary file assertions are mocked; no processed data or reviewed report was written by the tests.
- Existing Phase 2.3 tests read the preserved boundary artifacts and passed.
- No real extraction, QA report writer or migration was run. This avoids rewriting existing artifacts and is not evidence of PostgreSQL/PostGIS server-side parsing.
- The new migration SQL received static inspection only. Its execution is reserved for a separately approved isolated Phase 2.6 after owner credential rotation.
- Historical Phase 2.5 post-remediation migration SHA-256 (superseded): `340777238D6C331B732A0C1C0667623C30AD1AF710F6D564AE9087C98D746605`. This records the file version reviewed at that phase and is no longer the current migration checksum. Phase 2.6.2.1's lineage remediation superseded it; the current migration SHA-256 is `A6A112B6BE95F05A6D269037045BB1F2C9EE8CA54C3A76CEEBC6119FF555B02D`. Any future execution approval must independently verify the checksum of the exact migration file being approved.

## Remaining risks

1. The OSM commune remains provisional and the 384 km² municipal-plan discrepancy remains unresolved.
2. The database owner password must be rotated before any validation connection. Do not reuse the exposed credential.
3. The migration is non-idempotent and has not been parsed or executed by PostgreSQL/PostGIS. Role/grant behavior must be verified on the isolated branch.
4. GeoJSON coordinate-range checks cannot independently prove the source CRS. Only source metadata and verified transformations can establish CRS provenance.
5. External official geometry is not yet acquired; the current migration cannot enforce geometry equality to a feature inside an external source file.
6. Output run metadata marks the Git worktree dirty when GIS scripts differ from the recorded commit. That status means a commit hash alone is not a complete script snapshot.

## Final decision

**READY WITH CONDITIONS** for Phase 2.6 preparation only. Phase 2.6 must remain a separately approved, isolated validation task. It may begin only after credential rotation, trusted branch confirmation and migration checksum review. This report does not authorize or initiate Phase 2.6, production changes or OSM ingestion.

See the [Phase 2.5.1 independent verification addendum](phase-2.5.1-verification-addendum.md) for the follow-up path, provenance and real-filesystem test checks.
