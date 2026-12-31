"""Synthetic GeoJSONL loader and CLI coverage tests."""

import json
import tempfile
import unittest
from pathlib import Path
from json import dumps

from analyze_candidate import build_report, main
from geojsonl_loader import load_geojsonl_layer


def feature(geometry, *, category="amenity=cafe"):
    return {"type": "Feature", "geometry": geometry, "properties": {
        "osm_type": "node", "osm_id": 123, "category": category,
        "source": "OpenStreetMap via Geofabrik",
        "snapshot_timestamp_utc": "2026-12-28T21:21:02Z",
    }}


class GeoJsonlLoaderTests(unittest.TestCase):
    def test_loads_preserves_source_identity_crs_and_checksum(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cafes.geojsonl"
            original = json.dumps(feature({"type": "Point", "coordinates": [-7.62, 33.59]})) + "\n"
            path.write_text(original, encoding="utf-8")
            result = load_geojsonl_layer(path, "cafes")
            self.assertEqual(result.status, "available")
            self.assertEqual(result.features[0]["properties"]["osm_id"], 123)
            self.assertEqual(result.report["valid_geometry_count"], 1)
            self.assertEqual(result.report["geographic_bounds_epsg4326"], [-7.62, 33.59, -7.62, 33.59])
            self.assertEqual(len(result.report["file_sha256"]), 64)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_tracks_malformed_null_and_unsupported_records(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cafes.geojsonl"
            records = [
                json.dumps(feature(None)),
                json.dumps(feature({"type": "LineString", "coordinates": [[-7.62, 33.59], [-7.61, 33.60]]})),
                "{bad json",
            ]
            path.write_text("\n".join(records) + "\n", encoding="utf-8")
            result = load_geojsonl_layer(path, "cafes")
            self.assertEqual(result.status, "invalid_or_incomplete_source")
            self.assertEqual(result.report["feature_count"], 3)
            self.assertEqual(result.report["malformed_record_count"], 1)
            self.assertEqual(result.report["exclusion_counts"], {
                "null_geometry": 1, "unsupported_geometry_type": 1,
            })

    def test_missing_empty_and_no_usable_layers_are_distinct(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(load_geojsonl_layer(root / "missing", "cafes").status, "missing_file")
            empty = root / "empty.geojsonl"
            empty.write_text("", encoding="utf-8")
            self.assertEqual(load_geojsonl_layer(empty, "cafes").status, "available_empty")
            nulls = root / "null.geojsonl"
            nulls.write_text(json.dumps(feature(None)) + "\n", encoding="utf-8")
            result = load_geojsonl_layer(nulls, "cafes")
            self.assertEqual(result.status, "available_no_usable_geometries")

    def test_valid_walking_point_in_road_source_is_not_bad_source_geometry(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "roads.geojsonl"
            path.write_text(json.dumps(feature({
                "type": "Point", "coordinates": [-7.62, 33.59]
            }, category="highway=crossing")) + "\n", encoding="utf-8")
            result = load_geojsonl_layer(path, "roads")
            self.assertEqual(result.status, "available")
            self.assertEqual(result.report["valid_geometry_count"], 1)

    def test_cli_distinguishes_zero_matches_from_missing_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cafes = root / "cafes.geojsonl"
            cafes.write_text(json.dumps(feature({
                "type": "Point", "coordinates": [-7.62, 33.59]
            })) + "\n", encoding="utf-8")
            report, gaps = build_report(-7.62, 33.59, 100, ["cafes", "transport"], root)
            self.assertTrue(gaps)
            self.assertEqual(report["layers"]["cafes"]["availability_status"], "available")
            self.assertEqual(report["layers"]["transport"]["availability_status"], "missing_file")
            self.assertIsNone(report["layers"]["transport"]["included_feature_counts_within_radius"])
            self.assertEqual(report["layers"]["cafes"]["included_feature_counts_within_radius"],
                             {"amenity=cafe": 1})

    def test_cli_rejects_invalid_candidate_with_nonzero_status(self):
        with tempfile.TemporaryDirectory() as temp:
            code = main(["--longitude", "300", "--latitude", "33", "--radius-m", "100",
                         "--layers", "cafes", "--data-dir", temp])
            self.assertEqual(code, 2)

    def test_real_fixture_report_serialization_is_deterministic(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "cafes.geojsonl").write_text(json.dumps(feature({
                "type": "Point", "coordinates": [-7.62, 33.59]
            })) + "\n", encoding="utf-8")
            args = (-7.62, 33.59, 1000, ["cafes"], root)
            first, _ = build_report(*args)
            second, _ = build_report(*args)
            self.assertEqual(dumps(first, ensure_ascii=False, indent=2, sort_keys=True),
                             dumps(second, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
