# Phase 2.5 — Boundary lineage and geometry validation

## Authority is separate from geometry validity

Geometry checks answer whether a shape is structurally usable for a particular spatial operation. They do not establish the issuing authority, official administrative level, legal effective date, positional accuracy, reuse permission or correctness of an administrative claim. The Casablanca OSM boundary remains provisional. This document does not introduce or promote an official boundary.

## OSM boundary candidates

The current boundary source layer preserves OSM IDs, primitive types, tags, relation members and source checksum. It also contains lines and null relation geometries; those remain valid source observations but are not eligible for a polygon registry. Registry eligibility requires:

- non-null and non-empty geometry;
- Polygon or MultiPolygon type;
- valid polygon topology;
- coordinates interpreted as EPSG:4326 GeoJSON and within longitude/latitude ranges;
- a valid OSM primitive identity and source checksum matching the manifest;
- for a linked OSM candidate, exact source-snapshot and feature identity, `layer_name = 'boundaries'`, and registry geometry equal to `ST_Multi(osm_feature.geom)`.

For a linked OSM candidate, `source_feature_key` must also exactly equal the linked row's `<osm_type>/<osm_id>` key (for example, `relation/4072985`). The migration enforces this in the existing boundary validation trigger, alongside the source lookup and geometry checks. A composite foreign key would need a duplicated derived key and another unique key on `osm_feature`; reusing the existing trigger avoids that redundant stored value and index while checking lineage and geometry against the same referenced row. The check applies on insert and when the linked feature, snapshot, layer, key, or geometry changes. An unlinked external candidate keeps a source-native key and is not forced into the OSM key format.

The EPSG:4326 database typmod checks SRID and geometry type for stored geometries. Range checks on GeoJSON are a sanity check, not proof of the producer’s source CRS. A range-valid file can still have been mislabeled or transformed incorrectly. Preserve the original OSM geometry in `osm_feature`; normalize only the separate registry geometry. Do not repair invalid source geometry in place. Route it to review.

The GIS inspection now records per-feature geometry type, emptiness/validity, coordinate-range eligibility, OSM identity and source-checksum match. The Phase 2.3 area script now refuses a boundary geometry that fails registry eligibility. The migration checks non-empty, valid MultiPolygon geometry in EPSG:4326, linked source identity, linked source validity, and `ST_Equals`. These checks remain static/local until separately approved database validation.

## Future external official boundary registration

Do not import an external boundary until its source and reuse terms have been reviewed. For each original release, retain the file unchanged in a separately identified raw-source location and record:

| Provenance field           | Required record                                                                                                 |
| -------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Issuing authority          | Name of the organization responsible for the geometry; do not infer from a hosting site.                        |
| Official source identifier | Dataset/release identifier and administrative unit code, if the issuer provides one.                            |
| Source URL                 | Stable direct resource or catalog URL, plus resolved URL at retrieval.                                          |
| Retrieval timestamp        | UTC time the exact file was obtained.                                                                           |
| Effective/publication date | Record separately from retrieval time; mark unknown if the publisher does not provide one.                      |
| Original CRS               | CRS identifier and axis order from authoritative metadata. Do not infer solely from coordinate appearance.      |
| License/reuse terms        | Exact license or written permission, commercial use, attribution and redistribution/derivative conditions.      |
| Original checksum          | SHA-256 of the unmodified source file.                                                                          |
| Processing history         | Tool and version, script revision, source/target CRS, transformation, any normalization and validation results. |
| Feature identity           | Stable key inside the file; not a substitute for an official code.                                              |

Register the snapshot metadata first. Keep the unmodified source as an immutable reference. Store normalized geometry separately and record the deterministic transformation/normalization steps. For external sources, the current migration’s `boundary_candidate` can hold a snapshot ID and source feature key, but it cannot prove the registry geometry equals a feature in the external file because that file’s feature geometry is not stored in `osm_feature`. Until a separately reviewed loader or registry mechanism validates the linkage, record the source key, checksum and processing manifest and do not claim database-enforced source geometry equality for external candidates.

## Required validation before use

1. Confirm official authority, administrative level, unit identifier, effective date and reuse permission.
2. Confirm CRS from source metadata. Transform a copy to EPSG:4326 for storage; keep the original file unchanged and record the transformation.
3. Check geometry type, null/empty state, validity, coordinate ranges, duplicate keys and unexpected multipart structure.
4. Compare against trusted control data if available. Record area, symmetric difference and boundary distance only as comparisons, not authority proof.
5. Review topology among levels and neighboring units. Preserve gaps/overlaps as findings rather than silently snapping or dissolving.
6. Preserve the source snapshot checksum and processing manifest with every derived candidate.

Until this evidence exists, use the current OSM outlines only as named provisional candidates and keep the administrative boundary decision open.
