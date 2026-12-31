"""Offline checks for the versioned café artifact writer."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pyogrio

from build_cafe_flatgeobuf import build_artifact


def feature(osm_type: str, osm_id: int, geometry: dict | None) -> dict:
    return {
        "type": "Feature",
        "geometry": geometry,
        "properties": {
            "osm_type": osm_type,
            "osm_id": osm_id,
            "category": "amenity=cafe",
            "tags": {"amenity": "cafe", "name": f"synthetic-{osm_id}"},
        },
    }


class CafeFlatGeobufBuilderTests(unittest.TestCase):
    def test_build_records_exclusions_and_writes_only_usable_geometries(self):
        valid = feature("node", 10, {"type": "Point", "coordinates": [-7.62, 33.59]})
        null_geometry = feature("way", 11, None)
        invalid_polygon = feature("way", 12, {
            "type": "Polygon",
            "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]],
        })
        unsupported_line = feature("way", 13, {
            "type": "LineString",
            "coordinates": [[-7.62, 33.59], [-7.61, 33.60]],
        })
        empty_point = feature("node", 14, {"type": "Point", "coordinates": []})
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "cafes.geojsonl"
            source.write_text(
                "\n".join(
                    json.dumps(item)
                    for item in (
                        valid,
                        null_geometry,
                        invalid_polygon,
                        unsupported_line,
                        empty_point,
                    )
                )
                + "\n{malformed\n",
                encoding="utf-8",
            )
            output = root / "artifact-v1"
            manifest = build_artifact(source, output)

            self.assertEqual(manifest["featureCount"], 1)
            self.assertEqual(manifest["source"]["featureCount"], 6)
            self.assertEqual(manifest["source"]["validGeometryCount"], 1)
            self.assertEqual(manifest["source"]["malformedRecordCount"], 1)
            self.assertEqual(manifest["source"]["exclusionCounts"], {
                "invalid_geometry": 1,
                "null_geometry": 1,
                "empty_geometry": 1,
                "unsupported_geometry_type": 1,
            })
            info = pyogrio.read_info(output / "cafes.fgb")
            self.assertEqual(info["features"], 1)
            self.assertEqual(info["geometry_type"], "Unknown")

    def test_existing_output_directory_is_refused_without_modification(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "cafes.geojsonl"
            source.write_text(json.dumps(feature("node", 1, {
                "type": "Point", "coordinates": [-7.62, 33.59],
            })) + "\n", encoding="utf-8")
            output = root / "artifact-v1"
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("existing artifact stays", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                build_artifact(source, output)

            self.assertEqual(marker.read_text(encoding="utf-8"), "existing artifact stays")


if __name__ == "__main__":
    unittest.main()
