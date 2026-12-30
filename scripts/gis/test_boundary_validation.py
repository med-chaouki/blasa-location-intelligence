"""Focused geometry eligibility tests; no source data is written."""

import unittest

from shapely.geometry import MultiPolygon, Polygon, box

from boundary_validation import validate_boundary_geometry


class BoundaryValidationTests(unittest.TestCase):
    def test_valid_polygon_is_eligible(self):
        result = validate_boundary_geometry(box(-7.7, 33.5, -7.6, 33.6))
        self.assertTrue(result["registry_eligible"])
        self.assertEqual(result["geometry_type"], "Polygon")

    def test_valid_multipolygon_is_eligible(self):
        result = validate_boundary_geometry(
            MultiPolygon([box(-7.7, 33.5, -7.6, 33.6)])
        )
        self.assertTrue(result["registry_eligible"])

    def test_empty_geometry_is_rejected(self):
        result = validate_boundary_geometry(Polygon())
        self.assertFalse(result["registry_eligible"])
        self.assertIn("empty_geometry", result["errors"])

    def test_invalid_polygon_is_rejected(self):
        bow_tie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
        result = validate_boundary_geometry(bow_tie)
        self.assertFalse(result["registry_eligible"])
        self.assertIn("invalid_geometry", result["errors"])

    def test_non_polygon_geometry_is_rejected(self):
        from shapely.geometry import LineString

        result = validate_boundary_geometry(LineString([(-7.7, 33.5), (-7.6, 33.6)]))
        self.assertFalse(result["registry_eligible"])
        self.assertIn("geometry_type_not_polygon_or_multipolygon", result["errors"])

    def test_out_of_range_coordinates_are_rejected(self):
        result = validate_boundary_geometry(box(500, 33.5, 501, 33.6))
        self.assertFalse(result["registry_eligible"])
        self.assertIn("coordinates_outside_wgs84_ranges", result["errors"])

    def test_missing_geometry_is_rejected(self):
        result = validate_boundary_geometry(None)
        self.assertFalse(result["registry_eligible"])
        self.assertIn("missing_geometry", result["errors"])


if __name__ == "__main__":
    unittest.main()
