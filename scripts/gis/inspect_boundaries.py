"""Check source member availability for provisional administrative relations."""

import json
from collections import Counter

import osmium
import shapely
from pyproj import Transformer
from shapely.geometry import shape

from extract_candidates import MANIFEST, OUTPUT, ROOT


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    relations, geometries = {}, {}
    for line in (OUTPUT / "boundaries.geojsonl").open(encoding="utf-8"):
        feature = json.loads(line)
        p = feature["properties"]
        if p["osm_type"] == "relation":
            relations[p["osm_id"]] = p
            if feature["geometry"]:
                geometries[p["osm_id"]] = shape(feature["geometry"])
    wanted = {m["ref"] for p in relations.values() for m in p["members"]
              if m["type"] == "w" and m["role"] in {"", "outer", "inner"}}
    endpoints, way_nodes = {}, {}
    for way in osmium.FileProcessor(str(ROOT / manifest["path"]),
                                    entities=osmium.osm.osm_entity_bits.WAY).with_filter(
                                        osmium.filter.IdFilter(wanted)):
        if way.id in wanted:
            refs = [n.ref for n in way.nodes]
            if refs:
                endpoints[way.id] = (refs[0], refs[-1])
                way_nodes[way.id] = refs
    node_ids = {n for refs in way_nodes.values() for n in refs}
    present_nodes = set()
    for node in osmium.FileProcessor(str(ROOT / manifest["path"]),
                                     entities=osmium.osm.osm_entity_bits.NODE).with_filter(
                                         osmium.filter.IdFilter(node_ids)):
        if node.id in node_ids:
            present_nodes.add(node.id)
    report = {}
    for ident, p in relations.items():
        members = [m for m in p["members"] if m["type"] == "w"
                   and m["role"] in {"", "outer", "inner"}]
        missing = [m["ref"] for m in members if m["ref"] not in endpoints]
        degree = Counter()
        for m in members:
            if m["ref"] in endpoints:
                degree.update(endpoints[m["ref"]])
        report[str(ident)] = {
            "name": p["tags"].get("name:fr", p["tags"].get("name")),
            "admin_level": p["tags"].get("admin_level"),
            "hcp_reference": p["tags"].get("ref:MA:HCP"),
            "ring_way_members": len(members), "missing_way_members": len(missing),
            "odd_endpoint_count": sum(n % 2 for n in degree.values()),
            "missing_node_count": len({n for m in members for n in way_nodes.get(m["ref"], [])
                                       if n not in present_nodes}),
        }
    (OUTPUT / "boundary-member-check.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    projection = Transformer.from_crs(4326, 32629, always_xy=True).transform
    selected = {}
    for ident, p in relations.items():
        ref = p["tags"].get("ref:MA:HCP", "")
        if not ref.startswith("06.141"):
            continue
        g = geometries.get(ident)
        selected[str(ident)] = {
            "name": p["tags"].get("name:fr", p["tags"].get("name")),
            "hcp_reference": ref, "admin_level": p["tags"].get("admin_level"),
            "geometry_type": g.geom_type if g is not None else None,
            "valid": g.is_valid if g is not None else None,
            "bounds_wgs84": list(g.bounds) if g is not None else None,
        }
    comparison = {}
    city, prefecture = geometries.get(4072985), geometries.get(2523504)
    if city is not None and prefecture is not None and city.is_valid and prefecture.is_valid:
        city_m = shapely.transform(city, projection, interleaved=False)
        pref_m = shapely.transform(prefecture, projection, interleaved=False)
        comparison = {"city_relation": 4072985, "prefecture_relation": 2523504,
                      "city_area_km2": city_m.area / 1e6,
                      "prefecture_area_km2": pref_m.area / 1e6,
                      "symmetric_difference_km2": city_m.symmetric_difference(pref_m).area / 1e6}
    (OUTPUT / "boundary-geometry-check.json").write_text(
        json.dumps({"relations": selected, "comparison": comparison}, indent=2,
                   ensure_ascii=False) + "\n", encoding="utf-8")
    for ident in ("2523504", "4072985"):
        print(ident, json.dumps(report.get(ident), ensure_ascii=True))


if __name__ == "__main__":
    main()
