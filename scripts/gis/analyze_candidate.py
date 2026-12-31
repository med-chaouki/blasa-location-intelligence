"""Run reproducible local café-context analysis from extracted GeoJSONL layers."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from geojsonl_loader import LayerLoadResult, load_geojsonl_layer
from output_safety import safe_write_text
from spatial_analysis import LAYER_NAMES, AnalysisInput, analyze_candidate

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT / "data/processed/casablanca-provisional"
ALL_SOURCE_LAYERS = (*LAYER_NAMES, "cafe-review", "boundaries")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--radius-m", type=float, required=True)
    parser.add_argument("--layers", nargs="+", choices=LAYER_NAMES, default=list(LAYER_NAMES))
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path, help="Write JSON to a new path; existing files are refused.")
    return parser


def build_report(longitude: float, latitude: float, radius_m: float,
                 selected_layers: list[str], data_dir: Path) -> tuple[dict, bool]:
    loaded: dict[str, LayerLoadResult] = {
        layer: load_geojsonl_layer(data_dir / f"{layer}.geojsonl", layer)
        for layer in selected_layers
    }
    analysis_inputs = [
        AnalysisInput(
            layer=item.layer,
            features=item.features,
            source_sha256=item.report["file_sha256"],
            source_snapshot_timestamp_utc=(
                None if item.report["snapshot_timestamp_utc"] == "unavailable"
                else item.report["snapshot_timestamp_utc"]
            ),
            coverage_note=(
                "OSM mapped representations; incomplete coverage, not a census."
            ),
        )
        for item in loaded.values()
        if item.status in {"available", "available_empty", "invalid_or_incomplete_source", "available_no_usable_geometries"}
    ]
    try:
        analysis = analyze_candidate(longitude, latitude, radius_m, analysis_inputs)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    for layer, item in loaded.items():
        if item.status not in {"available", "available_empty", "invalid_or_incomplete_source", "available_no_usable_geometries"}:
            continue
        analysis["layers"][layer]["availability_status"] = item.status
        analysis["layers"][layer]["source_quality"] = item.report
    for layer, item in loaded.items():
        if layer not in analysis["layers"]:
            analysis["layers"][layer] = {
                "availability_status": item.status,
                "source_quality": item.report,
                "included_feature_counts_within_radius": None,
                "coverage_note": "Unavailable source is not interpreted as zero nearby features.",
            }
    analysis["layers"] = dict(sorted(analysis["layers"].items()))
    analysis["coverage_status"] = (
        "selected_source_files_readable" if all(item.status == "available" for item in loaded.values())
        else "data_gaps_present"
    )
    try:
        analysis["source_directory"] = data_dir.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        analysis["source_directory"] = "external-directory"
    analysis["available_non_analysis_layers"] = [
        layer for layer in ALL_SOURCE_LAYERS if layer not in LAYER_NAMES
    ]
    analysis["limitations"].append(
        "Selected layers are loaded from local files; source snapshot metadata may be unavailable per layer."
    )
    return analysis, any(item.status in {"missing_file", "unreadable_source", "invalid_or_incomplete_source"}
                         for item in loaded.values())


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report, has_gaps = build_report(
            args.longitude, args.latitude, args.radius_m, args.layers, args.data_dir
        )
    except (OSError, ValueError) as exc:
        print(f"analysis failed: {exc}", file=sys.stderr)
        return 2
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        try:
            safe_write_text(args.output, serialized)
        except (OSError, SystemExit) as exc:
            print(f"analysis output failed: {exc}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(serialized)
    return 3 if has_gaps or report["coverage_status"] == "data_gaps_present" else 0


if __name__ == "__main__":
    raise SystemExit(main())
