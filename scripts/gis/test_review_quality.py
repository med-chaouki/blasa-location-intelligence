"""Regression tests for Phase 2.2 review findings using synthetic examples."""

import unittest

from shapely.geometry import box

from extract_candidates import BBOX, ENVELOPE, classify
from review_quality import geometry_membership, transport_pair_reason


def object(osm_type, name="", **tags):
    return {"type": osm_type, "tags": {"name": name, **tags}}


class ReviewTests(unittest.TestCase):
    def test_provisional_extent_is_rectangle(self):
        self.assertEqual(ENVELOPE.geom_type, "Polygon")
        self.assertEqual(ENVELOPE.bounds, BBOX)
        self.assertTrue(ENVELOPE.equals(box(*BBOX)))

    def test_cafe_and_review_predicates_overlap_by_object(self):
        tags = {"amenity": "cafe", "shop": "bakery"}
        self.assertIn(("cafes", "amenity=cafe"), classify(tags))
        self.assertIn(("cafe-review", "shop=bakery"), classify(tags))
        self.assertIn(("cafe-review", "amenity=restaurant"),
                      classify({"amenity": "restaurant"}))
        self.assertNotIn(("cafes", "amenity=cafe"), classify({"shop": "coffee"}))

    def test_transport_pair_review_thresholds(self):
        self.assertEqual(transport_pair_reason(object("node", "Maarif"),
                         object("node", "Mâarif"), 19.99), "")
        self.assertEqual(transport_pair_reason(object("node", "Station A"),
                         object("way", "Station B"), 5), "cross_primitive_5m")
        self.assertEqual(transport_pair_reason(object("node", "Station A"),
                         object("way", "Station B"), 5.01), "")
        self.assertEqual(transport_pair_reason(object("node", "Station A"),
                         object("node", "Station B"), 1), "")
        self.assertEqual(transport_pair_reason(object("node", "Maarif"),
                         object("node", "Mâarif"), 1), "")

    def test_city_membership_distinguishes_full_geometry(self):
        city = box(0, 0, 10, 10)
        self.assertEqual(geometry_membership(city, box(1, 1, 2, 2)), "inside")
        self.assertEqual(geometry_membership(city, box(9, 9, 11, 11)), "crosses_or_touches")
        self.assertEqual(geometry_membership(city, box(20, 20, 21, 21)), "outside")
        self.assertEqual(geometry_membership(city, None), "unknown_geometry")


if __name__ == "__main__":
    unittest.main()
