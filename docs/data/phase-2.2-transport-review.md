# Phase 2.2 transport duplicate review

## Reproducing the 838 flags

The transport layer has **1,994 rows**, including 1,904 nodes, 85 ways and 5 relations. Phase 2.1 marked **838 rows** `possible_duplicate=true`. Re-running the same predicate against the unchanged geometries found **436 candidate pairs** whose endpoints are exactly those same 838 objects. There are no flagged objects left without a pair and no pair endpoints lacking a flag.

The predicate is a review aid: normalized only by case folding and whitespace, equal non-empty names within 20 m, or different OSM primitive types within 5 m. It does not test route identity or prove duplicates. Pair endpoints participate in more than one pair, so 436 pairs are not 436 stations or independent groups.

| Pair category | Candidate pairs |
| --- | ---: |
| `public_transport=platform / public_transport=platform` | 344 |
| `public_transport=stop_position / public_transport=stop_position` | 83 |
| `public_transport=station / public_transport=stop_position` | 5 |
| `public_transport=station / public_transport=station` | 2 |
| `public_transport=stop_position / railway=station` | 2 |

There are 428 same-name pairs and 8 cross-primitive pairs. Platform/platform and stop-position/stop-position pairs dominate. Same names commonly identify different platforms, directions, services or neighboring stop positions. Retain those distinctions.

## Transport classes

| OSM tag selection | Rows | Typical interpretation |
| --- | ---: | --- |
| `public_transport=platform` | 1777 | A mapped boarding or alighting platform, which may be a distinct platform for each direction or mode. |
| `public_transport=stop_position` | 184 | A mapped stop position along a route, distinct from the passenger platform. |
| `public_transport=station` | 22 | A station or facility feature. A name match does not establish identical station limits. |
| `railway=station` | 1 | A station or facility feature. A name match does not establish identical station limits. |
| `highway=bus_stop` | 6 | A bus stop tag, often on a node. |
| `railway=tram_stop` | 1 | A rail stop or tram stop tagged by railway semantics. |
| `public_transport=stop_area` | 3 | An explicit grouping relation for stops and/or platforms. |

The snapshot has three `public_transport=stop_area` relations, IDs 20041310, 21917411 and 21917412. Two contain stop and platform members; one contains two stop members. Two additional platform relations, 20041306 and 20041307, are members of stop-area 20041310. Ten proximity candidate pairs share an explicit stop-area relation. That relation supplies useful grouping evidence, but it can group multiple platforms and stop positions belonging to one interchange. It is not an instruction to collapse them into one geometry or one service.

| Stop-area relation | Member roles |
| --- | --- |
| relation/20041310 | (empty) 2, platform 4, stop 4 |
| relation/21917411 | stop 5, (empty) 2, platform 4 |
| relation/21917412 | stop 2 |

The full relation member lists and the 436 pair records are in [transport-features.csv](../../data/processed/quality-review/transport-features.csv) and [transport-candidate-pairs.csv](../../data/processed/quality-review/transport-candidate-pairs.csv). Pairs include names, network, route reference, primitive types, tags, distance and shared stop-area evidence.

## Suggested grouping workflow

1. Preserve every source node, way and relation, keyed by primitive type and OSM ID.
2. Use explicit stop-area membership to assemble an interchange context while retaining each child platform and stop position.
3. Within each interchange, compare mode tags, operator, network and route references. Keep direction-specific platforms, services and station features separate.
4. Use name and distance as candidate-generation fields only. Review nonidentical tags and geometry before proposing any canonical place identifier.
5. Record reviewed decisions as reversible cross-references with source IDs and reviewer notes. Never rewrite or discard the OSM source primitives.

The current 838 flags need entity-level review before deduplicated stop counts or proximity metrics. They are suitable as an audit queue, not a collapsed transport dataset.
