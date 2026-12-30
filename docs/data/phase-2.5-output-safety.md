# Phase 2.5 — GIS output safety

## Policy

GIS runs must not silently replace an existing source, derived layer, review artifact or report. Normal processing now creates a new run directory under `data/processed/runs/` with a UTC timestamp and source-checksum prefix. An explicitly supplied output directory must not already exist and must remain under `data/processed/`. Output files are opened in exclusive-create mode. Report writers create timestamped filenames by default; replacing a canonical report requires an explicit `--overwrite` option.

Each extraction, validation, boundary inspection and review run writes `run-manifest.json` containing:

- pipeline version and script name;
- UTC processing timestamp;
- source PBF SHA-256;
- Python package versions where installed;
- Git revision and whether the GIS script worktree was clean when recorded.
- processing parameters and, for validation and boundary inspection, every exact input layer path relative to the repository root with its SHA-256.

For a dirty worktree, the Git revision alone does not identify the exact script contents. The manifest records `gis_worktree_clean: false`; retain the changed script files with the run record if exact replay is needed.

Layer validation, boundary inspection and Phase 2.3 boundary validation hash the exact input layer files before reading and re-hash them before writing the run output. If an input changes during processing, the run stops before creating its report directory. The Phase 2.2 review summary likewise stores input-layer hashes. CRS parameters are recorded as processing assumptions; coordinate-range checks do not independently prove a source file’s CRS.

`write_quality_report.py` resolves its output path before reading or writing and rejects paths outside the repository. Report writes use a temporary file and an atomic replacement when overwrite is explicitly requested; default creation is exclusive. A failed write cleans up its own partial output.

## Script behavior

| Script                           | Input behavior                                                                                                                              | Output behavior                                                                                                                                          |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `acquire_osm.py`                 | Refuses if the PBF or manifest already exists. Restore uses the manifest’s dated URL and verifies size, checksum and replication timestamp. | Write-once raw snapshot and manifest. A newly acquired manifest records pipeline metadata; existing manifest/source files are not retroactively changed. |
| `extract_candidates.py`          | Verifies the raw PBF checksum.                                                                                                              | New timestamped run directory; never writes to the old `casablanca-provisional` directory by default.                                                    |
| `validate_layers.py`             | Reads the selected extraction directory.                                                                                                    | New timestamped run directory containing validation summary and run manifest.                                                                            |
| `inspect_boundaries.py`          | Reads a selected extraction directory and verifies PBF and per-feature provenance.                                                          | New timestamped run directory containing boundary validation reports.                                                                                    |
| `review_quality.py`              | Hashes inputs before and after review.                                                                                                      | New timestamped run directory; CSV and JSON files are exclusively created.                                                                               |
| `validate_boundaries_phase23.py` | Verifies PBF and boundary-layer provenance/OSM identities.                                                                                  | New timestamped run directory; original Phase 2.3 review JSON is left untouched.                                                                         |
| `write_quality_report.py`        | Reads a selected quality summary and validation summary.                                                                                    | Creates a timestamped report; explicit output paths do not replace existing files without `--overwrite`.                                                 |
| `write_phase22_reports.py`       | Reads a selected review run.                                                                                                                | Creates timestamped report names and links to that run’s actual directory. Canonical Phase 2.2 filenames are replaced only with explicit `--overwrite`.  |

## Suggested rerun sequence

Run from the repository root. Do not point any output option at an existing reviewed directory.

```powershell
.venv\Scripts\python.exe scripts\gis\extract_candidates.py
.venv\Scripts\python.exe scripts\gis\validate_layers.py --input-dir data\processed\runs\<extract-run>
.venv\Scripts\python.exe scripts\gis\inspect_boundaries.py --input-dir data\processed\runs\<extract-run>
.venv\Scripts\python.exe scripts\gis\review_quality.py --input-dir data\processed\runs\<extract-run>
```

Each command prints its new output directory. Use that printed path as the next command’s `--input-dir` or `--review-dir`. The validation and boundary-inspection outputs are separate runs; the quality report accepts a validation summary explicitly:

```powershell
.venv\Scripts\python.exe scripts\gis\write_quality_report.py `
  --quality-dir data\processed\runs\<extract-run> `
  --validation-summary data\processed\runs\<validation-run>\validation-summary.json

.venv\Scripts\python.exe scripts\gis\write_phase22_reports.py `
  --review-dir data\processed\runs\<review-run>
```

`validate_boundaries_phase23.py` reads the preserved Phase 2.1 boundary layer and writes a new run under `data/processed/runs/`. No command in this procedure is required to update the existing reviewed source or QA artifacts.

## Preserved artifacts and limits

The existing PBF, seven Phase 2.1 GeoJSONL layers, quality summaries, Phase 2.2 review CSV/JSON files, Phase 2.3 boundary JSON and documentation were not regenerated by this remediation. A failed run can leave an incomplete, uniquely named run directory; inspect and retain it as a failed run rather than reusing or silently replacing it. This approach protects previous outputs but does not make a local file immutable against an administrator or filesystem-level changes. Verify checksums when moving or archiving outputs.
