"""Offline safeguards for the multi-layer artifact writer."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pyogrio

from build_spatial_flatgeobuf import LAYERS, build_set


def point_feature(osm_id: int, geometry: dict | None) -> dict:
    return {
        "type": "Feature",
        "geometry": geometry,
        "properties": {
            "osm_type": "node",
            "osm_id": osm_id,
            "category": "test",
            "source": "synthetic",
            "snapshot_timestamp_utc": "2026-01-01T00:00:00Z",
        },
    }


class SpatialFlatGeobufBuilderTests(unittest.TestCase):
    def test_build_set_preserves_layer_status_and_null_exclusions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "input"
            source_dir.mkdir()
            for index, filename in enumerate(LAYERS.values(), start=1):
                records = [point_feature(index, {"type": "Point", "coordinates": [-9, 0]})]
                if filename == "transport.geojsonl":
                    records.append(point_feature(index + 10, None))
                (source_dir / filename).write_text(
                    "\n".join(json.dumps(record) for record in records) + "\n",
                    encoding="utf-8",
                )
            output = root / "release-v1"
            result = build_set(output, source_dir)
            self.assertEqual(set(result["layers"]), set(LAYERS))
            self.assertEqual(result["artifactSchemaVersion"], "2")
            self.assertEqual(result["layers"]["transport"]["featureCount"], 1)
            self.assertEqual(
                result["layers"]["transport"]["source"]["exclusionCounts"],
                {"null_geometry": 1},
            )
            self.assertEqual(
                json.loads((output / "manifest.json").read_text(encoding="utf-8")),
                result,
            )
            for layer in LAYERS:
                self.assertTrue((output / f"{layer}.fgb").is_file())

    def test_rebuilds_have_identical_layer_artifact_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "input"
            source_dir.mkdir()
            for filename in LAYERS.values():
                (source_dir / filename).write_text(
                    json.dumps(point_feature(1, {"type": "Point", "coordinates": [-9, 0]})) + "\n",
                    encoding="utf-8",
                )
            first = build_set(root / "release-v1", source_dir)
            second = build_set(root / "release-v2", source_dir)
            self.assertEqual(
                {layer: first["layers"][layer]["sha256"] for layer in LAYERS},
                {layer: second["layers"][layer]["sha256"] for layer in LAYERS},
            )

    def test_missing_layer_fails_closed_without_publishing_partial_set(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "input"
            source_dir.mkdir()
            for filename in LAYERS.values():
                (source_dir / filename).write_text(
                    json.dumps(point_feature(1, {"type": "Point", "coordinates": [-9, 0]})) + "\n",
                    encoding="utf-8",
                )
            (source_dir / "roads.geojsonl").unlink()
            output = root / "release-v1"
            with self.assertRaisesRegex(ValueError, "roads has no usable geometries"):
                build_set(output, source_dir)
            self.assertFalse(output.exists())

    def test_unicode_source_properties_are_serialized_as_ascii_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "input"
            source_dir.mkdir()
            for filename in LAYERS.values():
                item = point_feature(1, {"type": "Point", "coordinates": [-9, 0]})
                item["properties"]["category"] = "office=électricité"
                item["properties"]["name"] = "École"
                (source_dir / filename).write_text(json.dumps(item, ensure_ascii=False) + "\n", encoding="utf-8")
            manifest = build_set(root / "release-v1", source_dir)
            self.assertIn("office=électricité", manifest["layers"]["cafes"]["categories"])
            self.assertIn("électricité", (root / "release-v1" / "manifest.json").read_text(encoding="utf-8"))
            metadata, _, _, field_data = pyogrio.raw.read(root / "release-v1" / "cafes.fgb")
            values = {
                name: field_data[index][0]
                for index, name in enumerate(metadata["fields"])
            }
            self.assertEqual(json.loads(values["category_json"]), "office=électricité")
            self.assertEqual(json.loads(values["source_properties_json"])["name"], "École")

    def test_existing_release_directory_is_refused_without_modification(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "input"
            source_dir.mkdir()
            for filename in LAYERS.values():
                (source_dir / filename).write_text(
                    json.dumps(point_feature(1, {"type": "Point", "coordinates": [-9, 0]})) + "\n",
                    encoding="utf-8",
                )
            output = root / "release-v1"
            output.mkdir()
            marker = output / "preserve.txt"
            marker.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                build_set(output, source_dir)
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
