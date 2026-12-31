"""Compare real-data TypeScript artifact queries with the Python reference."""

from __future__ import annotations

import json
import argparse
import subprocess
from pathlib import Path
from typing import Any

from geojsonl_loader import load_geojsonl_layer
from spatial_analysis import AnalysisInput, analyze_candidate

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARTIFACT_DIR = ROOT / ".local-artifacts/phase-3.4.1/cafes-v6"
SOURCE_PATH = ROOT / "data/processed/casablanca-provisional/cafes.geojsonl"
QUERY_SCRIPT = ROOT / "scripts/gis/query_cafe_flatgeobuf.ts"
CASES = (
    (-7.62, 33.59, 250),
    (-7.62, 33.59, 50),
    (-7.62, 33.59, 1_000),
    (-7.62, 33.59, 2_000),
    (-7.60, 33.58, 500),
    (-7.60, 33.58, 1_000),
    (-7.65, 33.57, 750),
)


def compare(artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> list[dict[str, Any]]:
    loaded = load_geojsonl_layer(SOURCE_PATH, "cafes")
    if loaded.status != "available":
        raise RuntimeError(f"Python reference source status was {loaded.status}")
    reference = AnalysisInput(
        "cafes",
        loaded.features,
        source_sha256=loaded.report["file_sha256"],
        source_snapshot_timestamp_utc=loaded.report["snapshot_timestamp_utc"],
    )
    output: list[dict[str, Any]] = []
    for longitude, latitude, radius_m in CASES:
        completed = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                str(QUERY_SCRIPT),
                "--artifact-dir",
                str(artifact_dir),
                "--longitude",
                str(longitude),
                "--latitude",
                str(latitude),
                "--radius-m",
                str(radius_m),
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        typescript = json.loads(completed.stdout)
        python = analyze_candidate(longitude, latitude, radius_m, [reference])
        python_layer = python["layers"]["cafes"]
        python_count = sum(python_layer["included_feature_counts_within_radius"].values())
        python_nearest = python_layer["nearest_m_by_category"]
        if python_count != typescript["exactFeatureCountWithinRadius"]:
            raise AssertionError(
                f"count parity failed for candidate/radius {longitude},{latitude},{radius_m}"
            )
        if python_nearest != typescript["nearestDistanceMByCategory"]:
            raise AssertionError(
                f"nearest-distance parity failed for candidate/radius {longitude},{latitude},{radius_m}"
            )
        if typescript["provenance"]["sourceSha256"] != loaded.report["file_sha256"]:
            raise AssertionError("source checksum provenance differs")
        output.append(
            {
                "longitude": longitude,
                "latitude": latitude,
                "radiusM": radius_m,
                "bboxCandidates": typescript["bboxCandidateCount"],
                "indexSearchRadiusM": typescript["indexSearchRadiusM"],
                "exactMatches": python_count,
                "nearestByCategoryM": python_nearest,
                "countParity": True,
                "nearestParity": True,
            }
        )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    args = parser.parse_args()
    print(json.dumps(compare(args.artifact_dir), ensure_ascii=False, sort_keys=True, indent=2))
