"""Compare all-layer FlatGeobuf results with the Python reference engine."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from build_spatial_flatgeobuf import DATA_DIR, LAYERS
from geojsonl_loader import load_geojsonl_layer
from spatial_analysis import AnalysisInput, analyze_candidate

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARTIFACT_DIR = ROOT / ".local-artifacts/phase-3.4.2/dataset-v2"
QUERY_SCRIPT = ROOT / "scripts/gis/query_spatial_flatgeobuf.ts"
CASES = (
    (-7.62, 33.59, 250),
    (-7.62, 33.59, 1_000),
    (-7.60, 33.58, 500),
    (-7.65, 33.57, 1_000),
)


def compare(artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> list[dict[str, Any]]:
    loaded_by_layer = {
        layer: load_geojsonl_layer(DATA_DIR / filename, layer)
        for layer, filename in LAYERS.items()
    }
    if any(item.report["valid_geometry_count"] == 0 for item in loaded_by_layer.values()):
        raise RuntimeError("one or more layers have no usable geometry")
    reference_inputs = [
        AnalysisInput(
            layer,
            loaded.features,
            source_sha256=loaded.report["file_sha256"],
            source_snapshot_timestamp_utc=loaded.report["snapshot_timestamp_utc"],
        )
        for layer, loaded in loaded_by_layer.items()
    ]
    output: list[dict[str, Any]] = []
    for longitude, latitude, radius_m in CASES:
        completed = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                str(QUERY_SCRIPT),
                "--artifact-dir",
                str(artifact_dir),
                "--layer",
                ",".join(LAYERS),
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
            encoding="utf-8",
        )
        actual_by_layer = {
            item["layer"]: item for item in json.loads(completed.stdout)["results"]
        }
        expected = analyze_candidate(longitude, latitude, radius_m, reference_inputs)["layers"]
        for layer, loaded in loaded_by_layer.items():
            actual = actual_by_layer[layer]
            reference = expected[layer]
            if actual["includedFeatureCountsWithinRadius"] != reference["included_feature_counts_within_radius"]:
                raise AssertionError(f"{layer} count/category parity failed at {longitude},{latitude},{radius_m}")
            if actual["sourceSha256"] != loaded.report["file_sha256"]:
                raise AssertionError(f"{layer} source checksum provenance differs")
            if actual["sourceSnapshotTimestampUtc"] != loaded.report["snapshot_timestamp_utc"]:
                raise AssertionError(f"{layer} source timestamp provenance differs")
            parity = {"counts": True, "sourceProvenance": True}
            if layer == "roads":
                expected_length = reference["mapped_line_length_within_radius_m"]
                actual_length = actual["mappedLineLengthWithinRadiusM"]
                difference = abs(expected_length - actual_length)
                if difference > 0.02:
                    raise AssertionError(f"road clipped length differs by more than 0.02 m")
                parity["clippedRoadLength"] = True
                measured: dict[str, Any] = {
                    "pythonClippedLengthM": expected_length,
                    "typescriptClippedLengthM": actual_length,
                    "absoluteDifferenceM": round(difference, 6),
                }
            else:
                if actual["nearestMByCategory"] != reference["nearest_m_by_category"]:
                    raise AssertionError(f"{layer} nearest parity failed at {longitude},{latitude},{radius_m}")
                parity["nearest"] = True
                measured = {
                    "matchedRepresentations": sum(reference["included_feature_counts_within_radius"].values()),
                    "categoryCount": len(reference["nearest_m_by_category"]),
                }
            output.append(
                {
                    "layer": layer,
                    "longitude": longitude,
                    "latitude": latitude,
                    "radiusM": radius_m,
                    "sourceStatus": loaded.status,
                    "sourceFeatureCount": loaded.report["feature_count"],
                    "validGeometryCount": loaded.report["valid_geometry_count"],
                    "exclusionCounts": loaded.report["exclusion_counts"],
                    "parity": parity,
                    "measured": measured,
                }
            )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    args = parser.parse_args()
    print(json.dumps(compare(args.artifact_dir), ensure_ascii=False, sort_keys=True, indent=2))
