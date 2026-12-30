"""Review pinned Phase 2.1 outputs into a new versioned QA directory."""

import argparse
import csv
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import shapely
from pyproj import Transformer
from shapely.geometry import shape, box, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

from extract_candidates import (BBOX, ENVELOPE, LAYERS, MANIFEST, OUTPUT, ROOT,
                                file_hash, has_lifecycle, valid_range)
from validate_layers import IMPORTANT
from output_safety import create_run_dir, run_metadata, safe_write_text, write_run_manifest

REVIEW = ROOT / "data/processed/quality-review"
PROJECT = Transformer.from_crs(4326, 32629, always_xy=True).transform
LIFE = {"disused", "abandoned", "construction", "proposed", "demolished",
        "was", "opening_date", "end_date", "operational_status", "closed"}


def project(g):
    return shapely.transform(g, PROJECT, interleaved=False)


def norm(value):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                            if not unicodedata.combining(c)).split())


def life_tags(tags):
    return {k: v for k, v in tags.items() if k.split(":")[0] in LIFE}


def key(p):
    return (p["osm_type"], p["osm_id"])


def ref(p):
    return f"{p['osm_type']}/{p['osm_id']}"


def classification(layer, tags):
    if tags.get("amenity") == "cafe":
        return "tagged_cafe" if layer == "cafes" else "tagged_cafe_also_review"
    return "review_only"


def geometry_membership(city, g):
    if g is None:
        return "unknown_geometry"
    if city.covers(g):
        return "inside"
    return "crosses_or_touches" if city.intersects(g) else "outside"


def phase21_point(row):
    return Point(*PROJECT(*row["g"].representative_point().coords[0]))


def transport_pair_reason(a, b, distance):
    ta, tb = a["tags"], b["tags"]
    na = " ".join(ta.get("name", "").casefold().split())
    nb = " ".join(tb.get("name", "").casefold().split())
    if na and na == nb and distance <= 20:
        return "same_name_20m"
    if distance <= 5 and a["type"] != b["type"]:
        return "cross_primitive_5m"
    return ""


def write_csv(review_dir, name, fields, rows):
    with (review_dir / name).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load(input_dir=OUTPUT):
    result = {}
    for layer in LAYERS:
        rows = []
        for line in (input_dir / f"{layer}.geojsonl").open(encoding="utf-8"):
            f = json.loads(line)
            g = shape(f["geometry"]) if f["geometry"] else None
            if g is not None and (not valid_range(g) or not g.is_valid):
                raise ValueError(f"Invalid geometry in {layer}")
            rows.append({"p": f["properties"], "g": g,
                         "m": project(g) if g is not None else None})
        result[layer] = rows
    return result


def boundary_candidates(data):
    by_id = {r["p"]["osm_id"]: r for r in data["boundaries"]
             if r["p"]["osm_type"] == "relation"}
    city, pref = by_id[4072985]["m"], by_id[2523504]["m"]
    subs = []
    for r in by_id.values():
        p = r["p"]
        code = p["tags"].get("ref:MA:HCP", "")
        if (p["tags"].get("admin_level") == "10" and
                re.fullmatch(r"06\.141\.01\.\d{2}\.?", code) and r["m"] is not None):
            subs.append((code.rstrip("."), p["tags"].get("name:fr", p["tags"].get("name", "")),
                         p["osm_id"], r["m"].intersection(city)))
    subs.sort(key=lambda s: s[0])
    mechouar = by_id[4748610]["m"]
    return city, pref, mechouar, subs


def spatial(data, city, pref, mechouar, subs, review_dir):
    summary, membership, density = {}, [], Counter()
    grid = defaultdict(Counter)
    size = 2000
    minx, miny, maxx, maxy = city.bounds
    cells = {}
    for x in range(math.floor(minx / size), math.floor(maxx / size) + 1):
        for y in range(math.floor(miny / size), math.floor(maxy / size) + 1):
            clipped = city.intersection(box(x * size, y * size, (x+1)*size, (y+1)*size))
            if clipped.area > 0:
                cells[(x, y)] = clipped.area / 1e6
    subgeoms = [s[3] for s in subs]
    road_lengths = Counter()
    tree = STRtree(subgeoms)
    for layer, rows in data.items():
        stats = Counter()
        missing = Counter()
        for r in rows:
            p, g = r["p"], r["m"]
            t = p["tags"]
            for field in IMPORTANT[layer]:
                missing[field] += not bool(t.get(field))
            if g is None:
                state, point_inside, code = "unknown_geometry", None, ""
            else:
                point = g.representative_point()
                point_inside = city.covers(point)
                state = geometry_membership(city, g)
                if layer == "roads" and g.geom_type in {"LineString", "MultiLineString"}:
                    for i in tree.query(g, predicate="intersects"):
                        road_lengths[subs[int(i)][0]] += g.intersection(subgeoms[int(i)]).length / 1000
                matches = [int(i) for i in tree.query(point, predicate="intersects")] if point_inside else []
                code = subs[matches[0]][0] if len(matches) == 1 else ""
                if point_inside and not code:
                    stats["unassigned_or_multiple_subdivision"] += 1
                if code:
                    density[(layer, code)] += 1
                if point_inside:
                    cell = (math.floor(point.x / size), math.floor(point.y / size))
                    grid[cell][layer] += 1
                if point_inside is False:
                    stats["representative_outside"] += 1
                if pref.covers(g):
                    stats["prefecture_inside"] += 1
                elif pref.intersects(g):
                    stats["prefecture_crosses_or_touches"] += 1
                else:
                    stats["prefecture_outside"] += 1
            stats[state] += 1
            membership.append({"layer": layer, "osm_ref": ref(p), "city_geometry": state,
                               "representative_in_city": point_inside, "subdivision_code": code})
        summary[layer] = {"membership": dict(stats), "missing_attributes": dict(missing)}
    gridrows = []
    for (x, y), area in sorted(cells.items()):
        for layer in data:
            gridrows.append({"utm29_easting_min": x*size, "utm29_northing_min": y*size,
                             "city_area_km2": round(area, 6), "layer": layer,
                             "representative_rows": grid[(x, y)][layer]})
    subrows = []
    for code, name, ident, geom in subs:
        for layer in data:
            count = density[(layer, code)]
            subrows.append({"hcp_code_osm": code, "name_osm": name, "osm_relation": ident,
                            "city_intersection_km2": round(geom.area / 1e6, 6), "layer": layer,
                            "representative_rows": count,
                            "rows_per_km2": round(count / (geom.area / 1e6), 4) if geom.area else "",
                            "road_line_km": round(road_lengths[code], 4) if layer == "roads" else "",
                            "road_line_km_per_km2": round(road_lengths[code] / (geom.area / 1e6), 4)
                            if layer == "roads" and geom.area else ""})
    write_csv(review_dir, "boundary-membership.csv", ["layer", "osm_ref", "city_geometry",
              "representative_in_city", "subdivision_code"], membership)
    write_csv(review_dir, "spatial-grid.csv", list(gridrows[0]), gridrows)
    write_csv(review_dir, "subdivision-density.csv", list(subrows[0]), subrows)
    union = unary_union(subgeoms)
    return {"layers": summary, "grid_cells": len(cells),
            "grid_zero_cells": {layer: sum(grid[c][layer] == 0 for c in cells) for layer in data},
            "subdivisions": len(subs), "subdivision_union_gap_km2": city.difference(union).area / 1e6,
            "subdivision_overlap_km2": (sum(g.area for g in subgeoms) - union.area) / 1e6,
            "city_km2": city.area / 1e6, "prefecture_km2": pref.area / 1e6,
            "symmetric_difference_km2": city.symmetric_difference(pref).area / 1e6,
            "city_outside_prefecture_km2": city.difference(pref).area / 1e6,
            "prefecture_outside_city_km2": pref.difference(city).area / 1e6,
            "mechouar_km2": mechouar.area / 1e6,
            "prefecture_city_difference_vs_mechouar_symmetric_difference_km2":
                pref.difference(city).symmetric_difference(mechouar).area / 1e6,
            "city_outside_envelope_km2": city.difference(project(ENVELOPE)).area / 1e6}


def cafe_review(data, review_dir):
    cafes, review = data["cafes"], data["cafe-review"]
    grouped = defaultdict(list)
    for layer, rows in (("cafes", cafes), ("cafe-review", review)):
        for r in rows:
            grouped[key(r["p"])].append((layer, r))
    items = [v[0][1] for v in grouped.values() if v[0][1]["m"] is not None]
    geometries = [r["m"] for r in items]
    tree = STRtree(geometries)
    pairs = defaultdict(list)
    pair_count = 0
    for i, r in enumerate(items):
        for j in tree.query(geometries[i], predicate="dwithin", distance=30):
            j = int(j)
            if j <= i:
                continue
            s = items[j]
            a, b = r["p"], s["p"]
            if a["osm_type"] == b["osm_type"]:
                continue
            distance = geometries[i].distance(geometries[j])
            same_name = bool(norm(a["tags"].get("name", "")) and
                             norm(a["tags"].get("name", "")) == norm(b["tags"].get("name", "")))
            if distance <= 5 or same_name:
                pairs[key(a)].append(f"{ref(b)} ({distance:.1f}m)")
                pairs[key(b)].append(f"{ref(a)} ({distance:.1f}m)")
                pair_count += 1
    rows, stats = [], {}
    for layer in ("cafes", "cafe-review"):
        records = data[layer]
        stats[layer] = {
            "rows": len(records), "objects": len({key(r["p"]) for r in records}),
            "types": dict(Counter(r["p"]["osm_type"] for r in records)),
            "categories": dict(Counter(r["p"]["category"] for r in records)),
            "named": sum(bool(r["p"]["tags"].get("name")) for r in records),
            "hours": sum(bool(r["p"]["tags"].get("opening_hours")) for r in records),
            "lifecycle": sum(bool(life_tags(r["p"]["tags"])) for r in records),
            "with_cross_primitive_candidates": sum(bool(pairs[key(r["p"])]) for r in records),
        }
        for r in records:
            p, t = r["p"], r["p"]["tags"]
            rows.append({"layer": layer, "osm_ref": ref(p), "category": p["category"],
                         "classification": classification(layer, t),
                         "name": t.get("name", ""), "opening_hours": t.get("opening_hours", ""),
                         "lifecycle_tags": json.dumps(life_tags(t), ensure_ascii=False),
                         "geometry_type": r["g"].geom_type if r["g"] is not None else "null",
                         "near_cross_primitive_candidates": " | ".join(pairs[key(p)]),
                         "tags": json.dumps(t, ensure_ascii=False, sort_keys=True)})
    stats["overlap_objects"] = len({key(r["p"]) for r in cafes} & {key(r["p"]) for r in review})
    stats["cross_primitive_candidate_pairs"] = pair_count
    write_csv(review_dir, "cafe-classification.csv", list(rows[0]), rows)
    return stats


def transport_review(data, review_dir):
    rows = data["transport"]
    valid = [r for r in rows if r["m"] is not None]
    # Match Phase 2.1 exactly by projecting the WGS 84 representative point.
    points = [phase21_point(r) for r in valid]
    tree = STRtree(points)
    flagged = {key(r["p"]) for r in rows if r["p"]["possible_duplicate"]}
    seen, pairs = set(), []
    stop_areas = defaultdict(set)
    relation_evidence = {}
    for r in rows:
        p = r["p"]
        if p["category"] != "public_transport=stop_area" or p["osm_type"] != "relation":
            continue
        members = p["members"] or []
        relation_evidence[ref(p)] = dict(Counter(m["role"] or "(empty)" for m in members))
        for m in members:
            typ = {"n": "node", "w": "way", "r": "relation"}.get(m["type"])
            stop_areas[(typ, m["ref"])].add(ref(p))
    for i, r in enumerate(valid):
        a = r["p"]
        for j in tree.query(points[i], predicate="dwithin", distance=20):
            j = int(j)
            if j <= i:
                continue
            b = valid[j]["p"]
            d = points[i].distance(points[j])
            reason = transport_pair_reason(
                {"tags": a["tags"], "type": a["osm_type"]},
                {"tags": b["tags"], "type": b["osm_type"]}, d)
            if not reason:
                continue
            seen.update((key(a), key(b)))
            ta, tb = a["tags"], b["tags"]
            pairs.append({"a": ref(a), "b": ref(b), "a_category": a["category"],
                          "b_category": b["category"], "distance_m": round(d, 2),
                          "reason": reason, "a_name": ta.get("name", ""), "b_name": tb.get("name", ""),
                          "a_network": ta.get("network", ""), "b_network": tb.get("network", ""),
                          "a_ref": ta.get("ref", ""), "b_ref": tb.get("ref", ""),
                          "shared_stop_area": " | ".join(sorted(stop_areas[key(a)] & stop_areas[key(b)])),
                          "a_modes": " | ".join(k for k in ("bus", "tram", "train", "subway", "light_rail") if ta.get(k) == "yes"),
                          "b_modes": " | ".join(k for k in ("bus", "tram", "train", "subway", "light_rail") if tb.get(k) == "yes")})
    details = []
    for r in rows:
        p, t = r["p"], r["p"]["tags"]
        details.append({"osm_ref": ref(p), "category": p["category"], "primitive": p["osm_type"],
                        "geometry_type": r["g"].geom_type if r["g"] is not None else "null",
                        "name": t.get("name", ""), "network": t.get("network", ""),
                        "operator": t.get("operator", ""), "ref": t.get("ref", ""),
                        "original_flag": p["possible_duplicate"],
                        "members": json.dumps(p["members"], ensure_ascii=False),
                        "tags": json.dumps(t, ensure_ascii=False, sort_keys=True)})
    write_csv(review_dir, "transport-features.csv", list(details[0]), details)
    write_csv(review_dir, "transport-candidate-pairs.csv", list(pairs[0]) if pairs else ["a", "b"], pairs)
    return {"rows": len(rows), "flagged": len(flagged), "recreated_pair_endpoints": len(seen),
            "flagged_without_pair": len(flagged - seen), "pair_endpoints_unflagged": len(seen - flagged),
            "pairs": len(pairs), "pair_reasons": dict(Counter(p["reason"] for p in pairs)),
            "pair_categories": dict(Counter(" / ".join(sorted((p["a_category"], p["b_category"])))
                                            for p in pairs)),
            "categories": dict(Counter(r["p"]["category"] for r in rows)),
            "stop_area_member_roles": relation_evidence,
            "pairs_with_shared_stop_area": sum(bool(p["shared_stop_area"]) for p in pairs),
            "relation_ids": [r["p"]["osm_id"] for r in rows if r["p"]["osm_type"] == "relation"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(OUTPUT))
    parser.add_argument("--output-dir", help="New directory under data/processed.")
    args = parser.parse_args(argv)
    input_dir = Path(args.input_dir).resolve()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = ROOT / manifest["path"]
    if file_hash(raw) != manifest["sha256"]:
        raise SystemExit("Raw checksum mismatch.")
    fingerprints = {layer: file_hash(input_dir / f"{layer}.geojsonl") for layer in LAYERS}
    review_dir = create_run_dir(
        ROOT / "data/processed", "gis-review", manifest["sha256"], args.output_dir
    )
    metadata = run_metadata(manifest["sha256"], Path(__file__).name)
    write_run_manifest(review_dir, metadata)
    data = load(input_dir)
    city, pref, mechouar, subs = boundary_candidates(data)
    result = {"raw_sha256": manifest["sha256"], "input_sha256": fingerprints,
              "pipeline_metadata": metadata,
              "crs": "EPSG:32629 metric; EPSG:4326 source", "bbox_wgs84": BBOX,
              "spatial": spatial(data, city, pref, mechouar, subs, review_dir),
              "cafe": cafe_review(data, review_dir),
              "transport": transport_review(data, review_dir)}
    if file_hash(raw) != manifest["sha256"] or any(
            file_hash(input_dir / f"{layer}.geojsonl") != digest
            for layer, digest in fingerprints.items()):
        raise SystemExit("An input changed during review.")
    safe_write_text(
        review_dir / "review-summary.json",
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
    )
    print("Review output directory:", review_dir.relative_to(ROOT))
    print("Review complete. Inputs unchanged.")
    print(json.dumps({"cafe": result["cafe"], "transport": {
        k: v for k, v in result["transport"].items() if k != "pair_categories"},
        "spatial": {k: v for k, v in result["spatial"].items() if k != "layers"}},
        indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
