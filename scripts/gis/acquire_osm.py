"""Acquire the single approved Geofabrik snapshot without replacing an existing one."""

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import osmium
from output_safety import run_metadata

ROOT = Path(__file__).resolve().parents[2]
URL = "https://download.geofabrik.de/africa/morocco/morocco-latest.osm.pbf"
RAW = ROOT / "data/raw/osm/morocco.osm.pbf"
MANIFEST = ROOT / "docs/data/source-manifest.json"


def restore():
    """Restore only the recorded snapshot, verifying size and digest first."""
    if RAW.exists():
        raise SystemExit("Snapshot already exists. Verify its manifest before reuse.")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["path"] != RAW.relative_to(ROOT).as_posix():
        raise SystemExit("Unexpected snapshot path.")
    url = manifest["resolved_url"]
    if not url.startswith("https://download.geofabrik.de/africa/morocco/"):
        raise SystemExit("Unexpected snapshot URL.")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    partial = RAW.with_suffix(".pbf.part")
    digest, size = hashlib.sha256(), 0
    with urlopen(Request(url, headers={"User-Agent": "BLASA-GIS-research/1.0"}), timeout=90) as source, partial.open("xb") as output:
        while chunk := source.read(1024 * 1024):
            output.write(chunk)
            digest.update(chunk)
            size += len(chunk)
    if size != manifest["bytes"] or digest.hexdigest() != manifest["sha256"]:
        raise SystemExit("Restored file does not match the manifest. Partial file retained.")
    with osmium.io.Reader(osmium.io.File(str(partial), "pbf")) as reader:
        if reader.header().get("osmosis_replication_timestamp") != manifest["extract_timestamp_utc"]:
            raise SystemExit("Restored timestamp does not match the manifest.")
    os.replace(partial, RAW)
    RAW.chmod(0o444)
    print(f"Restored verified snapshot: {size} bytes; SHA-256 {digest.hexdigest()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore", action="store_true", help="Restore the pinned snapshot from its manifest")
    args = parser.parse_args()
    if args.restore:
        restore()
        return
    if RAW.exists():
        raise SystemExit("Snapshot already exists. Verify its manifest before reuse.")
    if MANIFEST.exists():
        raise SystemExit("Manifest already exists. Review it before acquiring a snapshot.")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    partial = RAW.with_suffix(".pbf.part")
    if partial.exists():
        raise SystemExit("A partial download exists. Review it before retrying.")
    digest = hashlib.sha256()
    size = 0
    request = Request(URL, headers={"User-Agent": "BLASA-GIS-research/1.0"})
    try:
        with urlopen(request, timeout=90) as response, partial.open("xb") as output:
            length = response.headers.get("Content-Length")
            modified = response.headers.get("Last-Modified")
            etag = response.headers.get("ETag")
            final_url = response.geturl()
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        if length and size != int(length):
            raise ValueError("Content length mismatch")
        with partial.open("rb") as source:
            header = source.read(32)
        if b"OSMHeader" not in header:
            raise ValueError("File does not start with an OSM PBF header")
        os.replace(partial, RAW)
    except Exception:
        # Keep the partial file for inspection and prevent an accidental repeat.
        raise
    with osmium.io.Reader(str(RAW)) as reader:
        timestamp = reader.header().get("osmosis_replication_timestamp") or None
    manifest = {
        "source": "Geofabrik Morocco OpenStreetMap extract",
        "source_url": URL,
        "resolved_url": final_url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_last_modified": modified,
        "http_etag": etag,
        "extract_timestamp_utc": timestamp,
        "path": RAW.relative_to(ROOT).as_posix(),
        "bytes": size,
        "sha256": digest.hexdigest(),
        "license": "ODbL-1.0",
        "attribution": "© OpenStreetMap contributors",
        "license_url": "https://www.openstreetmap.org/copyright",
        "scope": "Morocco source snapshot; no official Casablanca boundary applied",
        "pipeline_metadata": run_metadata(digest.hexdigest(), Path(__file__).name,
                                           packages=("osmium",)),
    }
    with MANIFEST.open("x", encoding="utf-8") as output:
        json.dump(manifest, output, indent=2, ensure_ascii=False)
        output.write("\n")
    RAW.chmod(0o444)
    print(f"Snapshot saved: {size} bytes; SHA-256 {digest.hexdigest()}")


if __name__ == "__main__":
    main()
