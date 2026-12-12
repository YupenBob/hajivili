"""T61 • R3 木件共同截面与安装基准。mm • NOT FOR FABRICATION"""

from pathlib import Path
import json, sys, os, math
from dataclasses import replace, asdict
from functools import cached_property, lru_cache
import numpy as np
import cadquery as cq
import shapely as sh
from shapely import affinity as aff
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union as union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R22 = HERE.parent / "round2.2"
T57 = HERE.parent / "round2.2.2" / "results"
OUT = Path(os.getenv("H1_OUT", HERE / "results")).resolve()
TMP = Path(os.getenv("H1_CACHE", "/tmp/HajiVILI-T61")).resolve()
for folder in (OUT, TMP):
    folder.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(R22))
from unit import FINAL as P, a, c, MARK, sha


def read(file):
    return json.loads(file.read_text())


def dump(name, **data):
    (OUT / name).write_text(
        json.dumps(
            dict(status=MARK, revision="R3", unit="mm", **data),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
            default=lambda v: v.tolist(),
        )
        + "\n"
    )


cfg = read(Path(os.getenv("H1_PARAMS", HERE / "parameters.json")))
S, C, F, I, Q = [
    cfg[key] for key in ("stock", "corner", "fix", "interface", "scenario")
]
t, g, n = S["ply"], S["bond"], S["layers"]
front = t + g
pitch = t + g
back = t + n * pitch
height = back + t
W, H, R = P.w, P.h, P.corner
p = replace(P, t=height)
pos = p.poses()
assert (W, H, R, p.n, p.radius, p.battery) == (220, 118, 28, 3.5, 14, False)
assert {k: asdict(v) for k, v in pos.items()} == read(T57 / "structure.json")["poses"]
assert sha(R22 / "results/HajiVILI-H1.step") == read(T57 / "structure.json")["sha256"]
assert sha(T57 / "engraving.step") == read(T57 / "layers.json")["sha256"]
assert (
    sha(ROOT / "docs/brand/star-core-h.svg")
    == read(T57 / "layers.json")["brand_sha256"]
)
REF = {"Normal", "Service", "Mount", "Motion"}


def rect(x, y, w, h):
    return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def hexagon(x, y, af):
    return Polygon(
        [
            (
                x + af / math.sqrt(3) * math.cos(i * math.pi / 3),
                y + af / math.sqrt(3) * math.sin(i * math.pi / 3),
            )
            for i in range(6)
        ]
    )


def arc(count=None):
    steps = count or C["samples"]
    angle = np.linspace(0, math.pi / 2, steps + 1)
    cs, sn = np.cos(angle), np.sin(angle)
    d = R / (cs**p.n + sn**p.n) ** (1 / p.n)
    return np.array([R - cs * d, R - sn * d]).T.round(8)


def skin(count=None):
    u = arc(count=count)
    return Polygon(
        np.concatenate(
            (u, [W, 0] + u[::-1] * [-1, 1], [W, H] - u, [0, H] + u[::-1] * [1, -1])
        )
    )


@lru_cache(None)
def inset(web):
    # 对完整闭合外周等距偏移，避免在 28 mm 分界处生成虚假的端壁。
    return skin().buffer(-web, join_style=2)


def corner(limit, web=None, lap=None, relief=0, ramp=None, trim=True):
    # 左上基件。直壁端面止于 x=28 或 y=28，内搭舌跨过这个界面。
    s = web or S["web"]
    e = R + (lap or S["lap"])
    j = t + S["lap_gap"]
    outer = Polygon([*arc(), (R, R)])
    rim = outer.difference(inset(s))
    bridge = outer.intersection(Polygon([(0, 0), (limit, 0), (0, limit)]))
    ramp = (ramp or C["ramp"]) + relief
    if trim:
        bridge = bridge.intersection(
            Polygon([(0, 0), (R, 0), (R, ramp - C["slope"] * R), (0, ramp)])
        )
        bridge = bridge.intersection(box(0, 0, R, C["clip_y"] + relief))
    tongue = box(R - 4, j, e, j + t)
    return union([rim, bridge, tongue, box(j, R - 4, j + t, e)]).simplify(1e-7)


def reflect(geom, sx, sy):
    return aff.scale(geom, sx, sy, origin=(W / 2, H / 2))


def wire(coords):
    return cq.Wire.makePolygon(
        [(float(x), float(y), 0) for x, y in list(coords)[:-1]], close=True
    )


def prism(poly, d, circles=()):
    holes = [wire(r.coords) for r in poly.interiors]
    holes.extend(cq.Wire.makeCircle(r, (x, y, 0), (0, 0, 1)) for x, y, r in circles)
    return cq.Solid.extrudeLinear(wire(poly.exterior.coords), holes, (0, 0, d))


def moves(s, plane, z):
    if plane == "XY":
        return s.translate((0, 0, z))
    if plane == "XZ":
        return s.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, z + t, 0))
    assert plane == "YZ"
    return s.rotate((0, 0, 0), (1, 1, 1), 120).translate((z, 0, 0))


class Plate:
    """截面坐标按整机正轴，z 是板厚方向的最小坐标，flip 只影响外表阅读方向。"""

    def __init__(
        self,
        id,
        group,
        name,
        poly,
        z,
        plane="XY",
        circles=(),
        flip="",
        color=a.BIRCH,
        marks=None,
    ):
        self.id, self.group, self.name, self.poly, self.z, self.plane, self.flip = (
            id,
            group,
            name,
            poly,
            z,
            plane,
            flip,
        )
        self.circles = list(circles)
        self.color = color
        self.u, self.v, X, Y = poly.bounds
        self.w, self.h = X - self.u, Y - self.v
        assert poly.is_valid and poly.geom_type == "Polygon", (
            id,
            sh.is_valid_reason(poly),
        )
        self.area = poly.area - sum(math.pi * r * r for x, y, r in self.circles)
        assert abs(self.area - self.region.area) < 0.001 * self.area
        if marks is None:
            # 最宽处的基准短十字，记录坐标。内件安装正面，不在侧棱。
            pt = sh.maximum_inscribed_circle(self.region, tolerance=0.02).coords[0]
            marks = [pt]
        self.marks = marks
        for pt in marks:
            assert self.region.contains(Point(pt).buffer(0.56)), (id, pt)

    @cached_property
    def region(self):
        return self.poly.difference(
            union([Point(x, y).buffer(r, quad_segs=96) for x, y, r in self.circles])
        )

    @cached_property
    def part(self):
        solid = moves(prism(self.poly, t, self.circles), self.plane, self.z)
        assert solid.isValid() and abs(solid.Volume() - t * self.area) < 1e-5, self.id
        return a.Part(self.id, "Ply", 1, solid, self.color)

    def uv(self, x, y):
        u, v = x - self.u, y - self.v
        return (
            self.w - u if "u" in self.flip else u,
            self.h - v if "v" in self.flip else v,
        )

    def info(self):
        return dict(
            id=self.id,
            group=self.group,
            name=self.name,
            plane=self.plane,
            origin=[self.u, self.v, self.z],
            flip=self.flip,
            size=[self.w, self.h, t],
            area=self.area,
            marks=[self.uv(*q) for q in self.marks],
            holes=len(self.circles) + len(self.poly.interiors),
        )


def components():
    # 不改 Sol 原档。只在装配副本投射假设孔；AA 位姿固定，局部 PCB 按偏移反向补偿。
    for part in c.components(p):
        if part.owner == "D01" and part.tag != "D01/Body.2" and part.role != "Normal":
            dx, dy = I["aa_offset"]
            if dx or dy:
                part = replace(part, solid=part.solid.translate((dx, -dy, 0)))
        if part.owner.startswith("J-") and part.tag.endswith("/Body.1"):
            holes = [
                a.disk(x, y, I["stick_hole_d"] / 2, 15, 18)
                for x, y in jholes(pos[part.owner])
            ]
            part = replace(part, solid=part.solid.cut(*holes).Solids()[0])
        yield part


def jholes(j):
    dx, dy = I["stick_holes_xy"]
    return [(j.x + sx * dx, j.y + sy * dy) for sx in (-1, 1) for sy in (-1, 1)]


def routes(parts):
    # 接合舌向内延伸，保留原线道截面，仅端部绕开，中央仍按 C14。
    spine = p.h - 7.2
    end = I["bus_end"]
    for bus, points, r in c.paths(p, parts):
        if bus == "Keys" and any(abs(v - spine) < 1e-5 for u, v, w in points):
            if len(points) == 2 and points[0][1] == points[1][1] == spine:
                (x, _, z), (X, _, _) = points
                points = [
                    (x, end, z),
                    (43, end, z),
                    (43, spine, z),
                    (W - 43, spine, z),
                    (W - 43, end, z),
                    (X, end, z),
                ]
            elif abs(points[-1][1] - spine) < 1e-5:
                x, _, z = points[-1]
                points = [*points[:-1], (x, end, z)]
        yield bus, points, (np.broadcast_to(r, 3) + I["harness_extra"]).tolist()
