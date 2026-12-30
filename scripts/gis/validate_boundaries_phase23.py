"""Read-only area cross-check for provisional Casablanca boundary candidates.

Uses only the preserved Phase 2.1 extracted boundary layer and source manifest.
The report is written under quality-review and never replaces source data.
"""

import hashlib
import json
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import shape
from shapely import transform

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/data/source-manifest.json"
BOUNDARIES = ROOT / "data/processed/casablanca-provisional/boundaries.geojsonl"
OUTPUT = ROOT / "data/processed/quality-review/phase-2.3-boundary-validation.json"
HCP_ARRONDISSEMENT_PREFECTURE_AREAS_KM2 = {
    4742849: ("Ain Chock", 39.34),
    4743065: ("Hay Hassani", 40.88),
    4742974: ("Ain Sebaa-Hay Mohammadi", 26.34),
    4742936: ("Al Fida-Mers Sultan", 7.44),
    4742799: ("Ben M'sick", 7.68),
    4743212: ("Casablanca-Anfa", 37.34),
    4743032: ("Moulay Rachid", 18.8),
    4743044: ("Sidi Bernoussi", 38.28),
}
HCP_COMMUNE_AREA_KM2 = 216.10  # Sum of the eight HCP arrondissement-prefecture areas.
HCP_PREFECTURE_AREA_KM2 = 216.56
HCP_MECHOUAR_AREA_KM2 = 0.46
PROJECTED = Transformer.from_crs("EPSG:4326", "EPSG:32629", always_xy=True).transform


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_features(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def area_km2(feature: dict) -> float:
    if not feature.get("geometry"):
        raise ValueError(f"Missing geometry for {feature.get('properties', {}).get('osm_id')}")
    return transform(shape(feature["geometry"]), PROJECTED, interleaved=False).area / 1_000_000


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = ROOT / manifest["path"]
    actual_hash = sha256(raw)
    if actual_hash.lower() != manifest["sha256"].lower():
        raise ValueError("Raw PBF checksum does not match the Phase 2.1 manifest")

    features = read_features(BOUNDARIES)
    by_id = {
        int(str(f["properties"]["osm_id"]).split("/")[-1]): f
        for f in features
        if f.get("properties", {}).get("osm_type") == "relation"
    }
    rows = []
    for osm_id, (name, hcp_area) in HCP_ARRONDISSEMENT_PREFECTURE_AREAS_KM2.items():
        feature = by_id[osm_id]
        measured = area_km2(feature)
        tags = feature["properties"].get("tags", {})
        rows.append({
            "osm_relation_id": osm_id,
            "osm_name": tags.get("name:fr") or tags.get("name"),
            "hcp_name": name,
            "hcp_area_km2": hcp_area,
            "osm_area_epsg32629_km2": measured,
            "difference_km2": measured - hcp_area,
            "difference_percent_of_hcp": (measured - hcp_area) / hcp_area * 100,
        })

    commune = area_km2(by_id[4072985])
    prefecture = area_km2(by_id[2523504])
    mechouar = area_km2(by_id[4748610])
    report = {
        "purpose": "Area cross-check only; no geometry is certified or promoted as official.",
        "source_manifest_path": "docs/data/source-manifest.json",
        "raw_pbf_path": manifest["path"],
        "manifest_sha256": manifest["sha256"],
        "verified_sha256": actual_hash,
        "boundary_layer_path": "data/processed/casablanca-provisional/boundaries.geojsonl",
        "area_crs": "EPSG:32629",
        "official_reference": {
            "source": "HCP Casablanca-Settat, Territoire et population, RGPH 2024 / Agence Urbaine",
            "url": "https://www.hcp.ma/reg-casablanca/attachment/2921850/#page=8",
            "values_are_published_rounded_statistics_not_boundary_geometries": True,
            "commune_area_km2_as_sum_of_eight_arrondissement_prefectures": HCP_COMMUNE_AREA_KM2,
            "prefecture_area_km2": HCP_PREFECTURE_AREA_KM2,
            "mechouar_area_km2": HCP_MECHOUAR_AREA_KM2,
        },
        "osm_candidates": {
            "commune_relation_4072985_area_km2": commune,
            "commune_minus_hcp_sum_km2": commune - HCP_COMMUNE_AREA_KM2,
            "prefecture_relation_2523504_area_km2": prefecture,
            "prefecture_minus_hcp_km2": prefecture - HCP_PREFECTURE_AREA_KM2,
            "mechouar_relation_4748610_area_km2": mechouar,
            "arrondissement_prefecture_candidates": rows,
            "arrondissement_prefecture_hcp_sum_km2": sum(r["hcp_area_km2"] for r in rows),
            "arrondissement_prefecture_osm_sum_km2": sum(r["osm_area_epsg32629_km2"] for r in rows),
        },
        "limitations": [
            "Matching aggregate area does not validate location, shape, topology, or legal authority.",
            "Material per-unit differences can cancel in the aggregate.",
            "HCP values are rounded and no authoritative vector geometry was obtained.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    print(f"Verified PBF SHA-256: {actual_hash}")
    print(f"OSM commune vs HCP-summed area: {commune:.6f} vs {HCP_COMMUNE_AREA_KM2:.2f} km2")
    print(f"OSM prefecture vs HCP area: {prefecture:.6f} vs {HCP_PREFECTURE_AREA_KM2:.2f} km2")
    print("Per-unit values are in the review JSON; no source layer was changed.")


if __name__ == "__main__":
    main()
