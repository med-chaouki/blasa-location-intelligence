"""Synthetic tests for metric and explainable candidate-context indicators."""

import unittest

from pyproj import Transformer
from shapely import transform
from shapely.geometry import LineString, MultiLineString, Point, Polygon, mapping

from spatial_analysis import AnalysisInput, analyze_candidate


class SpatialAnalysisTests(unittest.TestCase):
    def test_metric_radius_counts_and_nearest_distance(self):
        project = Transformer.from_crs("EPSG:4326", "EPSG:32629", always_xy=True)
        inverse = Transformer.from_crs("EPSG:32629", "EPSG:4326", always_xy=True)
        x, y = project.transform(-7.62, 33.59)
        nearby = transform(Point(x + 100, y), inverse.transform, interleaved=False)
        far = transform(Point(x + 500, y), inverse.transform, interleaved=False)
        result = analyze_candidate(
            -7.62,
            33.59,
            250,
            [AnalysisInput("cafes", [
                {"type": "Feature", "geometry": mapping(nearby), "properties": {"category": "amenity=cafe"}},
                {"type": "Feature", "geometry": mapping(far), "properties": {"category": "amenity=cafe"}},
            ], source_sha256="a" * 64, source_snapshot_timestamp_utc="2026-12-28T21:21:02Z")],
        )
        cafes = result["layers"]["cafes"]
        self.assertEqual(cafes["included_feature_counts_within_radius"], {"amenity=cafe": 1})
        self.assertAlmostEqual(cafes["nearest_m_by_category"]["amenity=cafe"], 100, delta=1)
        self.assertIsNone(result["score"])
        self.assertEqual(result["provenance"]["cafes"]["source_crs"], "EPSG:4326")

    def test_null_and_invalid_geometries_are_reported_not_fabricated(self):
        invalid_polygon = {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]}
        result = analyze_candidate(
            -7.62, 33.59, 500,
            [AnalysisInput("transport", [
                {"type": "Feature", "geometry": None, "properties": {"category": "station"}},
                {"type": "Feature", "geometry": invalid_polygon, "properties": {"category": "station"}},
            ])],
        )
        self.assertEqual(result["layers"]["transport"]["excluded_feature_counts"],
                         {"invalid_geometry": 1, "null_geometry": 1})
        self.assertEqual(result["layers"]["transport"]["included_feature_counts_within_radius"], {})

    def test_road_indicator_is_clipped_length_and_not_accessibility(self):
        project = Transformer.from_crs("EPSG:4326", "EPSG:32629", always_xy=True)
        inverse = Transformer.from_crs("EPSG:32629", "EPSG:4326", always_xy=True)
        x, y = project.transform(-7.62, 33.59)
        road = transform(LineString([(x - 500, y), (x + 500, y)]),
                         inverse.transform, interleaved=False)
        result = analyze_candidate(
            -7.62, 33.59, 200,
            [AnalysisInput("roads", [{"type": "Feature", "geometry": mapping(road),
                                       "properties": {"category": "highway=primary"}}])],
        )
        roads = result["layers"]["roads"]
        self.assertAlmostEqual(roads["mapped_line_length_within_radius_m"], 400, delta=2)
        self.assertIn("not pedestrian accessibility", roads["interpretation"])

    def test_polygon_and_multipart_distances_use_nearest_geometry_not_centroid(self):
        project = Transformer.from_crs("EPSG:4326", "EPSG:32629", always_xy=True)
        inverse = Transformer.from_crs("EPSG:32629", "EPSG:4326", always_xy=True)
        x, y = project.transform(-7.62, 33.59)
        polygon = transform(
            Polygon([(x + 20, y - 10), (x + 520, y - 10),
                     (x + 520, y + 10), (x + 20, y + 10), (x + 20, y - 10)]),
            inverse.transform, interleaved=False,
        )
        multipart = transform(
            MultiLineString([[(x + 300, y + 300), (x + 400, y + 300)],
                             [(x + 40, y + 50), (x + 60, y + 50)]]),
            inverse.transform, interleaved=False,
        )
        result = analyze_candidate(-7.62, 33.59, 100, [AnalysisInput("education", [
            {"type": "Feature", "geometry": mapping(polygon), "properties": {"category": "school"}},
            {"type": "Feature", "geometry": mapping(multipart), "properties": {"category": "transit-line"}},
        ])])
        layer = result["layers"]["education"]
        self.assertEqual(layer["included_feature_counts_within_radius"],
                         {"school": 1, "transit-line": 1})
        self.assertAlmostEqual(layer["nearest_m_by_category"]["school"], 20, delta=1)
        self.assertAlmostEqual(layer["nearest_m_by_category"]["transit-line"], 64.03, delta=1)

    def test_radius_boundary_is_inclusive(self):
        project = Transformer.from_crs("EPSG:4326", "EPSG:32629", always_xy=True)
        inverse = Transformer.from_crs("EPSG:32629", "EPSG:4326", always_xy=True)
        x, y = project.transform(-7.62, 33.59)
        exact = transform(Point(x + 100, y), inverse.transform, interleaved=False)
        result = analyze_candidate(-7.62, 33.59, 100, [AnalysisInput("cafes", [
            {"type": "Feature", "geometry": mapping(exact), "properties": {"category": "cafe"}}
        ])])
        self.assertEqual(result["layers"]["cafes"]["included_feature_counts_within_radius"],
                         {"cafe": 1})

    def test_rejects_bad_candidate_and_radius(self):
        with self.assertRaises(ValueError):
            analyze_candidate(200, 33.59, 100, [])
        with self.assertRaises(ValueError):
            analyze_candidate(-7.62, 33.59, 0, [])


if __name__ == "__main__":
    unittest.main()
