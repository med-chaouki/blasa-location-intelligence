"""Render a timestamped Phase 2.1 report from validated local outputs."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from extract_candidates import OUTPUT, ROOT
from output_safety import safe_write_text, validate_repo_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quality-dir", default=str(OUTPUT))
    parser.add_argument("--validation-summary", default=str(OUTPUT / "validation-summary.json"))
    parser.add_argument("--output", help="Explicit report path; existing files need --overwrite.")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    proposed_output = (Path(args.output) if args.output else
                       ROOT / "docs/data" / (
                           "phase-2.1-quality-report-" +
                           datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".md"
                       ))
    output = validate_repo_path(proposed_output)
    quality_dir = Path(args.quality_dir).resolve()
    quality = json.loads((quality_dir / "quality-summary.json").read_text(encoding="utf-8"))
    validation = json.loads(Path(args.validation_summary).resolve().read_text(encoding="utf-8"))
    if not validation["sha256_verified"]:
        raise SystemExit("Run validation first.")
    lines = [
        "# Phase 2.1 quality report", "",
        "## Scope and interpretation", "",
        "These are observed OSM feature rows intersecting the provisional WGS 84 envelope "
        "(-7.80, 33.48, -7.45, 33.70), not verified businesses or an official commune inventory. "
        "Full geometries are retained, including portions outside the envelope. A source object "
        "can contribute to multiple categories. Absence of a feature does not establish absence "
        "on the ground.", "",
        f"Snapshot replication time: {quality['extract_timestamp_utc']}. "
        f"SHA-256: `{quality['sha256']}`. A separate validation pass re-read the layers and "
        "confirmed checksum, row counts, category counts and geometry types.", "",
        "Validation run metadata (script version/revision and dependency versions): "
        f"`{json.dumps(validation.get('pipeline_metadata', {}), sort_keys=True)}`.", "",
        "## Counts and checks", "",
        "| Layer | Rows | Distinct OSM objects | Geometry types | Missing name | Hours present | Lifecycle tags | Duplicate flags | Invalid | Null/empty | Out of range |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, s in quality["layers"].items():
        v = validation["layers"][name]
        types = ", ".join(f"{k} {n}" for k, n in sorted(s["geometry_types"].items())) or "none"
        lines.append(f"| {name} | {s['features']} | {v['distinct_osm_objects']} | {types} | "
                     f"{s['missing_name']} | {s['features'] - s['missing_opening_hours']} | "
                     f"{s['with_lifecycle']} | {s['possible_duplicate_flags']} | {s['invalid']} | "
                     f"{s['empty_or_null']} | {s['out_of_range']} |")
    lines += [
        "", "Coordinates are EPSG:4326 longitude/latitude. Range checks test global valid "
        "longitude/latitude bounds. Duplicate flags use representative points in EPSG:32629 "
        "and a 20 m same-name or 5 m cross-primitive heuristic. Flags count rows, not pairs. "
        "No records were merged. Lifecycle checks cover explicit lifecycle keys on selected "
        "objects only. Missing hours or lifecycle tags cannot establish operating status.", "",
        "## Missing attributes", "",
        "Counts below are missing or empty values, including keys that may be inapplicable "
        "to a category.", "",
    ]
    for name, v in validation["layers"].items():
        fields = ", ".join(f"`{k}` {n}" for k, n in v["missing_attribute"].items())
        lines.append(f"- **{name}** — {fields}")
    lines += ["", "## Geographic distribution", "",
              "Occupied 0.05° grid cells use each feature's representative point. Cells can "
              "extend beyond the envelope for large intersecting features. Sparse or empty "
              "cells may reflect water, land use, mapping effort or extraction scope. "
              "These observations do not prove coverage gaps on the ground.", "",
              "| Layer | Occupied cells | Most populated cells (west, south → rows) |",
              "| --- | ---: | --- |"]
    for name, s in quality["layers"].items():
        cells = s["grid_cells_0.05deg"]
        top = sorted(cells.items(), key=lambda item: (-item[1], item[0]))[:3]
        lines.append(f"| {name} | {len(cells)} | " +
                     "; ".join(f"`{k}` → {n}" for k, n in top) + " |")
    lines += ["", "## Category counts", "",
              "Counts are selection rows. Review classes remain separate from cafés.", ""]
    for name, s in quality["layers"].items():
        lines += [f"### {name}", "", "| Category | Rows |", "| --- | ---: |"]
        for category, count in sorted(s["categories"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"| `{category.replace('|', '/')} ` | {count} |".replace(" `", "`"))
        lines.append("")
    lines += [
        "## Limitations", "",
        "The envelope has no verified administrative status. OSM mapping is uneven and "
        "may contain stale or overlapping representations. Public transport platforms and "
        "stop positions are different objects and may refer to one stop. Road proximity "
        "does not establish pedestrian access. Shop and office tags do not establish "
        "employment or commercial activity. No analytical scores were computed.", "",
        f"Extraction diagnostics: `{json.dumps(quality['geometry_errors'], sort_keys=True)}`. "
        "Unassembled local relations retain their tags and members with null geometry. "
        "See the boundary member check and acquisition report for the authority limitation.", "",
    ]
    safe_write_text(output, "\n".join(lines), overwrite=args.overwrite)
    print("Quality report written:", output.relative_to(ROOT))


if __name__ == "__main__":
    main()
