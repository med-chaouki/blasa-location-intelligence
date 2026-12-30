"""Check source member availability and write a versioned QA report."""

import argparse
import json
from collections import Counter
from pathlib import Path

import osmium
import shapely
from pyproj import Transformer
from shapely.geometry import shape

from extract_candidates import MANIFEST, OUTPUT, ROOT, file_hash
from boundary_validation import validate_boundary_geometry
from output_safety import (create_run_dir, input_file_records, run_metadata,
                           safe_write_text, write_run_manifest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(OUTPUT))
    parser.add_argument("--output-dir", help="New directory under data/processed.")
    args = parser.parse_args(argv)
    input_dir = Path(args.input_dir).resolve()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = ROOT / manifest["path"]
    if file_hash(raw) != manifest["sha256"]:
        raise SystemExit("Snapshot checksum does not match the manifest.")
    boundary_path = input_dir / "boundaries.geojsonl"
    input_files = input_file_records([boundary_path])
    relations, geometries, geometry_validation = {}, {}, {}
    for line in boundary_path.open(encoding="utf-8"):
        feature = json.loads(line)
        p = feature["properties"]
        identity_ok = (
            p.get("osm_type") in {"node", "way", "relation"}
            and isinstance(p.get("osm_id"), int)
            and p["osm_id"] > 0
        )
        provenance_ok = p.get("source_sha256") == manifest["sha256"]
        if not identity_ok:
            raise ValueError("Invalid OSM identity in boundaries layer")
        if not provenance_ok:
            raise ValueError("Boundary source checksum does not match the manifest")
        geometry = shape(feature["geometry"]) if feature.get("geometry") else None
        geometry_validation[f"{p.get('osm_type')}/{p.get('osm_id')}"] = {
            **validate_boundary_geometry(geometry),
            "source_identity_valid": identity_ok,
            "source_checksum_matches_manifest": provenance_ok,
        }
        if p["osm_type"] == "relation":
            relations[p["osm_id"]] = p
            if geometry is not None:
                geometries[p["osm_id"]] = geometry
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
    if (input_file_records([boundary_path]) != input_files
            or file_hash(raw) != manifest["sha256"]):
        raise SystemExit("Boundary layer or PBF input changed during inspection.")
    metadata = run_metadata(
        manifest["sha256"], Path(__file__).name,
        parameters={
            "input_dir": input_dir.relative_to(ROOT).as_posix(),
            "boundary_layer": boundary_path.relative_to(ROOT).as_posix(),
            "expected_crs": "EPSG:4326 GeoJSON interpretation",
            "metric_crs": "EPSG:32629",
            "registry_geometry_policy": "valid non-empty Polygon/MultiPolygon only",
        },
        input_files=input_files,
    )
    output_dir = create_run_dir(
        ROOT / "data/processed", "boundary-inspection", manifest["sha256"], args.output_dir
    )
    write_run_manifest(output_dir, metadata)
    safe_write_text(
        output_dir / "boundary-member-check.json",
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
    )
    safe_write_text(
        output_dir / "boundary-geometry-check.json",
        json.dumps({"relations": selected, "comparison": comparison,
                    "registry_geometry_validation": geometry_validation}, indent=2,
                   ensure_ascii=False) + "\n",
    )
    print("Boundary QA output directory:", output_dir.relative_to(ROOT))
    for ident in ("2523504", "4072985"):
        print(ident, json.dumps(report.get(ident), ensure_ascii=True))


if __name__ == "__main__":
    main()
