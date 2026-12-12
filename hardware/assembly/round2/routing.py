"""从 Sol 本地 Cable 接续可拆分支和共用通道，空间预留，不定义针序。NOT FOR FABRICATION。"""

from itertools import pairwise

import numpy as np

from assembly import KEYWIRE, WIRE, box
from design import KEYS, group


def paths(p):
    """路径为正交包络中心线，外扩半宽，拐角与合流计共用空间。"""
    env = group(p)
    poses = p.poses()
    result = []

    def path(name, ends, *points, r=2):
        result.append((name, ends, points, r))

    def last(key, index=-1):
        a, b = env[key]["Cable"][index]
        return (*((a + b) / 2)[:2], b[2])

    a, e = poses["M"], poses["E01"]
    # 左右八键分别垂直出托，沿各自中轴汇入尾端横带，再接 E 的 I/O 侧。
    y0 = p.h - 7.2
    z0 = 44.8 if p.battery else 33
    for i, keys in enumerate(KEYS):
        x = p.centers[i][0]
        z = 21 if not i and p.battery else 25
        ys = []
        for key in keys:
            u, v, w = last(key)
            path("Keys", [key], (u, v, w), (u, v, z), (x, v, z))
            ys.append(v)
        path("Keys", [], (x, min(ys), z), (x, max(ys), z), r=(3, 2, 2))
        path(
            "Keys", [], (x, max(ys), z), (x, max(ys), z0), (x, y0, z0), r=(3, 2.6, 2.5)
        )
    u, v, w = last("E01", 0)
    u += -3 if e.x < a.x else 3
    path("Keys", [], (p.axis, y0, z0), (p.w - p.axis, y0, z0), r=(2.5, 2.6, 2.5))
    bypass = p.mid + (60 if e.x > a.x else -60)
    path(
        "Keys",
        ["E01"],
        (bypass, y0, z0),
        (bypass, v, z0),
        (u, v, z0),
        (u, v, w),
        r=(4, 3, 2.5 if p.battery else 3),
    )
    # 两侧 G/V/S 出口，与 LCD、灯/蜂鸣器分区，避开中间天线。
    z = a.z + 23
    left, right = a.x - 30, a.x + 30
    for name, x in [
        ("J-L", left),
        ("J-R", right),
        ("E01", left if e.x < a.x else right),
    ]:
        u, v, w = last(name)
        target = (
            a.y + 1 if (name == "J-R" or (name == "E01" and e.x > a.x)) else a.y - 17
        )
        path(
            "Signals", [name, "M"], (u, v, w), (u, v, z), (u, target, z), (x, target, z)
        )
    x = p.mid + 23
    for name in ("L01", "A01"):
        u, v, w = last(name)
        if name == "A01":
            u -= 4
        path("Signals", [name], (u, v, w), (u, v, z), (x, v, z))
    target = a.y - 20
    u, v, w = last("D01")
    v -= 0.9
    path("Signals", ["D01"], (u + 13, v, w), (u + 13, v, z), (right, v, z))
    path("Signals", ["M"], (x, p.strip, z), (right, p.strip, z), (right, target, z))
    if p.battery:
        # P01 线末、外购开关、DC 端子的相对空间，电气关系未批准。
        b = poses["P01"]
        path(
            "Power",
            ["P01", "Switch"],
            (b.x + 10, b.y + 61.6, b.z + 10),
            (b.x + 10, y0, b.z + 10),
            (59, y0, b.z + 10),
        )
        path(
            "Power",
            ["Switch", "M"],
            (75, y0, 36),
            (81, y0, 36),
            (81, y0, a.z + 7),
            (a.x - 18, y0, a.z + 7),
            (a.x - 18, a.y + 46.9, a.z + 7),
        )
    return result


def harness(p, add):
    colors = {"Keys": KEYWIRE, "Signals": WIRE, "Power": "#ac5f61"}
    for name, ends, points, r in paths(p):
        for a, b in pairwise(points):
            assert sum(abs(x - y) > 1e-6 for x, y in zip(a, b)) <= 1
            if np.allclose(a, b):
                continue
            lo, hi = np.minimum(a, b) - r, np.maximum(a, b) + r
            add(
                name,
                "Route",
                box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]),
                colors[name],
            )
