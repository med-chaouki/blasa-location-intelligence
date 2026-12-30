"""Regression tests for generated Phase 2.2 report references."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import write_phase22_reports


class Phase22ReportTests(unittest.TestCase):
    def test_decision_report_links_to_selected_review_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review_dir = root / "selected-review-run"
            docs_dir = root / "docs"
            review_dir.mkdir()
            docs_dir.mkdir()
            (review_dir / "review-summary.json").write_text(
                json.dumps({"spatial": {"symmetric_difference_km2": 0.422}}),
                encoding="utf-8",
            )

            with (
                patch.object(write_phase22_reports, "ROOT", root),
                patch.object(write_phase22_reports, "DOCS", docs_dir),
                patch.object(write_phase22_reports, "boundary_doc", return_value="boundary"),
                patch.object(write_phase22_reports, "cafe_doc", return_value="cafe"),
                patch.object(write_phase22_reports, "transport_doc", return_value="transport"),
                patch.object(write_phase22_reports, "spatial_doc", return_value="spatial"),
            ):
                write_phase22_reports.main(["--review-dir", str(review_dir)])

            report_path = next(docs_dir.glob("phase-2.2-quality-decision-*.md"))
            report = report_path.read_text(encoding="utf-8")
            expected_reference = Path(os.path.relpath(review_dir, docs_dir)).as_posix()

            self.assertIn(f"[`{expected_reference}/`]({expected_reference}/)", report)
            self.assertNotIn("{review_reference}", report)


if __name__ == "__main__":
    unittest.main()
