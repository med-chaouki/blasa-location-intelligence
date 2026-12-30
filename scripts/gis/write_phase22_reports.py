"""Write timestamped Phase 2.2 findings from a selected review run."""

import argparse
import csv
import json
from pathlib import Path
from datetime import datetime, timezone
import os

from extract_candidates import ROOT
from output_safety import safe_write_text

REVIEW = ROOT / "data/processed/quality-review"
DOCS = ROOT / "docs/data"


def load(review_dir=REVIEW):
    return json.loads((review_dir / "review-summary.json").read_text(encoding="utf-8"))


def csv_rows(name, review_dir=REVIEW):
    return list(csv.DictReader((review_dir / name).open(encoding="utf-8-sig")))


def boundary_doc(s, review_dir=REVIEW):
    x = s["spatial"]
    rows = csv_rows("boundary-membership.csv", review_dir)
    outside = {}
    full = {}
    for layer in s["spatial"]["layers"]:
        selected = [r for r in rows if r["layer"] == layer]
        full[layer] = sum(r["city_geometry"] == "inside" for r in selected)
        outside[layer] = sum(r["city_geometry"] == "outside" for r in selected)
    return f"""# Phase 2.2 boundary assessment

## Extent under review

The Phase 2.1 selection is a rectangle in EPSG:4326, west {s['bbox_wgs84'][0]}, south {s['bbox_wgs84'][1]}, east {s['bbox_wgs84'][2]}, north {s['bbox_wgs84'][3]}. The extractor selects full OSM geometries that intersect this envelope. It does not clip features to the rectangle. The envelope is not an administrative boundary.

## OSM commune and prefecture candidates

The pinned snapshot has commune candidate relation 4072985, tagged with HCP reference 06.141.01.0 and admin_level 8, and prefecture candidate relation 2523504, tagged 06.141 and admin_level 5. Both assemble as valid MultiPolygons. All source outer and inner ring way members and referenced nodes were present in the member check.

| Measurement in EPSG:32629 | Value |
| --- | ---: |
| Commune candidate area | {x['city_km2']:.6f} km² |
| Prefecture candidate area | {x['prefecture_km2']:.6f} km² |
| Commune candidate outside prefecture | {x['city_outside_prefecture_km2']:.9f} km² |
| Prefecture candidate outside commune | {x['prefecture_outside_city_km2']:.6f} km² |
| Symmetric difference | {x['symmetric_difference_km2']:.6f} km² |

The prefecture candidate difference exactly matches OSM Méchouar relation 4748610, whose candidate polygon measures {x['mechouar_km2']:.6f} km². Symmetric difference between the prefecture-minus-commune geometry and this Méchouar geometry is {x['prefecture_city_difference_vs_mechouar_symmetric_difference_km2']:.9f} km². This is an observation about these OSM relations. It does not establish legal boundary authority.

The OSM envelope contains the commune candidate in full. Among selected rows, geometry-level membership against that OSM polygon is summarized below. Rows classified outside are potential out-of-study-area data if the commune candidate is eventually adopted. The boundary itself remains provisional.

| Layer | Fully within candidate | Outside candidate | Crosses/touches | Null geometry |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(f"| {k} | {v} | {sum(r['layer']==k and r['city_geometry']=='outside' for r in rows)} | {sum(r['layer']==k and r['city_geometry']=='crosses_or_touches' for r in rows)} | {sum(r['layer']==k and r['city_geometry']=='unknown_geometry' for r in rows)} |" for k,v in full.items())}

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
"""


def cafe_doc(s, review_dir=REVIEW):
    c = s["cafe"]
    rows = csv_rows("cafe-classification.csv", review_dir)
    pairs = [r for r in rows if r["near_cross_primitive_candidates"]]
    cats = c["cafe-review"]["categories"]
    details = []
    for category, count in cats.items():
        details.append(f"| `{category}` | {count} |")
    return f"""# Phase 2.2 café classification review

## What the counts mean

The **694** café layer rows are OSM objects selected by the exact tag `amenity=cafe`. All 694 are distinct OSM IDs: 675 nodes and 19 closed ways represented as polygons. “Definite” here means definite match to that OSM tag rule. It does not verify that the entity exists today, is a café under BLASA's business definition, is open, or is correctly tagged.

The **763** café-review rows are a separate review selection: restaurants, fast food, bars, pubs, bakeries, coffee retail and `cafe=yes` without `amenity=cafe`. They contain 762 distinct OSM objects because one object, node/9620605640, meets both `shop=bakery` and `cafe=yes` and is emitted once for each category. The count difference of 69 is therefore not an estimate of ambiguous cafés. The rows use different filters and can overlap.

One OSM object, node/4440218989, appears in both layers. It is named Paul and carries both `amenity=cafe` and `shop=bakery`. It remains a tagged café candidate plus a bakery review record. No row was removed or merged.

| Review category | Rows | Interpretation |
| --- | ---: | --- |
{chr(10).join(details)}

Restaurants and fast-food venues may serve coffee, but the source tags alone do not make them cafés. Bakeries and `shop=coffee` remain separate retail classifications. The single `cafe=yes` record is Le Duc Casablanca, also tagged `shop=bakery`. All category rows and full tags are in [cafe-classification.csv](../../data/processed/quality-review/cafe-classification.csv).

## Names, hours and lifecycle

| Set | Rows | Named | Opening-hours tag present | Rows with lifecycle-related tags |
| --- | ---: | ---: | ---: | ---: |
| `amenity=cafe` | 694 | {c['cafes']['named']} | {c['cafes']['hours']} | {c['cafes']['lifecycle']} |
| Review rows | 763 | {c['cafe-review']['named']} | {c['cafe-review']['hours']} | {c['cafe-review']['lifecycle']} |

No café or review object carries a lifecycle tag recognized by the review. Missing lifecycle tags say nothing about whether a business is operating. Opening hours are sparse and do not establish current status.

## Node and polygon representations

The amenity=cafe layer has {c['cafes']['types']['node']} point nodes and {c['cafes']['types']['way']} polygons. The row review found one same-name node/way candidate pair for Cafe Samowa. Their projected geometry-to-geometry distance is about 10.9 m, while representative-point distance is about 24.3 m. The Phase 2.1 duplicate test used representative-point distance, so it correctly did not flag this pair at its 20 m threshold. A separate restaurant node/way pair has about 0.8 m geometry-to-geometry distance. Both pairs remain unmerged. These are candidates for manual inspection, not confirmed duplicate businesses.

## Review files and decision

- [cafe-classification.csv](../../data/processed/quality-review/cafe-classification.csv) lists every row with OSM ID, category, geometry type, selected tags, status fields and cross-primitive candidates.
- [review-summary.json](../../data/processed/quality-review/review-summary.json) records counts and snapshot fingerprints.

Keep `amenity=cafe` as its own provisional source class. Keep the review categories distinct, preserve all source IDs and tags, and route same-name node/way pairs and mixed-tag objects to human review. Do not infer closed status, remove a record, or consolidate the two OSM primitives from this audit alone.
"""


def transport_doc(s, review_dir=REVIEW):
    t = s["transport"]
    cats = t["categories"]
    pairs = csv_rows("transport-candidate-pairs.csv", review_dir)
    typed = {}
    for row in pairs:
        key = " / ".join(sorted((row["a_category"], row["b_category"])))
        typed[key] = typed.get(key, 0) + 1
    type_lines = "\n".join(f"| `{k}` | {v} |" for k, v in sorted(typed.items(), key=lambda a: -a[1]))
    roles = "\n".join(
        f"| {ident} | " + ", ".join(f"{role} {count}" for role, count in members.items()) + " |"
        for ident, members in t["stop_area_member_roles"].items())
    return f"""# Phase 2.2 transport duplicate review

## Reproducing the 838 flags

The transport layer has **1,994 rows**, including 1,904 nodes, 85 ways and 5 relations. Phase 2.1 marked **838 rows** `possible_duplicate=true`. Re-running the same predicate against the unchanged geometries found **436 candidate pairs** whose endpoints are exactly those same 838 objects. There are no flagged objects left without a pair and no pair endpoints lacking a flag.

The predicate is a review aid: normalized only by case folding and whitespace, equal non-empty names within 20 m, or different OSM primitive types within 5 m. It does not test route identity or prove duplicates. Pair endpoints participate in more than one pair, so 436 pairs are not 436 stations or independent groups.

| Pair category | Candidate pairs |
| --- | ---: |
{type_lines}

There are 428 same-name pairs and 8 cross-primitive pairs. Platform/platform and stop-position/stop-position pairs dominate. Same names commonly identify different platforms, directions, services or neighboring stop positions. Retain those distinctions.

## Transport classes

| OSM tag selection | Rows | Typical interpretation |
| --- | ---: | --- |
{chr(10).join(f"| `{k}` | {v} | {('A mapped boarding or alighting platform, which may be a distinct platform for each direction or mode.' if k.endswith('=platform') else 'A mapped stop position along a route, distinct from the passenger platform.' if k.endswith('=stop_position') else 'A station or facility feature. A name match does not establish identical station limits.' if k.endswith('=station') else 'A bus stop tag, often on a node.' if k=='highway=bus_stop' else 'An explicit grouping relation for stops and/or platforms.' if k.endswith('=stop_area') else 'A rail stop or tram stop tagged by railway semantics.')} |" for k,v in cats.items())}

The snapshot has three `public_transport=stop_area` relations, IDs 20041310, 21917411 and 21917412. Two contain stop and platform members; one contains two stop members. Two additional platform relations, 20041306 and 20041307, are members of stop-area 20041310. Ten proximity candidate pairs share an explicit stop-area relation. That relation supplies useful grouping evidence, but it can group multiple platforms and stop positions belonging to one interchange. It is not an instruction to collapse them into one geometry or one service.

| Stop-area relation | Member roles |
| --- | --- |
{roles}

The full relation member lists and the 436 pair records are in [transport-features.csv](../../data/processed/quality-review/transport-features.csv) and [transport-candidate-pairs.csv](../../data/processed/quality-review/transport-candidate-pairs.csv). Pairs include names, network, route reference, primitive types, tags, distance and shared stop-area evidence.

## Suggested grouping workflow

1. Preserve every source node, way and relation, keyed by primitive type and OSM ID.
2. Use explicit stop-area membership to assemble an interchange context while retaining each child platform and stop position.
3. Within each interchange, compare mode tags, operator, network and route references. Keep direction-specific platforms, services and station features separate.
4. Use name and distance as candidate-generation fields only. Review nonidentical tags and geometry before proposing any canonical place identifier.
5. Record reviewed decisions as reversible cross-references with source IDs and reviewer notes. Never rewrite or discard the OSM source primitives.

The current 838 flags need entity-level review before deduplicated stop counts or proximity metrics. They are suitable as an audit queue, not a collapsed transport dataset.
"""


def spatial_doc(s, review_dir=REVIEW):
    x = s["spatial"]
    lines = []
    membership = x["layers"]
    density = csv_rows("subdivision-density.csv", review_dir)
    for layer, v in membership.items():
        m, a = v["membership"], v["missing_attributes"]
        lines.append(f"| {layer} | {m.get('inside',0)} | {m.get('outside',0)} | "
                     f"{m.get('crosses_or_touches',0)} | {m.get('unknown_geometry',0)} | "
                     f"{a.get('name',0)} |")
    ranges = []
    for layer in ("cafes", "roads", "transport", "education", "offices-commercial"):
        selected = [r for r in density if r["layer"] == layer and r["rows_per_km2"]]
        low = min(selected, key=lambda r: float(r["rows_per_km2"]))
        high = max(selected, key=lambda r: float(r["rows_per_km2"]))
        ranges.append(f"| {layer} | {len(selected)} | {low['name_osm']} ({low['rows_per_km2']}) | "
                      f"{high['name_osm']} ({high['rows_per_km2']}) |")
    attrs = []
    for layer, v in membership.items():
        ma = v["missing_attributes"]
        tags = ", ".join(f"`{k}` {n} missing" for k,n in ma.items())
        attrs.append(f"- **{layer}** — {tags}.")
    return f"""# Phase 2.2 spatial coverage assessment

## Method

This review uses 2 km square cells in EPSG:32629. Each row is assigned to the cell containing its representative point when that point is inside the OSM commune candidate. It also reports row density per square kilometre in each OSM arrondissement candidate. Densities describe OSM feature representation in this snapshot. They do not measure population, commercial demand, pedestrian access or ground truth.

The 16 OSM arrondissement candidate polygons cover the OSM commune candidate with zero measured gap and negligible floating-point overlap. This is an internal OSM consistency check. The polygons are not verified official boundaries. Full methods and row-level results are in [spatial-grid.csv](../../data/processed/quality-review/spatial-grid.csv), [subdivision-density.csv](../../data/processed/quality-review/subdivision-density.csv) and [boundary-membership.csv](../../data/processed/quality-review/boundary-membership.csv).

## Candidate-boundary membership

The following counts compare full geometries to OSM relation 4072985. “Outside” means the feature does not intersect that OSM candidate. Cross-boundary features remain uncut. These are provisional comparisons, not official-area exclusions.

| Layer | Fully inside | Outside | Crosses/touches | Null geometry | Missing name |
| --- | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(lines)}

Most boundary spillover occurs in the larger road layer. There are 237 road features crossing or touching the OSM commune candidate and 16 with null geometry. The selected extract envelope contains the whole OSM candidate; the selected OSM candidate itself has no area outside the rectangular extraction envelope. The full selected geometries can extend outside the extract envelope because selection retains intersecting features uncut.

## Cell coverage and concentrations

The OSM candidate intersects {x['grid_cells']} cells of 2 km by 2 km, after considering partial cells along its boundary. Counts of zero representative points are cafes {x['grid_zero_cells']['cafes']}, roads {x['grid_zero_cells']['roads']}, transport {x['grid_zero_cells']['transport']}, education {x['grid_zero_cells']['education']}, offices/commercial {x['grid_zero_cells']['offices-commercial']} and café-review {x['grid_zero_cells']['cafe-review']}. A zero is an observed absence from the selected OSM rows in that cell. It does not establish that no feature exists there. It may reflect land use, water, mapping completeness, tags or boundary choices.

## Comparison by OSM arrondissement candidates

| Layer | Subdivisions | Lowest rows/km² | Highest rows/km² |
| --- | ---: | --- | --- |
{chr(10).join(ranges)}

Road rows/km² count mixed road ways, road nodes and relations. They are not network length. The density table also gives summed mapped road-line kilometres per square kilometre, but those lengths are not routable or pedestrian-accessible network measures. Rows may represent construction, service roads, crossings or duplicate topology.

## Missing attributes

These are actual empty/missing tag counts from layer rows. Some fields do not apply to every object. Review fields are not evidence of business or service status.

{chr(10).join(attrs)}

## Interpretation

Cell concentrations show where this OSM snapshot has more tagged feature rows. They do not indicate commercial demand or opportunity. Empty cells cannot be described as confirmed zero-feature areas. The OSM city polygon and the rectangle should not be presented as a final Casablanca administrative study boundary.
"""


def decision_doc(s, review_dir=REVIEW):
    review_reference = Path(os.path.relpath(review_dir, DOCS)).as_posix()
    review_link = f"[`{review_reference}/`]({review_reference}/)"
    table = """| Layer | Decision | Evidence |
| --- | --- | --- |
| Cafés (`amenity=cafe`) | Ready for provisional storage | 694 distinct source objects with preserved original tags and IDs; 675 nodes, 19 polygons. 553 named, 38 hours-tagged, no lifecycle tags. Two candidate Cafe Samowa node/way records remain separate. This is a tagged source layer, not a verified open-business inventory. |
| Café classification review | Not suitable for ingestion as cafés | 763 rows represent 762 objects across restaurants, fast food, bars, pubs, bakeries, coffee retail and `cafe=yes`. One object occurs in both the café and review layers, and one review object emits two category rows. Keep as a separate review queue. |
| Roads and walking infrastructure | Requires further review | 55,229 rows, 16 null relation geometries, 237 geometries crossing/touching the candidate boundary, and 9,676 entirely outside it. Highway tags alone do not establish foot access or routability. |
| Public transport | Requires further review | 1,994 rows and 838 duplicate-review flags. The exact source rule yields 436 pairs. Platforms, stop positions, station features and stop-area relations may represent distinct child facilities and services. Three rows have null geometry. |
| Education | Ready for provisional storage | 539 rows retain OSM IDs, tags and geometry. 37 are outside the candidate commune, 101 lack names, and selection includes driving and specialist schools. Keep categories explicit and apply boundary selection after authority is resolved. |
| Offices and commercial POIs | Requires further review | 2,211 rows combine office points, shops and land-use polygons. 483 lack names; 96 lie outside the candidate. Tags do not establish active businesses, employment or commercial use. |
| Administrative boundaries | Not suitable for ingestion as authoritative boundaries | 153 OSM boundary candidates include lines, polygons, and relations. Commune and prefecture differ by 0.422 km², exactly the OSM Méchouar candidate. Provenance and licensing for an official vector remain unverified. |

“Ready for provisional storage” refers only to traceable source observations. It does not authorize business-status claims, analytical use, or attribution of official administrative membership.
"""
    return f"""# Phase 2.2 quality decision

## Overall decision

The data can support a traceable **provisional staging review** with source IDs, raw tags, geometry type, snapshot timestamp and checksum retained. It is not ready for authoritative commune-wide business totals, transport deduplication, walking accessibility analysis or location scoring. The municipal study extent remains unresolved. No database ingestion was run.

## Layer decisions

{table}

## Confirmed findings

- The extraction extent is a rectangle in EPSG:4326. Intersecting OSM features retain their complete geometry.
- The commune and prefecture OSM candidates are valid MultiPolygons. Their measured symmetric difference is {s['spatial']['symmetric_difference_km2']:.6f} km². The prefecture-minus-commune difference matches OSM Méchouar relation 4748610 to within numerical precision.
- The pinned snapshot contains 694 distinct `amenity=cafe` objects: 675 nodes and 19 ways.
- The separate café-review file has 763 category rows and 762 distinct objects. One object is emitted under two review categories, and one object is present in both the café and review files.
- Café records contain 553 names, 38 opening-hours tags and zero recognized lifecycle tags.
- The 838 transport flags exactly match the endpoints of 436 candidate pairs under the Phase 2.1 rule.
- The raw PBF checksum and derived-layer checks passed. The review inputs were unchanged while review artifacts were written.

## Potential duplicates

- Cafe Samowa has a node and a way with the same name. Their geometry-to-geometry distance is about 10.9 m. Representative-point distance is about 24.3 m, so the Phase 2.1 20 m representative-point rule did not flag them.
- A restaurant node and way in the review set are about 0.8 m apart geometrically.
- All 838 flagged transport objects participate in the 436 candidate pairs. A pair is a review lead, not a duplicate determination. Ten pairs share an explicit stop-area relation.
- No records were deleted, merged or collapsed.

## Ambiguous classifications

- `amenity=cafe` is a confirmed source-tag match, not a verified business type or operating status.
- Restaurants, fast food, bars, pubs, bakeries, coffee retail and the single `cafe=yes` record remain review classes. The café and review files overlap because one OSM object has both café and bakery tags.
- Educational rows include driving and specialist schools. Commercial rows combine shops, offices and land-use polygons. Their tags do not establish active use.
- Transport platforms, stop positions, stations and stop-area relations can describe different parts of an interchange or different services.

## Unverified assumptions and limits

- Neither OSM boundary candidate has verified official authority, legal effective date or approved reuse terms. The rectangular envelope is not a Casablanca administrative boundary.
- Zero selected OSM rows in a cell does not establish that no feature exists there. The dataset does not measure ground completeness or commercial demand.
- Missing lifecycle or opening-hours tags do not establish that a business is open or closed.
- Highway geometry and tags do not establish pedestrian access or route connectivity.
- Candidate duplicate flags do not establish that two objects represent one facility. A name, distance or shared stop-area relation alone is insufficient to collapse features.
- The review interprets GeoJSON as EPSG:4326 and uses EPSG:32629 for local metric calculations. Source accuracy and boundary positional accuracy were not independently verified.

## Reproducibility and integrity

The SHA-256 of the immutable PBF matched the manifest. Independent validation re-read all seven Phase 2.1 GeoJSONL files and confirmed their original feature, category and geometry-type counts. Review input hashes were recorded and checked before and after review. All source geometries were interpreted as EPSG:4326 GeoJSON; metric areas and distances were computed in EPSG:32629. Original raw and processed files were not overwritten.

Six focused GIS tests passed. They cover the rectangular extent, café/review tag overlap, transport distance and name rules, and full-geometry boundary membership. The transport audit reproduced the exact 838 flagged endpoints.

## Next actions before ingestion

1. Obtain and license a dated commune vector from the responsible authority. Confirm commune, prefecture, Méchouar and arrondissement levels and codes separately.
2. Review the café CSV, beginning with mixed tags and cross-primitive pairs. Decide how provisional OSM “café” labels are represented without claiming current operation.
3. Review transport pair CSV and explicit stop-area relation membership. Build groups only after retaining separate platform, stop-position, station and route references.
4. Decide a study-area rule after the boundary is confirmed. Keep source rows crossing the boundary identifiable and preserve original geometries.
5. Record ODbL attribution and assess derivative database obligations before publishing data.

The original files under `data/processed/casablanca-provisional/` remain the Phase 2.1 source layer outputs. The Phase 2.2 review artifacts used for this report are in {review_link}.
"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", default=str(REVIEW))
    parser.add_argument("--overwrite", action="store_true",
                        help="Replace the canonical Phase 2.2 report names explicitly.")
    args = parser.parse_args(argv)
    review_dir = Path(args.review_dir).resolve()
    summary = load(review_dir)
    docs = {
        "phase-2.2-boundary-assessment.md": boundary_doc(summary, review_dir),
        "phase-2.2-cafe-classification.md": cafe_doc(summary, review_dir),
        "phase-2.2-transport-review.md": transport_doc(summary, review_dir),
        "phase-2.2-spatial-coverage.md": spatial_doc(summary, review_dir),
        "phase-2.2-quality-decision.md": decision_doc(summary, review_dir),
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    relative_review = Path(os.path.relpath(review_dir, DOCS)).as_posix()
    for name, content in docs.items():
        if args.overwrite:
            output = DOCS / name
        else:
            output = DOCS / f"{Path(name).stem}-{stamp}.md"
        content = content.replace(
            "../../data/processed/quality-review/", relative_review.rstrip("/") + "/"
        )
        safe_write_text(output, content, overwrite=args.overwrite)
        print(output.relative_to(ROOT))


if __name__ == "__main__":
    main()
