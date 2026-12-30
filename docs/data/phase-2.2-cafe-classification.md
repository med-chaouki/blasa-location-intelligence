# Phase 2.2 café classification review

## What the counts mean

The **694** café layer rows are OSM objects selected by the exact tag `amenity=cafe`. All 694 are distinct OSM IDs: 675 nodes and 19 closed ways represented as polygons. “Definite” here means definite match to that OSM tag rule. It does not verify that the entity exists today, is a café under BLASA's business definition, is open, or is correctly tagged.

The **763** café-review rows are a separate review selection: restaurants, fast food, bars, pubs, bakeries, coffee retail and `cafe=yes` without `amenity=cafe`. They contain 762 distinct OSM objects because one object, node/9620605640, meets both `shop=bakery` and `cafe=yes` and is emitted once for each category. The count difference of 69 is therefore not an estimate of ambiguous cafés. The rows use different filters and can overlap.

One OSM object, node/4440218989, appears in both layers. It is named Paul and carries both `amenity=cafe` and `shop=bakery`. It remains a tagged café candidate plus a bakery review record. No row was removed or merged.

| Review category | Rows | Interpretation |
| --- | ---: | --- |
| `amenity=bar` | 47 |
| `amenity=restaurant` | 466 |
| `amenity=pub` | 3 |
| `shop=bakery` | 66 |
| `amenity=fast_food` | 172 |
| `shop=coffee` | 8 |
| `cafe=yes` | 1 |

Restaurants and fast-food venues may serve coffee, but the source tags alone do not make them cafés. Bakeries and `shop=coffee` remain separate retail classifications. The single `cafe=yes` record is Le Duc Casablanca, also tagged `shop=bakery`. All category rows and full tags are in [cafe-classification.csv](../../data/processed/quality-review/cafe-classification.csv).

## Names, hours and lifecycle

| Set | Rows | Named | Opening-hours tag present | Rows with lifecycle-related tags |
| --- | ---: | ---: | ---: | ---: |
| `amenity=cafe` | 694 | 553 | 38 | 0 |
| Review rows | 763 | 584 | 61 | 0 |

No café or review object carries a lifecycle tag recognized by the review. Missing lifecycle tags say nothing about whether a business is operating. Opening hours are sparse and do not establish current status.

## Node and polygon representations

The amenity=cafe layer has 675 point nodes and 19 polygons. The row review found one same-name node/way candidate pair for Cafe Samowa. Their projected geometry-to-geometry distance is about 10.9 m, while representative-point distance is about 24.3 m. The Phase 2.1 duplicate test used representative-point distance, so it correctly did not flag this pair at its 20 m threshold. A separate restaurant node/way pair has about 0.8 m geometry-to-geometry distance. Both pairs remain unmerged. These are candidates for manual inspection, not confirmed duplicate businesses.

## Review files and decision

- [cafe-classification.csv](../../data/processed/quality-review/cafe-classification.csv) lists every row with OSM ID, category, geometry type, selected tags, status fields and cross-primitive candidates.
- [review-summary.json](../../data/processed/quality-review/review-summary.json) records counts and snapshot fingerprints.

Keep `amenity=cafe` as its own provisional source class. Keep the review categories distinct, preserve all source IDs and tags, and route same-name node/way pairs and mixed-tag objects to human review. Do not infer closed status, remove a record, or consolidate the two OSM primitives from this audit alone.
