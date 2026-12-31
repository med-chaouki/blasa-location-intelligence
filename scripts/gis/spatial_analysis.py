"""Deterministic, explainable local café-context analysis from GeoJSON features.

Source geometries are treated as read-only EPSG:4326 values. Projected copies
are used for metric calculations; this module does not create a suitability score.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable

from pyproj import Transformer
from shapely import transform
from shapely.geometry import Point, shape

SOURCE_CRS = "EPSG:4326"
ANALYSIS_CRS = "EPSG:32629"
LAYER_NAMES = ("cafes", "education", "offices-commercial", "transport", "roads")


@dataclass(frozen=True)
class AnalysisInput:
    layer: str
    features: Iterable[dict[str, Any]]
    source_sha256: str | None = None
    source_snapshot_timestamp_utc: str | None = None
    coverage_note: str = "OSM mapped-feature coverage is incomplete and is not a census."


def _transformer() -> Transformer:
    return Transformer.from_crs(SOURCE_CRS, ANALYSIS_CRS, always_xy=True)


def _valid_geometry(feature: dict[str, Any]):
    geometry = feature.get("geometry")
    if geometry is None:
        return None, "null_geometry"
    try:
        geom = shape(geometry)
    except (TypeError, ValueError):
        return None, "unsupported_or_malformed_geometry"
    if geom.is_empty:
        return None, "empty_geometry"
    if not geom.is_valid:
        return None, "invalid_geometry"
    return geom, None


def analyze_candidate(
    longitude: float,
    latitude: float,
    radius_m: float,
    layers: Iterable[AnalysisInput],
) -> dict[str, Any]:
    """Summarize mapped context in a metric radius; never emits an opaque score."""
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise ValueError("Candidate longitude/latitude is outside EPSG:4326 ranges.")
    if not (radius_m > 0):
        raise ValueError("radius_m must be positive.")

    project = _transformer().transform
    candidate = transform(Point(longitude, latitude), project, interleaved=False)
    search_area = candidate.buffer(radius_m)
    layer_results: dict[str, Any] = {}
    provenance: dict[str, dict[str, Any]] = {}

    for layer_input in layers:
        if layer_input.layer not in LAYER_NAMES:
            raise ValueError(f"Unsupported analysis layer: {layer_input.layer}")
        counts: Counter[str] = Counter()
        exclusions: Counter[str] = Counter()
        nearest_by_category: dict[str, float] = {}
        road_length_m = 0.0
        considered = 0
        for feature in layer_input.features:
            considered += 1
            geom, exclusion = _valid_geometry(feature)
            if exclusion:
                exclusions[exclusion] += 1
                continue
            metric_geom = transform(geom, project, interleaved=False)
            properties = feature.get("properties") or {}
            category = str(properties.get("category") or "uncategorized")
            if layer_input.layer == "roads":
                if metric_geom.geom_type in {"LineString", "MultiLineString"}:
                    clipped = metric_geom.intersection(search_area)
                    if not clipped.is_empty:
                        road_length_m += clipped.length
                        counts[category] += 1
                else:
                    exclusions["unsupported_for_road_length"] += 1
                continue

            # Exact distance to the projected source geometry handles points,
            # lines, polygons, and multipart objects without a centroid proxy.
            distance = candidate.distance(metric_geom)
            if distance <= radius_m:
                counts[category] += 1
            previous = nearest_by_category.get(category)
            if previous is None or distance < previous:
                nearest_by_category[category] = distance

        result: dict[str, Any] = {
            "input_features": considered,
            "included_feature_counts_within_radius": dict(sorted(counts.items())),
            "excluded_feature_counts": dict(sorted(exclusions.items())),
            "coverage_note": layer_input.coverage_note,
        }
        if layer_input.layer == "roads":
            result["mapped_line_length_within_radius_m"] = round(road_length_m, 2)
            result["interpretation"] = (
                "Mapped OSM road-line length only; not pedestrian accessibility, "
                "routability, footfall, demand, or a complete street inventory."
            )
        else:
            result["nearest_m_by_category"] = {
                key: round(value, 2) for key, value in sorted(nearest_by_category.items())
            }
        layer_results[layer_input.layer] = result
        provenance[layer_input.layer] = {
            "source_sha256": layer_input.source_sha256,
            "source_snapshot_timestamp_utc": layer_input.source_snapshot_timestamp_utc,
            "source_crs": SOURCE_CRS,
            "analysis_crs": ANALYSIS_CRS,
        }

    return {
        "analysis": "mapped café-context indicators",
        "score": None,
        "candidate": {"longitude": longitude, "latitude": latitude, "crs": SOURCE_CRS},
        "radius_m": radius_m,
        "analysis_crs": ANALYSIS_CRS,
        "boundary_status": "provisional study-area context; no authoritative boundary established",
        "layers": layer_results,
        "provenance": provenance,
        "limitations": [
            "OSM feature counts describe mapped representations, not verified businesses or demand.",
            "Null, empty, invalid, and unsupported geometries are excluded and reported; none are fabricated.",
            "No demographic or footfall data is used.",
            "POI distance uses exact projected full-geometry distance; source geometries are not rewritten.",
            "Distances are planar metres in EPSG:32629; source coordinates remain EPSG:4326.",
        ],
    }
