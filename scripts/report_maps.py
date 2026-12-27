# /// script
# requires-python = ">=3.11"
# dependencies = ["pmtiles==3.8.2", "mapbox-vector-tile==2.3.0", "pillow==13.0.0"]
# ///
"""Embed offline maps in the HTML report. Resolve historical identities before rendering.

Only render --fetch-public may read public Protomaps ranges, and only for
rows explicitly marked public. Neither HTML nor search text is transmitted.
"""

from __future__ import annotations

import argparse
import base64
import csv
import gzip
import io
import json
import math
import re
import sys
import unicodedata
import urllib.request
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

if __package__:
    from . import research_common as common
else:
    import research_common as common

START = "<!-- offline map images -->"
END = "<!-- end offline map images -->"
CATALOG = "https://build-metadata.protomaps.dev/builds.json"
BUILDS = "https://build.protomaps.com/"
MAX_BLOCK = 8 * 1024 * 1024
W, H = 960, 620
D = 3  # supersampling factor


def key(s):
    return unicodedata.normalize("NFC", s).strip().casefold()


def settlements(path, names):
    """List matching GeoNames populated places. Never turn a name match into a pin."""
    hits = {key(n): [] for n in names}
    with zipfile.ZipFile(path) as country, country.open(path.stem.upper() + ".txt") as raw:
        for row in csv.reader(
            io.TextIOWrapper(raw, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            if len(row) < 12 or row[6] != "P":
                continue
            aliases = {key(a) for a in [row[1], row[2], *row[3].split(",")] if a}
            for n in hits.keys() & aliases:
                hits[n].append(
                    dict(
                        geoname=int(row[0]),
                        name=row[1],
                        admin1=row[10],
                        admin2=row[11],
                        lat=float(row[4]),
                        lon=float(row[5]),
                        code=row[7],
                    )
                )
    return hits


@dataclass
class Place:
    pos: tuple[float, float]  # longitude, latitude
    names: set[str]
    public: bool


class Events(HTMLParser):
    """Match the viewer's event rows, ignoring the old image slot and non-event data."""

    def __init__(self):
        super().__init__()
        self.points = {}
        self.people = set()
        self.row = self.parts = self.capture = None
        self.skipped = 0
        self.lang = "en"

    def handle_starttag(self, tag, items):
        attrs = dict(items)
        classes = (attrs.get("class") or "").split()
        if tag == "html":
            self.lang = (attrs.get("lang") or "en").split("-")[0].lower()
        if "person-card" in classes and attrs.get("id"):
            self.people.add(attrs["id"])
        if tag == "tr":
            self.row = attrs if attrs.get("id") and attrs.get("data-person") in self.people else None
            self.parts = self.capture = None
        if self.row and self.parts is None and "place" in classes:
            self.parts = []
            self.capture = tag

    def handle_data(self, text):
        if self.capture:
            self.parts.append(text)

    def handle_endtag(self, tag):
        if tag == self.capture:
            self.capture = None
        if tag != "tr" or not self.row:
            return
        attrs, self.row = self.row, None
        label = "".join(self.parts or []).strip()
        if not label:
            return
        values = [attrs.get(k) or "" for k in ("data-lon", "data-lat")]
        if all(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v) for v in values):
            lon, lat = map(float, values)
            if -180 <= lon <= 180 and -85.0511287 <= lat <= 85.0511287:
                pos = (lon, lat)
                point = self.points.setdefault(pos, Place(pos, set(), True))
                point.names.add(key(label))
                # Repeated coordinates may have different permissions. The stricter one wins.
                point.public &= attrs.get("data-map") == "public"
                return
        self.skipped += 1


def split_report(source):
    if source.count(START) != 1 or source.count(END) != 1 or source.index(END) < source.index(START):
        raise ValueError("Expected one offline map slot in the current HTML report template.")
    left, _, rest = source.partition(START)
    return left + START + "\n", END + rest.partition(END)[2]


def project(ll):
    lon, lat = ll
    return ((lon + 180) / 360, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2)


def closest(x):
    return (x + 0.5) % 1 - 0.5


def fit(points):
    """Use the shortest longitude arc, even across the international date line."""
    xs, ys = zip(*(project(ll) for ll in points))
    xs = sorted(xs)
    gap, i = max((x2 - x1, i) for i, (x1, x2) in enumerate(zip(xs, xs[1:] + [xs[0] + 1])))
    cx, cy = (xs[i] + (1 + gap) / 2) % 1, (min(ys) + max(ys)) / 2
    scale = min(W * 0.64 / max(1 - gap, 1e-8), H * 0.58 / max(max(ys) - min(ys), 1e-8), 2**11 * 512)
    zoom = max(0, min(11, round(math.log2(scale / 512))))
    return (cx, cy), zoom, scale / 2**zoom


def views(points, fetch_public):
    if len(points) > 1:
        # Even the extent of an overview may reveal a private location.
        yield "all", None, fit(points), fetch_public and all(p.public for p in points.values())
    for point in points.values():
        for scope, z, unit in (("local", 12, 576), ("area", 10, 534)):
            yield scope, point, (project(point.pos), z, unit), fetch_public and point.public


def read_limited(stream, limit=MAX_BLOCK):
    body = stream.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Map data exceeds the response limit.")
    return body


class PublicArchive:
    """Lazy access to the official v4 download. Only dated filenames and byte ranges go out."""

    def __init__(self):
        self.opener = urllib.request.build_opener(common.SameOriginRedirect())
        self.url = None
        self.reader = None

    def latest(self):
        with self.opener.open(CATALOG, timeout=12) as response:
            builds = json.loads(read_limited(response, 1024 * 1024))
        keys = [
            b["key"]
            for b in builds
            if isinstance(b, dict)
            and str(b.get("version", "")).startswith("4.")
            and re.fullmatch(r"[0-9]{8}\.pmtiles", str(b.get("key", "")))
        ]
        if not keys:
            raise ValueError("No compatible Protomaps v4 build.")
        return BUILDS + max(keys)

    def block(self, offset, length):
        if offset < 0 or not 0 < length <= MAX_BLOCK:
            raise ValueError("Invalid archive range.")
        span = f"{offset}-{offset + length - 1}"
        request = urllib.request.Request(
            self.url, headers={"Range": "bytes=" + span, "Accept-Encoding": "identity"}
        )
        with self.opener.open(request, timeout=15) as response:
            content_range = response.headers.get("Content-Range", "")
            if response.status != 206 or not content_range.startswith(f"bytes {span}/"):
                raise ValueError("The source did not return the requested byte range.")
            data = read_limited(response, length)
            if len(data) != length:
                raise ValueError("Incomplete map data.")
            return data

    def get(self, z, x, y):
        from pmtiles.reader import Reader

        if self.reader is None:
            self.url = self.latest()
            # Cache directory blocks and shared tiles in memory for this report only.
            self.reader = Reader(lru_cache(maxsize=128)(self.block))
        return self.reader.get(z, x, y)


def decode_tile(raw):
    from mapbox_vector_tile import decode

    if len(raw) > MAX_BLOCK:
        raise ValueError("Tile too large.")
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw = read_limited(stream)
    return decode(raw, default_options={"y_coord_down": True})


class Tiles:
    """Prefer local PMTiles. A failed provider never blocks other local views."""

    def __init__(self, directory):
        self.readers = []
        self.remote = None
        self.warnings = set()
        self.tile = lru_cache(maxsize=16)(self._tile)
        if directory.is_dir():
            from pmtiles.reader import MmapSource, Reader

            for path in sorted(directory.glob("*.pmtiles")):
                if not path.is_file() or path.is_symlink():
                    continue
                try:
                    with path.open("rb") as f:
                        self.readers.append(Reader(MmapSource(f)))
                except (OSError, ValueError):
                    self.warnings.add("Could not read a local map extract.")

    def _tile(self, z, x, y, public):
        for reader in self.readers[:]:
            try:
                raw = reader.get(z, x, y)
                if raw:
                    return decode_tile(raw)
            except Exception as exc:  # corrupt archive, vector or compression data
                self.readers.remove(reader)
                self.warnings.add(f"Ignored an invalid map extract ({type(exc).__name__}).")
        if public and self.remote is not False:
            try:
                if self.remote is None:
                    self.remote = PublicArchive()
                raw = self.remote.get(z, x, y)
                if raw:
                    return decode_tile(raw)
            except Exception as exc:
                self.remote = False
                self.warnings.add(f"Public map download stopped ({type(exc).__name__}).")
        return None


def fetch_layers(tiles, camera, public):
    (cx, cy), z, unit = camera
    size = 2**z
    layers = defaultdict(list)
    left, top = cx * size - W / (2 * unit), cy * size - H / (2 * unit)
    for i in range(math.floor(left), math.ceil(left + W / unit)):
        for j in range(math.floor(top), math.ceil(top + H / unit)):
            if not 0 <= j < size:
                return None
            tile = tiles.tile(z, i % size, j, public)
            if tile is None:
                return None
            for name in ("earth", "landcover", "landuse", "water", "roads", "places", "boundaries"):
                if name not in tile:
                    continue
                mul = unit / tile[name]["extent"]
                for feature in tile[name]["features"]:
                    geom = feature["geometry"]
                    if not geom:
                        continue
                    g = geom["type"]
                    coords = geom["coordinates"]
                    prop = feature["properties"]
                    dx, dy = (i - left) * unit, (j - top) * unit
                    for part in coords if g.startswith("Multi") else [coords]:
                        layers[name].append((prop, g.removeprefix("Multi"), part, dx, dy, mul))
    return layers


def pixels(pt, x, y, m):
    return (round((x + pt[0] * m) * D), round((y + pt[1] * m) * D))


GREENS = {
    "wood": "#b3d3b6",
    "forest": "#b9d8bd",
    "garden": "#cee3c8",
    "park": "#bddbbd",
    "allotments": "#d0e0b8",
    "farmland": "#e7e9d8",
    "orchard": "#c3d9b5",
    "pitch": "#b4d8bc",
    "grass": "#dce8c9",
    "scrub": "#ccdfc0",
    "grassland": "#d8e6c6",
    "cemetery": "#c5d6be",
    "residential": "#e6e1d7",
    "industrial": "#d9d7d4",
    "university": "#e3dbcf",
    "commercial": "#e1dcd3",
    "military": "#e4dfd4",
    "hospital": "#e8d9d6",
    "quarry": "#dfdcd7",
    "school": "#ebe3d6",
}
OCEAN, LAND = "#a7d6e7", "#f2f1e8"


def base(layers, z):
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (W * D, H * D), OCEAN)
    draw = ImageDraw.Draw(im)
    # Respect holes in coastlines and land-use polygons before drawing roads.
    for layer in ("earth", "landcover", "landuse", "water"):
        for p, g, part, x, y, m in layers[layer]:
            kind = p.get("kind")
            color = {"earth": LAND, "water": OCEAN}.get(layer, GREENS.get(kind))
            if not color or not part:
                continue
            if g == "LineString" and layer == "water":
                draw.line(
                    [pixels(q, x, y, m) for q in part],
                    fill="#8ac4db",
                    width=D * (2 if kind == "river" else 1),
                )
            if g != "Polygon":
                continue
            points = [pixels(q, x, y, m) for q in part[0]]
            if len(points) < 3:
                continue
            if len(part) == 1:
                draw.polygon(points, fill=color)
            else:
                x0, y0, x1, y1 = draw_bounds(points, im.size)
                if x0 >= x1 or y0 >= y1:
                    continue
                mask = Image.new("1", (x1 - x0, y1 - y0))
                md = ImageDraw.Draw(mask)
                for k, ring in enumerate(part):
                    if len(ring) > 2:
                        md.polygon([pixels(q, x - x0 / D, y - y0 / D, m) for q in ring], fill=int(k == 0))
                im.paste(color, (x0, y0, x1, y1), mask)

    def line(pts, stroke, width):
        draw.line(pts, fill=stroke, width=max(1, round(width * D)), joint="curve")

    if z < 9:
        for p, g, part, x, y, m in layers["boundaries"]:
            if g == "LineString" and p.get("kind") in ("country", "region"):
                line(
                    [pixels(q, x, y, m) for q in part],
                    "#9caaa8" if p.get("kind") == "country" else "#bcc5bc",
                    1.3 if p.get("kind") == "country" else 0.6,
                )
    roads = []
    for p, g, part, x, y, m in layers["roads"]:
        if g != "LineString":
            continue
        kind, detail = p.get("kind"), p.get("kind_detail")
        if kind not in ("rail", "minor_road", "major_road", "highway"):
            continue
        pts = [pixels(q, x, y, m) for q in part]
        if kind == "rail":
            if z >= 10:
                line(pts, "#9ea8a6", 1.65)
                line(pts, "#f8f6f0", 0.65)
            continue
        major = kind == "highway" or detail in ("trunk", "primary", "motorway")
        width = (3.6 if major else 2.45 if kind == "major_road" else 1.2) * (
            1 if z >= 12 else 0.75 if z >= 9 else 0.32
        )
        roads.append((width, pts, major))
    roads.sort(key=lambda r: r[0])
    for width, pts, major in roads:
        line(pts, "#cdbb92" if major else "#d2cab9", width + (0.95 if z > 8 else 0.35))
    for width, pts, major in roads:
        line(pts, "#ffdc97" if major else "#fffefa", width)
    return im


def draw_bounds(points, size):
    xx, yy = zip(*points)
    return max(0, min(xx)), max(0, min(yy)), min(size[0], max(xx) + 1), min(size[1], max(yy) + 1)


def inside(pt, margin=0):
    return margin <= pt[0] <= W - margin and margin <= pt[1] <= H - margin


def intersects(box, used, pad=4):
    l, t, r, b = box
    return any(l < x2 + pad and r > x1 - pad and t < y2 + pad and b > y1 - pad for x1, y1, x2, y2 in used)


def center_of(place, camera):
    (cx, cy), z, unit = camera
    x, y = project(place.pos)
    return (W / 2 + closest(x - cx) * unit * 2**z, H / 2 + (y - cy) * unit * 2**z)


@lru_cache(maxsize=32)
def face(size, bold, lang):
    from PIL import ImageFont

    suffix = " Bold" if bold else ""
    style = "Bold" if bold else "Regular"
    files = [
        f"/System/Library/Fonts/Supplemental/Arial{suffix}.ttf",
        "C:/Windows/Fonts/arial" + ("bd" if bold else "") + ".ttf",
        f"/usr/share/fonts/truetype/noto/NotoSans-{style}.ttf",
        f"/usr/share/fonts/truetype/liberation/LiberationSans-{style}.ttf",
        f"/usr/share/fonts/truetype/liberation2/LiberationSans-{style}.ttf",
        "DejaVuSans" + ("-Bold" if bold else "") + ".ttf",
    ]
    script = {"ka": "Georgian", "hy": "Armenian", "he": "Hebrew", "yi": "Hebrew", "ar": "Arabic"}.get(lang)
    if script:
        files.insert(0, f"/usr/share/fonts/truetype/noto/NotoSans{script}-{style}.ttf")
    for fn in files:
        try:
            return ImageFont.truetype(fn, round(size * D))
        except OSError:
            pass
    return ImageFont.load_default(size=round(size * D))


def context_names(im, layers, places, used, z, lang):
    from PIL import ImageDraw

    draw = ImageDraw.Draw(im)
    exclude = {name for p in places for name in p.names}
    options = []
    for p, g, part, x, y, m in layers["places"]:
        if g != "Point" or p.get("kind") != "locality":
            continue
        if p.get("kind_detail") not in ("hamlet", "city", "town", "village") or p.get("min_zoom", 0) > z:
            continue
        name = p.get("name:" + lang) or p.get("name") or p.get("name:en")
        if not name or len(name) > 23 or key(name) in exclude or key(p.get("name", "")) in exclude:
            continue
        px, py = x + part[0] * m, y + part[1] * m
        if not inside((px, py), 30):
            continue
        pop = p.get("population") or 0
        options.append((p.get("min_zoom", 15), -pop, name, px, py, p.get("kind_detail")))
    seen = set()
    for _, _, name, px, py, kind in sorted(options):
        if name in seen:
            continue
        prominent = kind == "city" or (z > 8 and kind == "town")
        size = 20 if prominent else 17 if z >= 10 else 15
        font = face(size, prominent, lang)
        w = draw.textlength(name, font) / D
        if px - w / 2 < 12 or px + w / 2 > W - 12:
            continue
        for offset in (17, -17):
            ty = py + offset
            box = (
                px - w / 2 - 4,
                min(py - 4, ty - size * 0.63),
                px + w / 2 + 4,
                max(py + 4, ty + size * 0.63),
            )
            if box[1] < 9 or box[3] > H - 9 or intersects(box, used, 12):
                continue
            seen.add(name)
            used.append(box)
            x, y = round(px * D), round(py * D)
            r = D * (4 if prominent else 3)
            draw.ellipse((x - r, y - r, x + r, y + r), fill="#50665e", outline="white", width=D)
            try:
                draw.text(
                    (x, round(ty * D)),
                    name,
                    fill="#314842" if prominent else "#4b5e58",
                    font=font,
                    anchor="mm",
                    stroke_width=round(2.4 * D),
                    stroke_fill="#fafbf6",
                )
            except UnicodeError:
                pass
            break
        if len(seen) >= 16:
            break


def encode(layers, places, scope, point, camera, lang):
    from PIL import Image

    (cx, cy), z, unit = camera
    world = unit * 2**z
    im = base(layers, z)
    avoid = []
    for p in places:
        x, y = center_of(p, camera)
        if inside((x, y)):
            avoid.append((x - 80, y - 65, x + 80, y + 54))
    avoid.extend([(0, H - 65, 165, H), (W - 180, H - 65, W, H), (W - 172, 0, W, 63)])
    context_names(im, layers, places, avoid, z, lang)
    buf = io.BytesIO()
    im.resize((W * 2, H * 2), Image.Resampling.LANCZOS).save(buf, "WEBP", quality=86)
    url = base64.b64encode(buf.getvalue()).decode("ascii")
    target = "" if not point else f' data-lat="{point.pos[1]}" data-lon="{point.pos[0]}"'
    return (
        f'<img alt="" data-view="{scope}"{target} data-x="{cx:.13f}" data-y="{cy:.13f}" '
        f'data-world="{world:.9f}" width="{W}" height="{H}" src="data:image/webp;base64,{url}">'
    )


def render(source, directory, fetch_public=False):
    """Replace the entire slot so redacted points cannot leave stale backgrounds."""
    prefix, suffix = split_report(source)
    events = Events()
    events.feed(prefix + suffix)
    events.close()
    points = events.points
    warnings = set()
    images = []
    missing = defaultdict(int)
    tiles = None
    if points and (directory.is_dir() or (fetch_public and any(p.public for p in points.values()))):
        try:
            from importlib.util import find_spec

            if sys.version_info < (3, 11) or any(
                find_spec(pkg) is None for pkg in ("pmtiles", "mapbox_vector_tile", "PIL")
            ):
                raise ImportError
            tiles = Tiles(directory)
        except ImportError:
            warnings.add("Run with uv run --script to install the map dependencies.")
    for scope, point, camera, public in views(points, fetch_public):
        layers = None
        if tiles:
            try:
                layers = fetch_layers(tiles, camera, public)
                if layers:
                    images.append(encode(layers, points.values(), scope, point, camera, events.lang))
                    continue
            except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, ImportError) as exc:
                warnings.add(f"Could not draw a map ({type(exc).__name__}).")
        missing[scope] += 1
    if tiles:
        warnings.update(tiles.warnings)
    if missing:
        warnings.add("Incomplete coverage. The viewer uses available maps or the built-in schematic.")
    summary = dict(
        points=len(points),
        unlocated=events.skipped,
        images=len(images),
        missing=dict(missing),
        warnings=sorted(warnings),
    )
    return prefix + "".join(image + "\n" for image in images) + suffix, summary


def main():
    common.configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    lookup = sub.add_parser("lookup", help="List candidate localities from a GeoNames country ZIP.")
    lookup.add_argument("country", type=Path)
    lookup.add_argument("names", nargs="+")
    build = sub.add_parser(
        "render", help="Replace embedded maps in a filled HTML report.", allow_abbrev=False
    )
    build.add_argument(
        "--maps", type=Path, help="Local v4 PMTiles directory (default: maps beside the report)."
    )
    build.add_argument(
        "--fetch-public",
        action="store_true",
        help='Fetch missing areas only for data-map="public". Protomaps may infer those areas.',
    )
    clear = sub.add_parser("clear", help="Remove embedded maps without dependencies or network access.")
    for cmd in (build, clear):
        cmd.add_argument("report", type=Path)
        cmd.add_argument(
            "--out", type=Path, help="New file, or - for stdout. Otherwise update the report atomically."
        )
    args = parser.parse_args()
    try:
        if args.action == "lookup":
            hits = settlements(args.country, args.names)
            for n in args.names:
                print(json.dumps({"query": n, "candidates": hits[key(n)]}, ensure_ascii=False))
            return
        path = args.report
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in (".html", ".htm"):
            parser.error("Choose a regular HTML report.")
        if path.name == "report.template.html":
            parser.error("Fill a case copy of the template first.")
        if args.out and str(args.out) != "-":
            common.check_private_output(args.out)
        original = path.read_bytes()
        source = original.decode("utf-8")
        if args.action == "clear":
            result = "".join(split_report(source))
            summary = {"images": 0}
        else:
            result, summary = render(source, args.maps or path.parent / "maps", args.fetch_public)
        output = result.encode("utf-8")
        if str(args.out) == "-":
            sys.stdout.buffer.write(output)
        elif args.out:
            common.private_bytes(args.out, output)
        elif original != output:
            if path.read_bytes() != original:
                parser.error(
                    "The report changed while the maps were being drawn. Regenerate from the latest copy."
                )
            common.private_bytes(path, output, overwrite=True)
        print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
