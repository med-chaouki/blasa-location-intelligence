"""Focused checks for Phase 2.3 boundary area review inputs and conclusions."""

import unittest

from validate_boundaries_phase23 import (
    HCP_ARRONDISSEMENT_PREFECTURE_AREAS_KM2,
    HCP_COMMUNE_AREA_KM2,
    HCP_MECHOUAR_AREA_KM2,
    HCP_PREFECTURE_AREA_KM2,
    area_km2,
    read_features,
    ROOT,
)


class Phase23BoundaryTests(unittest.TestCase):
    def test_hcp_area_sums_reconcile_only_at_aggregate_level(self):
        self.assertAlmostEqual(sum(v[1] for v in HCP_ARRONDISSEMENT_PREFECTURE_AREAS_KM2.values()), 216.10)
        self.assertAlmostEqual(HCP_COMMUNE_AREA_KM2 + HCP_MECHOUAR_AREA_KM2, HCP_PREFECTURE_AREA_KM2)

    def test_candidate_relations_exist_and_have_valid_areas(self):
        path = ROOT / "data/processed/casablanca-provisional/boundaries.geojsonl"
        features = read_features(path)
        found = {
            int(str(f["properties"]["osm_id"]).split("/")[-1]): f
            for f in features
            if f.get("properties", {}).get("osm_type") == "relation"
        }
        for relation_id in (4072985, 2523504, 4748610, *HCP_ARRONDISSEMENT_PREFECTURE_AREAS_KM2):
            self.assertIn(relation_id, found)
            self.assertGreater(area_km2(found[relation_id]), 0)

    def test_per_unit_offsets_are_not_hidden_by_aggregate(self):
        path = ROOT / "data/processed/quality-review/phase-2.3-boundary-validation.json"
        if not path.exists():
            self.skipTest("Run validate_boundaries_phase23.py to generate review output")
        import json
        report = json.loads(path.read_text(encoding="utf-8"))
        rows = report["osm_candidates"]["arrondissement_prefecture_candidates"]
        self.assertTrue(any(abs(row["difference_km2"]) > 1 for row in rows))
        self.assertEqual(len(rows), 8)


if __name__ == "__main__":
    unittest.main()
