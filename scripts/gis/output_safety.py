"""Write-once helpers for reproducible GIS run outputs."""

from __future__ import annotations

import json
import hashlib
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

SCRIPT_VERSION = "2.5.0"
ROOT = Path(__file__).resolve().parents[2]
PROCESSED = (ROOT / "data/processed").resolve()


def utc_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _inside_processed(path: Path, processed_root: Path = PROCESSED) -> Path:
    processed_root = processed_root.resolve()
    resolved = path.expanduser().resolve()
    if not resolved.is_relative_to(processed_root):
        raise SystemExit(f"Output must stay under {processed_root}")
    return resolved


def create_run_dir(parent: Path, prefix: str, source_sha256: str,
                   explicit: str | None = None,
                   processed_root: Path = PROCESSED) -> Path:
    """Create a new output directory; never reuse an existing run directory."""
    if explicit:
        path = _inside_processed(Path(explicit), processed_root)
    else:
        base = _inside_processed(parent, processed_root) / "runs"
        stamp = utc_run_id()
        path = base / f"{prefix}-{stamp}-{source_sha256[:12]}"
        suffix = 1
        while path.exists():
            path = base / f"{prefix}-{stamp}-{source_sha256[:12]}-{suffix}"
            suffix += 1
    try:
        path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise SystemExit(f"Refusing to reuse existing run directory: {path}") from exc
    return path


def safe_write_text(path: Path, content: str, *, overwrite: bool = False,
                    encoding: str = "utf-8") -> None:
    """Write without clobbering; failed writes do not leave partial files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        if overwrite:
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
            )
            temporary_path = Path(temporary_name)
            with os.fdopen(descriptor, "w", encoding=encoding, newline="") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_path, path)
            temporary_path = None
            return

        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        try:
            with os.fdopen(descriptor, "w", encoding=encoding, newline="") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            path.unlink(missing_ok=True)
            raise
    except FileExistsError as exc:
        raise SystemExit(
            f"Refusing to overwrite existing output: {path}. "
            "Choose a new output path or pass --overwrite explicitly."
        ) from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def validate_repo_path(path: Path, root: Path = ROOT) -> Path:
    """Resolve an output target and reject paths outside the repository."""
    root = root.resolve()
    resolved = path.expanduser().resolve()
    if resolved == root or not resolved.is_relative_to(root):
        raise SystemExit(f"Output path must be inside the repository: {resolved}")
    if resolved.exists() and resolved.is_dir():
        raise SystemExit(f"Output path is a directory: {resolved}")
    return resolved


def input_file_records(paths: list[Path], root: Path = ROOT) -> list[dict[str, str]]:
    """Hash exact input files and store paths relative to the repository root."""
    root = root.resolve()
    records = []
    for path in paths:
        resolved = path.resolve()
        try:
            relative = resolved.relative_to(root).as_posix()
        except ValueError as exc:
            raise SystemExit(f"Input path must be inside the repository: {resolved}") from exc
        digest = hashlib.sha256()
        with resolved.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        records.append({"path": relative, "sha256": digest.hexdigest()})
    return records


def _git_metadata(script_name: str) -> dict[str, str | bool | None]:
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", "scripts/gis", script_name],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout
        return {"git_revision": revision, "gis_worktree_clean": not bool(status.strip())}
    except (OSError, subprocess.CalledProcessError):
        return {"git_revision": None, "gis_worktree_clean": None}


def run_metadata(source_sha256: str, script_name: str,
                 packages: tuple[str, ...] = ("osmium", "shapely", "pyproj"),
                 *, parameters: dict | None = None,
                 input_files: list[dict[str, str]] | None = None) -> dict:
    versions = {}
    for package in packages:
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    return {
        "pipeline_version": SCRIPT_VERSION,
        "script": script_name,
        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_pbf_sha256": source_sha256,
        "parameters": parameters or {},
        "input_files": input_files or [],
        "dependency_versions": versions,
        **_git_metadata(script_name),
    }


def write_run_manifest(output_dir: Path, metadata: dict) -> None:
    safe_write_text(
        output_dir / "run-manifest.json",
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
    )
