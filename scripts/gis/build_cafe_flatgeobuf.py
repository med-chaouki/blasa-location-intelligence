"""Build a versioned, indexed EPSG:32629 café prototype artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pyogrio
import pyproj
import shapely
from pyproj import CRS, Transformer
from shapely import to_wkb, transform
from shapely.geometry import shape

from geojsonl_loader import load_geojsonl_layer

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = ROOT / "data/processed/casablanca-provisional/cafes.geojsonl"
DEFAULT_OUTPUT = ROOT / ".local-artifacts/phase-3.4.1/cafes-v6"
SOURCE_CRS = "EPSG:4326"
ANALYSIS_CRS = "EPSG:32629"
SCHEMA_VERSION = "1"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_artifact(input_path: Path, output_dir: Path) -> dict[str, Any]:
    input_path = input_path.resolve()
    output_dir = output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError("artifact output directory already exists")
    try:
        source_relative_path = input_path.relative_to(ROOT).as_posix()
    except ValueError:
        source_relative_path = "external-input/cafes.geojsonl"

    loaded = load_geojsonl_layer(input_path, "cafes")
    if loaded.status in {"missing_file", "unreadable_source", "available_empty", "available_no_usable_geometries"}:
        raise ValueError(f"café source has no usable geometry artifact: {loaded.status}")

    transformer = Transformer.from_crs(SOURCE_CRS, ANALYSIS_CRS, always_xy=True)
    geometries: list[bytes] = []
    osm_types: list[str] = []
    osm_ids: list[int] = []
    categories: list[str] = []
    source_properties: list[str] = []
    min_x = min_y = float("inf")
    max_x = max_y = float("-inf")
    for feature in loaded.features:
        properties = feature["properties"]
        raw_geometry = feature.get("geometry")
        if raw_geometry is None:
            continue
        try:
            geometry = shape(raw_geometry)
        except (TypeError, ValueError, KeyError):
            continue
        if (geometry.geom_type not in {"Point", "Polygon", "MultiPolygon"}
                or geometry.is_empty or not geometry.is_valid
                or geometry.bounds[0] < -180 or geometry.bounds[2] > 180
                or geometry.bounds[1] < -90 or geometry.bounds[3] > 90):
            continue
        metric_geometry = transform(geometry, transformer.transform, interleaved=False)
        bounds = metric_geometry.bounds
        min_x, min_y = min(min_x, bounds[0]), min(min_y, bounds[1])
        max_x, max_y = max(max_x, bounds[2]), max(max_y, bounds[3])
        geometries.append(to_wkb(metric_geometry, byte_order=1))
        osm_types.append(properties["osm_type"])
        osm_ids.append(properties["osm_id"])
        categories.append(str(properties.get("category") or "uncategorized"))
        source_properties.append(
            json.dumps(properties, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        )
    if len(geometries) != loaded.report["valid_geometry_count"]:
        raise ValueError("source geometry eligibility does not match the loader quality report")

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(tempfile.mkdtemp(prefix=f".{output_dir.name}.", dir=output_dir.parent))
    try:
        artifact_path = staging_dir / "cafes.fgb"
        pyogrio.raw.write(
            artifact_path,
            geometry=np.asarray(geometries, dtype=object),
            field_data=[
                np.asarray(osm_types, dtype=object),
                np.asarray(osm_ids, dtype=np.int64),
                np.asarray(categories, dtype=object),
                np.asarray(source_properties, dtype=object),
            ],
            fields=["osm_type", "osm_id", "category", "source_properties_json"],
            layer="cafes",
            driver="FlatGeobuf",
            geometry_type="Unknown",
            crs=CRS.from_epsg(32629).to_wkt(),
            layer_options={"SPATIAL_INDEX": "YES"},
        )
        check = pyogrio.read_info(artifact_path)
        if (check["features"] != len(geometries) or check["crs"] is None
                or CRS.from_user_input(check["crs"]) != CRS.from_epsg(32629)
                or check["geometry_type"] != "Unknown"):
            raise ValueError(
                "written FlatGeobuf failed count, geometry type, or CRS verification"
            )

        manifest = {
            "artifactSchemaVersion": SCHEMA_VERSION,
            "layer": "cafes",
            "source": {
                "name": loaded.report["source_name"],
                "license": "Open Database License 1.0 (ODbL)",
                "attribution": "© OpenStreetMap contributors; extract via Geofabrik; https://www.openstreetmap.org/copyright",
                "availabilityStatus": loaded.status,
                "relativePath": source_relative_path,
                "snapshotTimestampUtc": loaded.report["snapshot_timestamp_utc"],
                "sha256": loaded.report["file_sha256"],
                "featureCount": loaded.report["feature_count"],
                "validGeometryCount": loaded.report["valid_geometry_count"],
                "exclusionCounts": loaded.report["exclusion_counts"],
                "malformedRecordCount": loaded.report["malformed_record_count"],
                "sourceCrs": SOURCE_CRS,
            },
            "analysisCrs": ANALYSIS_CRS,
            "coverageNote": (
                "OSM café representations retained in BLASA's provisional Casablanca "
                "extraction; coverage and omissions are not established as exhaustive, "
                "and no official municipal boundary is asserted."
            ),
            "categories": sorted(set(categories)),
            "analysisBounds": [min_x, min_y, max_x, max_y],
            "transformation": "pyproj Transformer.from_crs(EPSG:4326, EPSG:32629, always_xy=True); Shapely transform",
            "geometryType": "mixed Point/Polygon; FlatGeobuf layer type Unknown",
            "spatialIndex": "FlatGeobuf packed Hilbert R-tree; bbox candidate selection only",
            "featureCount": check["features"],
            "toolchain": {
                "python": platform.python_version(),
                "shapely": shapely.__version__,
                "pyproj": pyproj.__version__,
                "pyogrio": pyogrio.__version__,
                "gdal": ".".join(str(part) for part in pyogrio.__gdal_version__),
            },
            "generator": {
                "relativePath": "scripts/gis/build_cafe_flatgeobuf.py",
                "sha256": sha256_file(Path(__file__)),
            },
            "artifact": {
                "file": "cafes.fgb",
                "sha256": sha256_file(artifact_path),
                "sizeBytes": artifact_path.stat().st_size,
            },
            "generatedAtUtc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        (staging_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        staging_dir.rename(output_dir)
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = build_artifact(args.input, args.output_dir)
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
