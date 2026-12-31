"""Build a versioned FlatGeobuf set for the five Phase 3 analysis layers."""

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
DATA_DIR = ROOT / "data/processed/casablanca-provisional"
LAYERS = {
    "cafes": "cafes.geojsonl",
    "education": "education.geojsonl",
    "offices-commercial": "offices-commercial.geojsonl",
    "transport": "transport.geojsonl",
    "roads": "roads.geojsonl",
}
SOURCE_CRS = "EPSG:4326"
ANALYSIS_CRS = "EPSG:32629"
SCHEMA_VERSION = "2"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_set(output_dir: Path, input_dir: Path = DATA_DIR) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    input_dir = input_dir.resolve()
    if output_dir.exists():
        raise FileExistsError("artifact output directory already exists")

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    transformer = Transformer.from_crs(SOURCE_CRS, ANALYSIS_CRS, always_xy=True)
    staging_dir = Path(tempfile.mkdtemp(prefix=f".{output_dir.name}.", dir=output_dir.parent))
    manifests: dict[str, Any] = {}
    try:
        for layer, filename in LAYERS.items():
            source_path = input_dir / filename
            loaded = load_geojsonl_layer(source_path, layer)
            if loaded.report["valid_geometry_count"] == 0:
                raise ValueError(f"{layer} has no usable geometries")
            try:
                source_relative_path = source_path.relative_to(ROOT).as_posix()
            except ValueError:
                source_relative_path = f"external-input/{filename}"

            geometries: list[bytes] = []
            osm_types: list[str] = []
            osm_ids: list[int] = []
            categories: list[str] = []
            category_json: list[str] = []
            source_properties: list[str] = []
            geometry_type_counts: dict[str, int] = {}
            bounds = [float("inf"), float("inf"), float("-inf"), float("-inf")]
            for feature in loaded.features:
                geometry_json = feature.get("geometry")
                if geometry_json is None:
                    continue
                try:
                    geometry = shape(geometry_json)
                except (TypeError, ValueError, KeyError):
                    continue
                if (geometry.is_empty or not geometry.is_valid or
                        geometry.bounds[0] < -180 or geometry.bounds[2] > 180 or
                        geometry.bounds[1] < -90 or geometry.bounds[3] > 90):
                    continue
                metric = transform(geometry, transformer.transform, interleaved=False)
                if metric.is_empty or not metric.is_valid:
                    raise ValueError(f"{layer} projection produced unusable geometry")
                for i, value in enumerate(metric.bounds):
                    bounds[i] = min(bounds[i], value) if i < 2 else max(bounds[i], value)
                geometry_type_counts[metric.geom_type] = geometry_type_counts.get(metric.geom_type, 0) + 1
                properties = feature["properties"]
                geometries.append(to_wkb(metric, byte_order=1))
                osm_types.append(properties["osm_type"])
                osm_ids.append(properties["osm_id"])
                category = str(properties.get("category") or "uncategorized")
                categories.append(category)
                category_json.append(json.dumps(category, ensure_ascii=True))
                source_properties.append(json.dumps(properties, ensure_ascii=True, sort_keys=True, separators=(",", ":")))

            if len(geometries) != loaded.report["valid_geometry_count"]:
                raise ValueError(f"{layer} eligible feature count disagrees with loader report")
            artifact_name = f"{layer}.fgb"
            artifact_path = staging_dir / artifact_name
            pyogrio.raw.write(
                artifact_path,
                geometry=np.asarray(geometries, dtype=object),
                field_data=[np.asarray(osm_types, dtype=object), np.asarray(osm_ids, dtype=np.int64),
                            np.asarray(category_json, dtype=object), np.asarray(source_properties, dtype=object)],
                fields=["osm_type", "osm_id", "category_json", "source_properties_json"],
                layer=layer, driver="FlatGeobuf", geometry_type="Unknown",
                crs=CRS.from_epsg(32629).to_wkt(), layer_options={"SPATIAL_INDEX": "YES"},
            )
            check = pyogrio.read_info(artifact_path)
            if check["features"] != len(geometries) or CRS.from_user_input(check["crs"]) != CRS.from_epsg(32629):
                raise ValueError(f"{layer} artifact failed count or CRS verification")

            manifests[layer] = {
                "file": artifact_name,
                "sha256": sha256_file(artifact_path),
                "sizeBytes": artifact_path.stat().st_size,
                "featureCount": len(geometries),
                "categories": sorted(set(categories)),
                "geometryTypeCounts": dict(sorted(geometry_type_counts.items())),
                "analysisBounds": bounds,
                "source": {
                    "name": loaded.report["source_name"],
                    "relativePath": source_relative_path,
                    "sha256": loaded.report["file_sha256"],
                    "snapshotTimestampUtc": loaded.report["snapshot_timestamp_utc"],
                    "featureCount": loaded.report["feature_count"],
                    "validGeometryCount": loaded.report["valid_geometry_count"],
                    "exclusionCounts": loaded.report["exclusion_counts"],
                    "malformedRecordCount": loaded.report["malformed_record_count"],
                    "availabilityStatus": loaded.status,
                    "sourceCrs": SOURCE_CRS,
                    "license": "Open Database License 1.0 (ODbL)",
                    "attribution": "© OpenStreetMap contributors; https://www.openstreetmap.org/copyright",
                },
            }

        manifest = {
            "artifactSchemaVersion": SCHEMA_VERSION,
            "datasetVersion": output_dir.name,
            "analysisCrs": ANALYSIS_CRS,
            "layers": manifests,
            "coverageNote": "Provisional OSM extraction only; mapped features and extents are not an exhaustive inventory or authoritative municipal coverage.",
            "transformation": "pyproj EPSG:4326 to EPSG:32629, always_xy=True; Shapely transform",
            "spatialIndex": "FlatGeobuf packed Hilbert R-tree; bounding boxes select candidates only",
            "toolchain": {"python": platform.python_version(), "shapely": shapely.__version__,
                          "pyproj": pyproj.__version__, "pyogrio": pyogrio.__version__,
                          "gdal": ".".join(str(part) for part in pyogrio.__gdal_version__)},
            "generator": {"relativePath": "scripts/gis/build_spatial_flatgeobuf.py", "sha256": sha256_file(Path(__file__))},
            "generatedAtUtc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        (staging_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        output_dir.parent.mkdir(parents=True, exist_ok=True)
        staging_dir.rename(output_dir)
        return manifest
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_set(args.output_dir, args.input_dir), ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
