# Phase 2.6.2.1 — Boundary source lineage consistency

## Finding and resolution

The Phase 2.6.2 review found that a `boundary_candidate` linked to an OSM feature could carry a `source_feature_key` that did not identify the referenced primitive. The composite foreign key already enforced feature, snapshot, and layer consistency, but the key was not part of that relationship.

The migration now enforces the key in `blasa_gis.enforce_boundary_candidate_geometry()`, the existing `BEFORE INSERT OR UPDATE` validation trigger. For a linked row, the trigger looks up the referenced feature using its existing ID, snapshot, and layer conditions, then requires `source_feature_key` to equal `<osm_type>/<osm_id>` exactly. This is checked together with existing source geometry and topology rules. It does not rewrite a key. Unlinked external candidates keep source-native keys and continue to use the candidate geometry check.

A trigger is the smallest robust mechanism here: the OSM key is derived from two existing columns, while a foreign-key solution would require storing that derived key on `osm_feature` and adding a matching unique key. The existing trigger already reads the referenced row for geometry validation, so lineage validation adds no redundant stored value or index. The trigger follows the migration's existing invoker-security convention; it is not `SECURITY DEFINER`.

## Offline validation artifact

`db/validation/0001_boundary_lineage.sql` is a rollback-only server validation fixture. It checks acceptance of a matching linked key and unlinked external key, and rejection of mismatched linked keys on insert and update, a mismatched snapshot, and mismatched linked geometry. The fixture has **not** been executed. Its presence is not evidence of PostgreSQL/PostGIS runtime behavior.

## Migration checksum history

- Phase 2.5 remediation report checksum (superseded): `340777238D6C331B732A0C1C0667623C30AD1AF710F6D564AE9087C98D746605`.
- Current migration SHA-256 after this change: `A6A112B6BE95F05A6D269037045BB1F2C9EE8CA54C3A76CEEBC6119FF555B02D`.
- The earlier Phase 2.4.3 requested checksum `E96AC68A3365173D6672E0B067B0C1DDF47E9A4DF4960AC7D829F7238764CE72` also does not identify the current migration.

The Phase 2.5 remediation report remains a historical record of its own checksum. Any new execution approval must name and independently review the current checksum above.

## Remaining gates

No database connection, SQL execution, or migration occurred for this update. Server-side parsing and all fixture assertions remain unverified. The isolated validation branch must be re-confirmed before a separately approved execution. Migration-owner, runtime, and ingestion role separation remains a separate deployment prerequisite; this migration does not create roles or grants.
