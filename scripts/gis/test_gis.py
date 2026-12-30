"""Small synthetic fixtures for workflow regression tests, not source data."""

import unittest

import osmium

from extract_candidates import Extractor, classify

FIXTURE = """<osm version="0.6">
<node id="1" lat="33.55" lon="-7.65"/>
<node id="2" lat="33.56" lon="-7.65"/>
<node id="3" lat="33.56" lon="-7.64"/>
<way id="5"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/></way>
<relation id="6"><member type="way" ref="5" role="outer"/>
<tag k="type" v="boundary"/><tag k="boundary" v="administrative"/>
<tag k="admin_level" v="8"/></relation></osm>"""


class WorkflowTests(unittest.TestCase):
    def test_review_classes_are_separate(self):
        self.assertNotIn(("cafes", "amenity=cafe"), classify({"shop": "coffee"}))
        self.assertIn(("cafe-review", "amenity=restaurant"),
                      classify({"amenity": "restaurant"}))

    def test_area_can_arrive_before_relation(self):
        source = osmium.io.FileBuffer(FIXTURE.encode("utf-8"), "osm")
        handler = Extractor({})
        relations = []
        for obj in osmium.FileProcessor(source).with_locations().with_areas():
            if isinstance(obj, osmium.osm.Area):
                handler.area(obj)
        for obj in osmium.FileProcessor(source):
            if isinstance(obj, osmium.osm.Relation):
                handler.relation(obj)
                relations.append(obj.id)
        handler.finish_relations()
        self.assertEqual(relations, [6])
        self.assertEqual(len(handler.records), 1)
        self.assertEqual(handler.records[0]["geom"].geom_type, "MultiPolygon")


if __name__ == "__main__":
    unittest.main()
