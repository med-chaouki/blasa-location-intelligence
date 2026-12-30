"""Focused regression tests for write-once GIS output behavior."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from output_safety import (
    create_run_dir,
    input_file_records,
    run_metadata,
    safe_write_text,
    validate_repo_path,
    write_run_manifest,
)
from write_quality_report import main as write_quality_report_main


class OutputSafetyTests(unittest.TestCase):
    def test_run_directories_are_unique_and_never_reused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "processed"
            first = create_run_dir(root, "extract", "a" * 64, processed_root=root)
            second = create_run_dir(root, "extract", "a" * 64, processed_root=root)
            self.assertNotEqual(first, second)
            self.assertTrue(first.is_dir())
            self.assertTrue(second.is_dir())

    def test_explicit_run_directory_must_not_exist(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "processed"
            existing = root / "reviewed"
            existing.mkdir(parents=True)
            with self.assertRaises(SystemExit):
                create_run_dir(root, "extract", "b" * 64,
                               explicit=str(existing), processed_root=root)
            self.assertTrue(existing.is_dir())

    def test_existing_file_is_preserved_without_explicit_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "report.txt"
            target.write_text("reviewed content", encoding="utf-8")
            with self.assertRaises(SystemExit):
                safe_write_text(target, "replacement")
            self.assertEqual(target.read_text(encoding="utf-8"), "reviewed content")

    def test_explicit_overwrite_is_required_to_replace_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "report.txt"
            target.write_text("old", encoding="utf-8")
            safe_write_text(target, "new", overwrite=True)
            self.assertEqual(target.read_text(encoding="utf-8"), "new")

    def test_invalid_external_report_path_fails_before_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repository"
            outside = Path(temporary) / "outside" / "report.md"
            with self.assertRaises(SystemExit):
                validate_repo_path(outside, root=root)
            self.assertFalse(outside.exists())

    def test_quality_report_main_rejects_external_path_before_reading_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary) / "outside" / "report.md"
            with self.assertRaises(SystemExit):
                write_quality_report_main(["--output", str(outside)])
            self.assertFalse(outside.exists())

    def test_valid_report_path_is_resolved_inside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repository"
            target = root / "docs" / "report.md"
            self.assertEqual(validate_repo_path(target, root=root), target.resolve())

    def test_failed_new_write_leaves_no_partial_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "partial.txt"
            from unittest.mock import patch

            with patch("output_safety.os.fsync", side_effect=OSError("test failure")):
                with self.assertRaises(OSError):
                    safe_write_text(target, "partial content")
            self.assertFalse(target.exists())

    def test_failed_explicit_overwrite_preserves_old_contents(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "report.txt"
            target.write_text("reviewed content", encoding="utf-8")
            with patch("output_safety.os.fsync", side_effect=OSError("test failure")):
                with self.assertRaises(OSError):
                    safe_write_text(target, "replacement", overwrite=True)
            self.assertEqual(target.read_text(encoding="utf-8"), "reviewed content")

    def test_manifest_input_hash_matches_independent_sha256(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "data" / "layer.geojsonl"
            source.parent.mkdir(parents=True)
            source.write_bytes(b'{"type":"FeatureCollection"}\n')
            manifest_dir = root / "run"
            manifest_dir.mkdir()
            records = input_file_records([source], root=root)
            expected = hashlib.sha256(source.read_bytes()).hexdigest()
            self.assertEqual(records, [{"path": "data/layer.geojsonl", "sha256": expected}])
            metadata = run_metadata(
                "a" * 64,
                "validate_layers.py",
                packages=(),
                parameters={"layers": ["example"]},
                input_files=records,
            )
            write_run_manifest(manifest_dir, metadata)
            persisted = json.loads((manifest_dir / "run-manifest.json").read_text())
            self.assertEqual(persisted["input_files"][0]["sha256"], expected)
            self.assertEqual(persisted["parameters"], {"layers": ["example"]})


if __name__ == "__main__":
    unittest.main()
