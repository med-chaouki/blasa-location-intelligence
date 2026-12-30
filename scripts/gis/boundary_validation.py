"""Pure checks for boundary candidates represented in WGS 84 GeoJSON."""

from __future__ import annotations

from math import isfinite


def validate_boundary_geometry(geometry) -> dict:
    """Report registry eligibility without asserting administrative authority.

    GeoJSON coordinates are interpreted as WGS 84 longitude/latitude. This
    verifies coordinate ranges, not the provenance or correctness of a CRS.
    """
    errors = []
    if geometry is None:
        return {
            "registry_eligible": False,
            "geometry_type": None,
            "expected_crs": "EPSG:4326 (GeoJSON longitude/latitude interpretation)",
            "errors": ["missing_geometry"],
        }

    geometry_type = geometry.geom_type
    if geometry_type not in {"Polygon", "MultiPolygon"}:
        errors.append("geometry_type_not_polygon_or_multipolygon")
    if geometry.is_empty:
        errors.append("empty_geometry")
    if not geometry.is_valid:
        errors.append("invalid_geometry")

    min_x, min_y, max_x, max_y = geometry.bounds
    bounds_finite = all(isfinite(value) for value in geometry.bounds)
    if not bounds_finite or not (
        -180 <= min_x <= max_x <= 180 and -90 <= min_y <= max_y <= 90
    ):
        errors.append("coordinates_outside_wgs84_ranges")

    return {
        "registry_eligible": not errors,
        "geometry_type": geometry_type,
        "expected_crs": "EPSG:4326 (GeoJSON longitude/latitude interpretation)",
        "errors": errors,
    }
