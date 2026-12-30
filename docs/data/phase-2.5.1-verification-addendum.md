# Phase 2.5.1 — Verification gap closure addendum

This addendum records the targeted fixes after the independent Phase 2.5 review. Historical reports and reviewed source outputs were not regenerated.

## Findings addressed

- `write_quality_report.py` resolves the candidate output before reading inputs or writing. `validate_repo_path()` rejects targets outside the repository and rejects a directory target. There is no external-output option. A refused path creates no file.
- `safe_write_text()` uses exclusive creation by default. Explicit overwrite writes to a same-directory temporary file and atomically replaces the target after a complete write. A failed new write removes only the file it created; a failed overwrite leaves the prior file intact.
- Validation, boundary-inspection and Phase 2.3 boundary-validation run manifests now include each exact input-layer path relative to the repository and its SHA-256, along with source PBF checksum, processing parameters, timestamp, script/version metadata, Git revision/worktree status and dependency versions. Input layer files are re-hashed after processing before reports are written.
- The Phase 2.2 report generator now rewrites both its markdown links and the summary sentence to reference the selected review run. It continues to emit timestamped report names by default. Historical reports were not regenerated.

## Tests and checks

The GIS suite now contains 26 tests. The new filesystem tests use temporary directories and real file operations to check existing-file preservation, normal explicit overwrite, failure-safe overwrite, existing run-directory refusal, new run-directory creation, repository path validation before file creation, the report CLI rejecting an outside path before reading inputs, and independently calculated hashes in a persisted run manifest.

Final GIS test run: **26 passed**. Script `--help` checks succeeded for the changed CLI writers. Prettier check passed for the updated Phase 2.5 documents. `git diff --check` reported no whitespace errors; Git emitted its existing LF-to-CRLF normalization warnings for changed files.

## Data integrity and boundaries

- The PBF SHA-256 still matches `source-manifest.json`.
- Each of the seven processed GeoJSONL layer hashes still matches the corresponding input hash in the preserved Phase 2.2 `review-summary.json`.
- The GIS writers and report generators were not run against existing reviewed outputs. Tests used isolated temporary fixtures and were cleaned up by the test runner.
- No environment file was read, no secret was added, and no database connection, SQL, migration or ingestion occurred.

These checks establish that the PBF and seven source-layer files match their recorded reference hashes. The older review CSV/JSON files do not have a complete pre-Phase-2.5 checksum manifest, so their historical integrity cannot be re-established cryptographically from that baseline; no writer was run against them in these verification steps.

## Inaccessible temporary paths

Git previously reported permission-denied warnings for these paths, all direct children of the repository root:

- `tmpajde6h3a`
- `tmpi4kur_c3`
- `tmpnd6lrg4k`

`Get-Item` can see each directory entry, but listing contents and reading ACL/owner information failed with access-denied errors. They were not deleted, renamed, permission-modified or staged. Git status continues to warn that it cannot open them; the branch and other status entries are still reported. Their contents and owner remain unverified, and they may affect commands that recursively enumerate the working tree.

## Remaining limits and disposition

The local GIS checks interpret GeoJSON as EPSG:4326 and check coordinate ranges; they cannot prove the publisher’s original CRS. PostgreSQL/PostGIS syntax and behavior remain untested because database connection and SQL execution are outside this phase. The Casablanca boundary remains provisional.

**Phase 2.5.1 result: READY WITH CONDITIONS.** The specified output-path, provenance and stale-reference gaps are addressed and tested. Before committing, resolve or explicitly exclude the three inaccessible directories without staging their contents. Phase 2.6 still requires separate approval, owner-credential rotation and isolated-branch reconfirmation.
