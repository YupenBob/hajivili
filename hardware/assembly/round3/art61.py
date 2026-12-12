"""逐个复用 T57 分面路径；相邻像素共边在进 DXF 前并集去重。"""

from core import F, MARK, OUT, Q, ROOT, T57, dump, front, read, sha, t
from shapely.geometry import Point
from shapely.geometry import Polygon
from shapely import affinity as aff
from shapely.geometry import box
import shapely as sh
from shapely.ops import unary_union as union
from assembly61 import COVER, Project
from xml.etree import ElementTree as ET
import re
from collections import defaultdict

SIDES = dict(zip(COVER, ("front-C", "back", "top", "bottom", "left", "right")))
BRAND = {"star-core-H", "wordmark", "team", "credit", "repository"}


def parse(path):
    scale = 1
    X = Y = 0
    if path.get("transform"):
        X, Y, scale = map(float, re.findall(r"[0-9.]+", path.get("transform")))
        assert path.get("d") == ET.parse(ROOT / "docs/brand/star-core-h.svg").find(
            "{*}path"
        ).get("d")
    area = Polygon()
    for ring in path.get("d").split("Z")[:-1]:
        coords = []
        for cmd, args in re.findall("([MLHV])([^MLHV]+)", ring):
            vals = list(map(float, args.split()))
            if cmd in "ML":
                x, y = vals
            elif cmd == "H":
                (x,) = vals
            else:
                (y,) = vals
            coords.append((x * scale + X, y * scale + Y))
        shape = Polygon(coords)
        assert shape.is_valid
        area = area.symmetric_difference(shape)
    return area


def rings(geom):
    for poly in sh.get_parts(geom):
        if not poly.is_empty:
            yield list(poly.exterior.coords)[:-1]
            for r in poly.interiors:
                yield list(r.coords)[:-1]


def paths(b):
    if b.id not in SIDES:
        return {}
    name = SIDES[b.id]
    f = T57 / (name + ".svg")
    assert sha(f) == read(T57 / "layers.json")["svg"][name]
    layers = defaultdict(list)
    for group in ET.parse(f).findall("{*}g"):
        key = group.get("id")
        for item in group:
            assert item.tag.endswith("path")
            g0 = parse(item)
            if b.plane != "XY":
                # 侧带在直段两端各留 0.65，避免贴近切缝，跨角不投射。
                g0 = aff.translate(g0, -b.u, -(t if b.id == "S01" else front))
                if key == "edge":
                    g0 = g0.intersection(box(0.65, 0, b.w - 0.65, b.h))
            layers["ENGRAVE_LOGO" if key in BRAND else "ENGRAVE_ART"].append(g0)
    return {k: union(v).simplify(1e-8) for k, v in layers.items()}


def vector(b, art):
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{b.w}mm" height="{b.h}mm" viewBox="0 0 {b.w} {b.h}"><title>HajiVILI-H1 R3 {b.id} · {MARK}</title>'
    ]
    for layer, g0 in art.items():
        out.append(f'<g id="{layer}" fill-rule="evenodd" fill="#542B19">')
        d = "".join(
            "M" + "L".join(f"{x:.9f} {y:.9f}" for x, y in loop) + "Z"
            for loop in rings(g0)
        )
        out.append(f'<path d="{d}"/></g>')
    return "\n".join([*out, "</svg>", ""])


def face_geometry(b):
    area = aff.translate(b.region, -b.u, -b.v)
    return aff.scale(
        area,
        -1 if "u" in b.flip else 1,
        -1 if "v" in b.flip else 1,
        origin=(b.w / 2, b.h / 2),
    )


def generate(m):
    (OUT / "svg").mkdir(exist_ok=True)
    metrics = {}
    for id in COVER:
        b = m.boards[id]
        area = face_geometry(b)
        art = paths(b)
        ink = union(list(art.values()))
        clearance = ink.distance(area.boundary)
        metrics[id] = dict(
            layers={k: len(list(rings(v))) for k, v in art.items()},
            edge=clearance,
            ink_mm2=ink.area,
        )
        print(id, metrics[id], flush=True)
        assert area.contains(ink) and clearance > Q["art_edge"]
        if id == "F02":
            metrics[id]["head_to_ink"] = min(
                ink.distance(Point(b.uv(x, y))) - F["back_head_d"] / 2
                for x, y, _ in b.circles
            )
        (OUT / "svg" / (id + ".svg")).write_text(vector(b, art))
    dump(
        "engraving.json",
        source=read(T57 / "layers.json")["svg"],
        metrics=metrics,
        depth=None,
    )


if __name__ == "__main__":
    generate(Project())
