"""Validate generated GeoJSONL and write a versioned validation report."""

import argparse
import json
from collections import Counter
from pathlib import Path

from shapely.geometry import shape

from extract_candidates import ENVELOPE, LAYERS, MANIFEST, OUTPUT, ROOT, file_hash, valid_range
from output_safety import (create_run_dir, input_file_records, run_metadata,
                           safe_write_text, write_run_manifest)

IMPORTANT = {
    "cafes": ("name", "opening_hours", "cuisine", "access"),
    "roads": ("name", "highway", "foot", "access", "surface", "sidewalk"),
    "transport": ("name", "ref", "network", "operator", "public_transport"),
    "education": ("name", "operator", "operator:type", "school"),
    "offices-commercial": ("name", "office", "shop", "landuse"),
    "cafe-review": ("name", "opening_hours", "cuisine"),
    "boundaries": ("name", "admin_level", "ref:MA:HCP", "boundary"),
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(OUTPUT))
    parser.add_argument("--output-dir", help="New directory under data/processed.")
    args = parser.parse_args(argv)
    input_dir = Path(args.input_dir).resolve()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if file_hash(ROOT / manifest["path"]) != manifest["sha256"]:
        raise SystemExit("Snapshot checksum mismatch.")
    input_paths = [input_dir / "quality-summary.json"] + [
        input_dir / f"{layer}.geojsonl" for layer in LAYERS
    ]
    input_files = input_file_records(input_paths)
    summary = json.loads(input_paths[0].read_text(encoding="utf-8"))
    report = {"sha256_verified": True, "layers": {}}
    for layer in LAYERS:
        counts = Counter({"features": 0, "invalid": 0, "empty_or_null": 0,
                          "out_of_range": 0, "possible_duplicate_flags": 0})
        geometry, categories = Counter(), Counter()
        missing = Counter()
        ids = set()
        for line in (input_dir / (layer + ".geojsonl")).open(encoding="utf-8"):
            feature = json.loads(line)
            p = feature["properties"]
            if p["source_sha256"] != manifest["sha256"]:
                raise ValueError(f"Provenance mismatch in {layer}")
            if p["osm_type"] not in {"node", "way", "relation"} or not isinstance(p["osm_id"], int):
                raise ValueError(f"Invalid OSM identity in {layer}")
            g = shape(feature["geometry"]) if feature["geometry"] else None
            if g is not None and not g.intersects(ENVELOPE):
                raise ValueError(f"Feature outside the provisional envelope in {layer}")
            counts["features"] += 1
            geometry[g.geom_type if g is not None else "null"] += 1
            categories[p["category"]] += 1
            ids.add((p["osm_type"], p["osm_id"]))
            counts["invalid"] += g is not None and not g.is_valid
            counts["empty_or_null"] += g is None or g.is_empty
            counts["out_of_range"] += g is not None and not valid_range(g)
            counts["possible_duplicate_flags"] += bool(p["possible_duplicate"])
            for key in IMPORTANT[layer]:
                missing[key] += not bool(p["tags"].get(key))
        expected = summary["layers"][layer]
        if (counts["features"] != expected["features"]
                or dict(geometry) != expected["geometry_types"]
                or dict(categories) != expected["categories"]
                or any(counts[k] != expected[k] for k in
                       ("invalid", "empty_or_null", "out_of_range", "possible_duplicate_flags"))):
            raise ValueError(f"Summary mismatch in {layer}")
        report["layers"][layer] = {
            **counts, "distinct_osm_objects": len(ids), "geometry_types": dict(geometry),
            "categories": dict(categories), "missing_attribute": dict(missing),
        }
    if input_file_records(input_paths) != input_files:
        raise SystemExit("An input file changed during validation.")
    output_dir = create_run_dir(
        ROOT / "data/processed", "gis-validation", manifest["sha256"], args.output_dir
    )
    metadata = run_metadata(
        manifest["sha256"], Path(__file__).name,
        parameters={
            "input_dir": input_dir.relative_to(ROOT).as_posix(),
            "layers": list(LAYERS),
            "envelope_wgs84": list(ENVELOPE.bounds),
            "validation": "row identity, source hash, feature/category/geometry counts, ranges",
        },
        input_files=input_files,
    )
    report["pipeline_metadata"] = metadata
    write_run_manifest(output_dir, metadata)
    safe_write_text(
        output_dir / "validation-summary.json",
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
    )
    print("Validation output directory:", output_dir.relative_to(ROOT))
    print(json.dumps({k: v["features"] for k, v in report["layers"].items()}, indent=2))
    print("Snapshot checksum, feature counts, categories and geometry types verified.")


if __name__ == "__main__":
    main()
