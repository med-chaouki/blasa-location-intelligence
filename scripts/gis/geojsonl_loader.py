"""Read-only validation and provenance capture for extracted GeoJSONL layers."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pyproj import CRS
from shapely.geometry import shape

SUPPORTED_GEOMETRIES = {
    "cafes": {"Point", "Polygon", "MultiPolygon"},
    "cafe-review": {"Point", "Polygon", "MultiPolygon"},
    # The extraction intentionally includes mapped walking-related nodes and
    # areas alongside road lines; only lines feed the road-length indicator.
    "roads": {"Point", "LineString", "MultiLineString", "Polygon", "MultiPolygon"},
    "transport": {"Point", "LineString", "MultiLineString", "Polygon", "MultiPolygon"},
    "education": {"Point", "Polygon", "MultiPolygon"},
    "offices-commercial": {"Point", "Polygon", "MultiPolygon"},
    "boundaries": {"LineString", "Polygon", "MultiPolygon"},
}


@dataclass
class LayerLoadResult:
    layer: str
    path: str
    status: str
    features: list[dict[str, Any]]
    report: dict[str, Any]


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_geojsonl_layer(path: Path, layer: str, *, source_crs: str = "EPSG:4326") -> LayerLoadResult:
    """Load records while retaining parsed source objects and reporting exclusions."""
    if layer not in SUPPORTED_GEOMETRIES:
        raise ValueError(f"Unknown source layer: {layer}")
    if CRS.from_user_input(source_crs) != CRS.from_epsg(4326):
        raise ValueError("GeoJSONL source CRS must be EPSG:4326 for this workflow.")
    path = Path(path)
    base = {
        "layer": layer,
        "path": path.as_posix(),
        "source_name": "unavailable",
        "snapshot_timestamp_utc": "unavailable",
        "file_sha256": None,
        "source_crs": source_crs,
        "analysis_crs": "EPSG:32629",
        "feature_count": 0,
        "valid_geometry_count": 0,
        "exclusion_counts": {},
        "malformed_record_count": 0,
    }
    if not path.exists():
        return LayerLoadResult(layer, path.as_posix(), "missing_file", [], base)
    if not path.is_file():
        return LayerLoadResult(layer, path.as_posix(), "unreadable_source", [], base)
    try:
        file_hash = _file_sha256(path)
        parsed: list[dict[str, Any]] = []
        exclusions: Counter[str] = Counter()
        malformed = 0
        west, south, east, north = 180.0, 90.0, -180.0, -90.0
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                try:
                    feature = json.loads(line)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    malformed += 1
                    continue
                if (not isinstance(feature, dict) or feature.get("type") != "Feature"
                        or not isinstance(feature.get("properties"), dict)):
                    malformed += 1
                    continue
                props = feature["properties"]
                if not isinstance(props.get("osm_type"), str) or not isinstance(props.get("osm_id"), int):
                    malformed += 1
                    continue
                parsed.append(feature)
                geometry = feature.get("geometry")
                if geometry is None:
                    exclusions["null_geometry"] += 1
                    continue
                try:
                    geom = shape(geometry)
                except (TypeError, ValueError, KeyError):
                    exclusions["malformed_geometry"] += 1
                    continue
                if geom.is_empty:
                    exclusions["empty_geometry"] += 1
                elif geom.geom_type not in SUPPORTED_GEOMETRIES[layer]:
                    exclusions["unsupported_geometry_type"] += 1
                elif (geom.bounds and (geom.bounds[0] < -180 or geom.bounds[2] > 180
                                       or geom.bounds[1] < -90 or geom.bounds[3] > 90)):
                    exclusions["out_of_range_coordinates"] += 1
                elif not geom.is_valid:
                    exclusions["invalid_geometry"] += 1
                else:
                    exclusions["valid_geometry"] += 1
                    min_x, min_y, max_x, max_y = geom.bounds
                    west, south = min(west, min_x), min(south, min_y)
                    east, north = max(east, max_x), max(north, max_y)
        valid_count = exclusions.pop("valid_geometry", 0)
        sources = Counter(
            str(f["properties"].get("source")) for f in parsed if f["properties"].get("source")
        )
        timestamps = Counter(
            str(f["properties"].get("snapshot_timestamp_utc"))
            for f in parsed if f["properties"].get("snapshot_timestamp_utc")
        )
        base.update({
            "source_name": sources.most_common(1)[0][0] if len(sources) == 1 else "unavailable",
            "snapshot_timestamp_utc": timestamps.most_common(1)[0][0] if len(timestamps) == 1 else "unavailable",
            "file_sha256": file_hash,
            "feature_count": len(parsed) + malformed,
            "valid_geometry_count": valid_count,
            "geographic_bounds_epsg4326": (
                [west, south, east, north] if valid_count else None
            ),
            "exclusion_counts": dict(sorted(exclusions.items())),
            "malformed_record_count": malformed,
        })
        if malformed:
            status = "invalid_or_incomplete_source"
        elif not parsed:
            status = "available_empty"
        elif valid_count == 0:
            status = "available_no_usable_geometries"
        elif exclusions:
            status = "invalid_or_incomplete_source"
        else:
            status = "available"
        return LayerLoadResult(layer, path.as_posix(), status, parsed, base)
    except (OSError, UnicodeError):
        return LayerLoadResult(layer, path.as_posix(), "unreadable_source", [], base)
