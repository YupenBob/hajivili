"""T44 可逆评审，mm，NOT FOR FABRICATION。复用 R2 与 Sol，独立输出目录。"""

from dataclasses import dataclass, replace
from pathlib import Path
from math import sin, cos, radians
import json, sys
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
R2 = HERE.parent / "round2"
sys.path.insert(0, str(R2))
import design as d
import assembly as a
from design import KEYS, MARK, WALL
from assembly import Part, disk, block, box, unite, transform, source


def write(name, **data):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(
        json.dumps(
            dict(disclaimer=MARK, units="mm", **data),
            allow_nan=False,
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )


@dataclass(frozen=True)
class Layout(d.Plan):
    levels: tuple = (0, 0, 0, 0)
    hole: float = 14.25
    lip: float = 13.4
    flange: float = 13.6
    lip_z: float = 1.0
    back_z: float = 3.3
    stick_x: float = 27

    def chassis(self):
        # R2 非按键模块，正交放置。R2 的键角查表不参与本轮计算。
        return d.Plan(
            **{k: getattr(self, k) for k in d.Plan.__dataclass_fields__ if k != "rot"},
            rot=(),
        )

    def poses(self):
        p = self.chassis().poses()
        p["J-L"] = replace(p["J-L"], x=self.stick_x)
        p["J-R"] = replace(p["J-R"], x=self.w - self.stick_x)
        targets = self.targets()
        for side, keys in enumerate(KEYS):
            for i, key in enumerate(keys):
                n = (i + 2 * side) % 4
                angle = (self.rot[n] + 180 * side) % 360
                x, y = targets[key]
                t = radians(angle)
                off = d.ASSUME["A-K-04"]["x"]
                p[key] = d.Pose(
                    "K",
                    x - off * cos(t),
                    y - off * sin(t),
                    self.kz + self.levels[n],
                    angle,
                )
        return p


# 候选锚点，角与轴距由 packing.cpp + search.py 的连续搜索后圆整。
def layout(code, r, w, x, inset, angles, h=118, t=40.5, **kw):
    return Layout(
        code,
        w,
        h,
        t,
        x,
        inset,
        35.5,
        r,
        angles,
        9,
        37,
        11.35,
        -37,
        74,
        14.5,
        jz=17.3,
        band_shift=1.5,
        **kw,
    )


PLANS = {
    "C12": layout("C12", 12, 218, 29.49, 39.66, (-25.91, 64.09, 154.09, -115.91)),
    "C14": layout("C14", 14, 220, 29.62, 39.11, (-164.93, -74.93, 15.07, 105.07)),
    "C15": layout("C15", 15, 218, 29.07, 38.58, (-156.14, -79.31, 14.06, 99.75)),
}


def components(p, include=None):
    for name, pose in p.poses().items():
        if include and name not in include:
            continue
        for role, solids in source(pose.model).items():
            for i, s in enumerate(solids):
                yield Part(
                    name, role, i + 1, transform(pose, s), a.coating(name, role, i)
                )


def front(p, add):
    holes = [block(p.mid, p.h / 2, d.AA[0] + 1.2, d.AA[1] + 1.2, -1, WALL + 1)]
    holes.extend(disk(x, y, 6.55, -1, WALL + 1) for x, y in p.targets().values())
    holes.extend(disk(x, y, 4.45, -1, WALL + 1) for x, y in a.led_xy(p))
    holes.extend(disk(x, y, 0.82, -1, WALL + 1) for x, y in a.sound_xy(p))
    for name in ["J-L", "J-R"]:
        j = p.poses()[name]
        x, y = j.x, j.y

        def annulus(outer, inner, z, Z):
            return disk(x, y, outer, z, Z).cut(disk(x, y, inner, z - 1, Z + 1))

        holes.append(disk(x, y, p.hole, -1, WALL + 1))
        # 后置可换圈压在面板背面，随前板；底部暗色遮片随摇杆，避开排针。
        lip = annulus(p.hole - 0.15, p.lip, p.lip_z, WALL)
        flange = annulus(16.6, p.flange, WALL, p.back_z)
        add("Face", "Shade", unite(lip, flange), "#382824")
        trim = block(0, 0, 28, 28, 0.9, 3.2).cut(
            block(0, 0, 22.4, 22.4, 0, 4), box(13.7, 15, -7, 7, 0, 4)
        )
        add(name, "Mask", transform(j, trim), "#252932")
    add("Face", "Shell", a.contour(p, 0, 0, WALL).cut(*holes), a.WOOD)


def pads(p, add):
    # 键帽齐平。四垫转到各板的 Mount.2 内，十字托以短臂到垫中心，中央单脚。
    for i, (x, y) in enumerate(p.centers):
        name = ["Pad-L", "Pad-R"][i]
        deck = p.kz + 2 + max(p.levels)
        arms = []
        for key in KEYS[i]:
            k = p.poses()[key]
            seat = block(0, 0, 4, 8, k.z - deck, 0)
            add(key, "Seat", transform(k, seat), a.BIRCH)
            sc = np.hypot(k.x - x, k.y - y)
            theta = np.degrees(np.arctan2(k.y - y, k.x - x))
            arms.append(
                box(-2, sc + 2.5, -2.8, 2.8, deck, deck + 2)
                .rotate((0, 0, 0), (0, 0, 1), theta)
                .translate((x, y, 0))
            )
        add(name, "Rail", unite(*arms), a.END)
        add(name, "Foot", block(x, y, 3, 3, WALL, deck), a.BIRCH)
        add(name, "Head", disk(x, y, 1.9, deck + 2, deck + 3.5), a.STEEL)


def paths(p, parts):
    """按真实 Cable 端部中心后引。两束分层，支路出口随 PCB 转。"""
    ends = {q.tag: (q.lo + q.hi) / 2 for q in parts if q.role == "Cable"}
    for q in parts:
        if q.role == "Cable":
            ends[q.tag][2] = q.hi[2]
    poses = p.poses()
    board = poses["M"]
    routes = []

    def path(bus, *points, r=2):
        routes.append((bus, points, r))

    spine = p.h - 7.2
    z0 = p.t - 7.5
    for i, keys in enumerate(KEYS):
        x = p.centers[i][0]
        z = 25
        ys = []
        for key in keys:
            u, v, w = ends[key + "/Cable.2"]
            path("Keys", (u, v, w), (u, v, z), (x, v, z))
            ys.append(v)
        path("Keys", (x, min(ys), z), (x, max(ys), z), r=(3, 2, 2))
        path("Keys", (x, max(ys), z), (x, max(ys), z0), (x, spine, z0), r=(3, 2.6, 2.5))
    path("Keys", (p.axis, spine, z0), (p.w - p.axis, spine, z0), r=(2.5, 2.6, 2.5))
    u, v, w = ends["E01/Cable.1"]
    u -= 3
    via = p.mid - 60
    path("Keys", (via, spine, z0), (via, v, z0), (u, v, z0), (u, v, w), r=(4, 3, 3))
    z = board.z + 23
    left, right = board.x - 30, board.x + 30
    for key, x in [("J-L", left), ("J-R", right), ("E01", left)]:
        u, v, w = ends[key + "/Cable.2"]
        target = board.y + (1 if key == "J-R" else -17)
        path("Signals", (u, v, w), (u, v, z), (u, target, z), (x, target, z))
    x = p.mid + 23
    for key in ("L01/Cable.2", "A01/Cable.1"):
        u, v, w = ends[key]
        if key.startswith("A"):
            u -= 4
        path("Signals", (u, v, w), (u, v, z), (x, v, z))
    u, v, w = ends["D01/Cable.1"]
    path("Signals", (u + 13, v - 0.9, w), (u + 13, v - 0.9, z), (right, v - 0.9, z))
    path("Signals", (x, p.strip, z), (right, p.strip, z), (right, board.y - 20, z))
    return routes


def assembly(p):
    ps = list(components(p))

    def add(owner, role, shape, color):
        idx = sum(q.owner == owner and q.role == role for q in ps)
        for i, s in enumerate(shape.Solids(), 1):
            ps.append(Part(owner, role, idx + i, s, color))

    # 沿用 V 背板、侧框、紧固空间与非键组支承，替换面板和键托。
    def retain(owner, role, shape, color):
        if owner not in ("Face", "Pad-L", "Pad-R") and owner not in d.CAPS:
            add(owner, role, shape, color)

    a.shell(p.chassis(), retain)
    a.carriers(p, retain)
    front(p, add)
    pads(p, add)
    for bus, points, r in paths(p, ps):
        for u, v in zip(points, points[1:]):
            if np.allclose(u, v):
                continue
            assert sum(abs(s - t) > 1e-6 for s, t in zip(u, v)) == 1
            lo, hi = np.minimum(u, v) - r, np.maximum(u, v) + r
            add(
                bus,
                "Route",
                box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]),
                a.KEYWIRE if bus == "Keys" else a.WIRE,
            )
    return ps


# 压缩试探，与正常余量组分列。
PLANS["S14"] = replace(
    layout(
        "S14",
        14,
        212,
        27.84,
        37.63,
        (-155.32, -77.98, 32.65, 106.1),
        h=115,
        t=39.5,
        stick_x=25.5,
    ),
    mz=10.85,
    joy=35.3,
    ey=72,
)
