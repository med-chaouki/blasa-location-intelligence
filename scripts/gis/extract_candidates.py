"""Extract provisional Casablanca-area OSM candidates from the pinned PBF.

Run from any directory with the dependencies in requirements.txt installed.
Outputs are GeoJSONL in EPSG:4326. The envelope is not an administrative boundary.
"""

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import osmium
from pyproj import Transformer
from shapely import STRtree, box, from_wkb
from shapely.geometry import Point, Polygon, mapping

from output_safety import create_run_dir, run_metadata, safe_write_text, write_run_manifest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/data/source-manifest.json"
OUTPUT = ROOT / "data/processed/casablanca-provisional"
BBOX = (-7.80, 33.48, -7.45, 33.70)
ENVELOPE = box(*BBOX)
LAYERS = ("cafes", "roads", "transport", "education", "offices-commercial",
          "cafe-review", "boundaries")
ROAD = {"motorway", "trunk", "primary", "secondary", "tertiary",
        "unclassified", "residential", "service", "living_street", "pedestrian",
        "footway", "path", "steps", "track", "cycleway", "crossing"}
LIFECYCLE = ("disused", "abandoned", "construction", "proposed", "demolished",
             "was", "opening_date", "end_date", "operational_status")


def classify(tags):
    """Return independent layer/category pairs. Review classes never become cafés."""
    a, h, p = tags.get("amenity"), tags.get("highway"), tags.get("public_transport")
    result = []
    if a == "cafe":
        result.append(("cafes", "amenity=cafe"))
    if a in {"restaurant", "fast_food", "bar", "pub"}:
        result.append(("cafe-review", "amenity=" + a))
    if tags.get("shop") in {"coffee", "bakery"}:
        result.append(("cafe-review", "shop=" + tags["shop"]))
    if tags.get("cafe") == "yes" and a != "cafe":
        result.append(("cafe-review", "cafe=yes"))
    if h in ROAD or tags.get("footway") in {"sidewalk", "crossing"}:
        result.append(("roads", "highway=" + h if h else "footway=" + tags["footway"]))
    if (h == "bus_stop" or a in {"bus_station", "ferry_terminal"}
        or tags.get("railway") in {"station", "halt", "tram_stop", "subway_entrance"}
        or p in {"platform", "stop_position", "station", "stop_area"}):
        result.append(("transport", ("public_transport=" + p) if p else
                       ("highway=" + h if h == "bus_stop" else
                        "railway=" + tags["railway"] if "railway" in tags else "amenity=" + a)))
    if a in {"school", "college", "university", "kindergarten", "language_school",
             "music_school", "driving_school"}:
        result.append(("education", "amenity=" + a))
    if tags.get("office") and tags["office"] != "no":
        result.append(("offices-commercial", "office=" + tags["office"]))
    if tags.get("landuse") in {"commercial", "retail"}:
        result.append(("offices-commercial", "landuse=" + tags["landuse"]))
    if tags.get("shop") and tags["shop"] != "no":
        result.append(("offices-commercial", "shop=" + tags["shop"]))
    if tags.get("boundary") == "administrative":
        result.append(("boundaries", "admin_level=" + tags.get("admin_level", "unknown")))
    return result


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def has_lifecycle(tags):
    return any(k in LIFECYCLE or k.split(":")[0] in LIFECYCLE for k in tags)


def valid_range(geom):
    if geom is None or geom.is_empty:
        return False
    x1, y1, x2, y2 = geom.bounds
    return (all(math.isfinite(n) for n in (x1, y1, x2, y2))
            and -180 <= x1 <= x2 <= 180 and -90 <= y1 <= y2 <= 90)


class Extractor:
    def __init__(self, manifest):
        self.manifest = manifest
        self.factory = osmium.geom.WKBFactory()
        self.records = []
        self.relations = {}
        self.assembled = set()
        self.local_areas = {}
        self.errors = Counter()
        self.seen = Counter()

    def add(self, typ, ident, tags, geom, members=None):
        classes = classify(tags)
        if not classes:
            return
        if geom is not None and (not valid_range(geom) or not geom.intersects(ENVELOPE)):
            return
        for layer, category in classes:
            self.records.append({
                "layer": layer, "category": category, "type": typ, "id": int(ident),
                "tags": tags, "geom": geom, "members": members,
                "possible_duplicate": False,
            })

    def node(self, node):
        self.seen["node"] += 1
        tags = dict(node.tags)
        if not classify(tags):
            return
        try:
            if node.location.valid():
                self.add("node", node.id, tags, Point(node.location.lon, node.location.lat))
        except (ValueError, RuntimeError):
            self.errors["node_geometry"] += 1

    def way(self, way):
        self.seen["way"] += 1
        tags = dict(way.tags)
        if not classify(tags):
            return
        try:
            area = (way.is_closed() and tags.get("area") != "no"
                    and (tags.get("area") == "yes" or
                         (not tags.get("highway") and any(
                             k in tags for k in ("amenity", "shop", "office", "landuse",
                                                 "boundary", "public_transport", "railway")))))
            geom = from_wkb(self.factory.create_linestring(way))
            if area:
                geom = Polygon(geom.coords)
            self.add("way", way.id, tags, geom)
        except (ValueError, RuntimeError, TypeError):
            self.errors["way_geometry"] += 1

    def relation(self, relation):
        self.seen["relation"] += 1
        tags = dict(relation.tags)
        if classify(tags):
            members = [{"type": m.type, "ref": int(m.ref), "role": m.role}
                       for m in relation.members]
            self.relations[int(relation.id)] = (tags, members)

    def area(self, area):
        if area.from_way():
            return
        ident = int(area.orig_id())
        if not classify(dict(area.tags)):
            return
        try:
            geom = from_wkb(self.factory.create_multipolygon(area))
            self.assembled.add(ident)
            if valid_range(geom) and geom.intersects(ENVELOPE):
                self.local_areas[ident] = geom
        except (ValueError, RuntimeError, TypeError):
            self.errors["relation_geometry"] += 1

    def finish_relations(self):
        # The area buffer may precede the original relation in large files.
        for ident, geom in self.local_areas.items():
            if ident in self.relations:
                tags, members = self.relations[ident]
                self.add("relation", ident, tags, geom, members)
        # Non-area relations have no intrinsic geometry. Only emit if a member
        # already has an extracted geometry in the envelope.
        local = {(r["type"], r["id"]) for r in self.records}
        for ident, (tags, members) in self.relations.items():
            if ident in self.assembled:
                continue
            if any(({"n": "node", "w": "way", "r": "relation"}.get(m["type"]),
                    m["ref"]) in local for m in members):
                self.add("relation", ident, tags, None, members)
                self.errors["unassembled_local_relation"] += 1


def flag_duplicates(records):
    """Flag nearby same-name or point/area candidates for review without merging."""
    project = Transformer.from_crs(4326, 32629, always_xy=True)
    groups = defaultdict(list)
    for r in records:
        if (r["layer"] in {"cafes", "cafe-review", "transport", "education",
                           "offices-commercial"} and r["geom"] is not None
                and r["geom"].is_valid and not r["geom"].is_empty):
            groups[r["layer"]].append(r)
    for rows in groups.values():
        points = [Point(*project.transform(*r["geom"].representative_point().coords[0]))
                  for r in rows]
        tree = STRtree(points)
        for i, point in enumerate(points):
            for j in tree.query(point, predicate="dwithin", distance=20):
                j = int(j)
                if j <= i or (rows[i]["type"], rows[i]["id"]) == (rows[j]["type"], rows[j]["id"]):
                    continue
                a, b = rows[i], rows[j]
                name_a = " ".join(a["tags"].get("name", "").casefold().split())
                name_b = " ".join(b["tags"].get("name", "").casefold().split())
                if ((name_a and name_a == name_b) or
                    (point.distance(points[j]) <= 5 and a["type"] != b["type"])):
                    a["possible_duplicate"] = b["possible_duplicate"] = True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        help="New output directory under data/processed (must not already exist).",
    )
    args = parser.parse_args(argv)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = ROOT / manifest["path"]
    if file_hash(raw) != manifest["sha256"]:
        raise SystemExit("Snapshot checksum does not match the manifest.")
    with osmium.io.Reader(str(raw)) as reader:
        header = reader.header()
        timestamp = header.get("osmosis_replication_timestamp") or None
    handler = Extractor(manifest)
    keys = ("amenity", "highway", "public_transport", "railway", "footway",
            "shop", "cafe", "office", "landuse", "boundary")
    processor = (osmium.FileProcessor(str(raw)).with_locations().with_areas()
                 .with_filter(osmium.filter.KeyFilter(*keys)))
    for obj in processor:
        if isinstance(obj, osmium.osm.Node):
            handler.node(obj)
        elif isinstance(obj, osmium.osm.Way):
            handler.way(obj)
        elif isinstance(obj, osmium.osm.Relation):
            handler.relation(obj)
        elif isinstance(obj, osmium.osm.Area):
            handler.area(obj)
    handler.finish_relations()
    flag_duplicates(handler.records)
    output_dir = create_run_dir(
        ROOT / "data/processed", "osm-extract", manifest["sha256"], args.output_dir
    )
    metadata = run_metadata(manifest["sha256"], Path(__file__).name)
    write_run_manifest(output_dir, metadata)
    summary = {"scope": "provisional envelope, not an administrative boundary",
               "bbox_wgs84": BBOX, "crs": "EPSG:4326", "sha256": manifest["sha256"],
               "pipeline_metadata": metadata,
               "extract_timestamp_utc": timestamp, "filtered_objects_seen": dict(handler.seen),
               "geometry_errors": dict(handler.errors), "layers": {}}
    for layer in LAYERS:
        rows = [r for r in handler.records if r["layer"] == layer]
        stats = {"features": len(rows), "geometry_types": Counter(), "categories": Counter(),
                 "missing_name": 0, "missing_opening_hours": 0, "with_lifecycle": 0,
                 "possible_duplicate_flags": 0, "invalid": 0, "empty_or_null": 0,
                 "out_of_range": 0, "grid_cells_0.05deg": Counter()}
        with (output_dir / (layer + ".geojsonl")).open("x", encoding="utf-8") as output:
            for r in rows:
                geom, tags = r["geom"], r["tags"]
                stats["geometry_types"][geom.geom_type if geom is not None else "null"] += 1
                stats["categories"][r["category"]] += 1
                stats["missing_name"] += not bool(tags.get("name"))
                stats["missing_opening_hours"] += not bool(tags.get("opening_hours"))
                stats["with_lifecycle"] += has_lifecycle(tags)
                stats["possible_duplicate_flags"] += r["possible_duplicate"]
                stats["empty_or_null"] += geom is None or geom.is_empty
                stats["invalid"] += geom is not None and not geom.is_valid
                stats["out_of_range"] += geom is not None and not valid_range(geom)
                if geom is not None and not geom.is_empty:
                    p = geom.representative_point()
                    cell = f"{math.floor(p.x / .05) * .05:.2f},{math.floor(p.y / .05) * .05:.2f}"
                    stats["grid_cells_0.05deg"][cell] += 1
                props = {"osm_type": r["type"], "osm_id": r["id"], "tags": tags,
                         "category": r["category"], "possible_duplicate": r["possible_duplicate"],
                         "source_sha256": manifest["sha256"], "source": "OpenStreetMap via Geofabrik",
                         "snapshot_timestamp_utc": timestamp, "members": r["members"]}
                feature = {"type": "Feature", "geometry": mapping(geom) if geom is not None else None,
                           "properties": props}
                output.write(json.dumps(feature, ensure_ascii=False, allow_nan=False) + "\n")
        summary["layers"][layer] = stats
    safe_write_text(
        output_dir / "quality-summary.json",
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
    )
    print("Output directory:", output_dir.relative_to(ROOT))
    print(json.dumps({k: v["features"] for k, v in summary["layers"].items()}, indent=2))
    print("Extract timestamp:", timestamp)
    print("Geometry errors:", dict(handler.errors))


if __name__ == "__main__":
    main()
