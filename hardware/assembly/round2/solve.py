"""前脸离散搜索、独立主板扫描、反例和偏置复算。mm，NOT FOR FABRICATION。"""

import json
import math
from dataclasses import replace
from itertools import combinations, product

import numpy as np

from assembly import Part, source, transform
from audit import common, distance
from design import (
    AREA,
    ASSUME,
    BOXES,
    CROSS,
    DIR,
    ITEM,
    MARK,
    OUT,
    PLANS,
    TURN,
    Pose,
    bounds,
    compare,
    concept,
    group,
    r1,
)


def write(name, **data):
    (OUT / name).write_text(
        json.dumps(
            dict(disclaimer=MARK, units="mm", **data),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def front(p):
    # 每个 x/y/r 先将帽心对准外部十字。缓存角度对，4^4 不必重复逐体运算。
    lib = BOXES()
    original = group(p)
    obs = [r1.pack(original[k], r1.NORMAL) for k in ("D01", "J-L", "L01")]
    angles = range(0, 360, 90)
    rows = []
    for radius in np.arange(14, 20.01, 0.5):
        states = {}
        for i, a in product(range(4), angles):
            dx, dy = CROSS[i]
            x, y = p.centers[0]
            u, v = DIR[a // 90]
            off = ASSUME["A-K-04"]["x"]
            pose = Pose(
                "K", x + radius * dx - u * off, y + radius * dy - v * off, p.kz, a
            )
            roles = {k: r1.placed(pose, b) for k, b in lib["K"].items()}
            arr = r1.pack(roles, r1.NORMAL)
            lo, hi = arr[0][:, 0].min(axis=0), arr[0][:, 1].max(axis=0)
            g = min(
                lo[0] - 2,
                p.h - hi[1] - 2,
                lo[1] - 2,
                *(r1.closest(arr, q)[0] for q in obs),
            )
            states[i, a] = (arr, g)
        pair = {
            (i, j, a, b): r1.closest(states[i, a][0], states[j, b][0])[0]
            for i, j in combinations(range(4), 2)
            for a, b in product(angles, repeat=2)
        }
        choices = []
        for rot in product(angles, repeat=4):
            g = min(pair[i, j, rot[i], rot[j]] for i, j in combinations(range(4), 2))
            g = min(g, *(states[i, a][1] for i, a in enumerate(rot)))
            choices.append((round(float(g), 4), rot))
        feasible = [rot for g, rot in choices if g >= 2]
        if p.radius == radius:
            assert p.rot in feasible
        rows.append(
            {
                "radius": radius,
                "screened": len(choices),
                "at_least_2": len(feasible),
                "best": max(choices),
                "retained": feasible,
            }
        )
    return rows


def mainboard(p):
    # 主板朝外、朝内和端口换边均进入初筛；保留各取样统计，不以盒交叠下否决结论。
    env = group(p)
    arr = r1.pack(BOXES()["M01_M02"], r1.NORMAL)
    around = np.concatenate(
        [r1.pack(v, r1.NORMAL)[0] for n, v in env.items() if n != "M"]
    )
    # 这些实例都离 M 侧边有余距时，逐排针盒不可能成为独立限界，仍保留全量计算。
    samples = []
    for angle, flip in [(90, False), (90, True), (0, False), (270, False)]:
        for mx in (-12, -9, 0, 9, 12):
            raw = r1.placed(Pose("M01_M02", p.mid + mx, 0, 0, angle, flip), arr[0])
            # 固定 X 后预滤只会影响 2 mm 以内的对。
            i, j = np.where(
                np.maximum(
                    raw[:, None, 0, 0] - around[None, :, 1, 0],
                    around[None, :, 0, 0] - raw[:, None, 1, 0],
                )
                < 2
            )
            for tail, mz in product((37, 38.5, 45, 52), (11, 12.5, 14, 20.5)):
                a = raw + [0, p.h - tail, mz]
                sep = np.maximum(a[i, 0] - around[j, 1], around[j, 0] - a[i, 1]).max(
                    axis=1
                )
                skin = np.delete(
                    a,
                    [
                        ix
                        for ix, n in enumerate(arr[1])
                        if n in ("Normal.1", "Normal.2", "Normal.3")
                    ],
                    axis=0,
                )
                edge = (
                    min(
                        *skin[:, 0].min(axis=0),
                        *([p.w, p.h, p.t] - skin[:, 1].max(axis=0)),
                    )
                    - 2
                )
                accepted = bool(min(edge, sep.min()) >= 2 - 1e-6)
                samples.append([angle, flip, mx, tail, mz, accepted])
    return {
        "columns": ["deg", "front", "mx", "tail", "mz", "box_gap_ge_2"],
        "screened": len(samples),
        "at_least_2": sum(row[-1] for row in samples),
        "retained": [row[:-1] for row in samples if row[-1]],
    }


def failures():
    def witness(a, b):
        v = common(a, b)
        assert v > 1e-6
        loc = np.stack((np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi))).round(4)
        return {
            "parts": [a.tag, b.tag],
            "box_overlap_xyz": loc.tolist(),
            "volume_mm3": round(v, 5),
        }

    v = PLANS["V"]

    def solid(p, n, r="Body", i=1):
        pose = p.poses()[n]
        return Part(n, r, i, transform(pose, source(pose.model)[r][i - 1]), "")

    cases = {}
    k = replace(v, radius=14, rot=TURN, inset=38.5)
    cases["turn_r14"] = witness(solid(k, "Up"), solid(k, "Right"))
    early = replace(v, rot=TURN, inset=38.5)
    original = solid(early, "D01")
    shifted = Part("D01_dx3", "Body", 1, original.solid.translate((3, 0, 0)), "")
    cases["V_early_dx3"] = witness(shifted, solid(early, "B", "Cable"))
    m = replace(v, mz=28)
    flipped = replace(m.poses()["M"], front=True)
    board = solid(v, "D01")
    cable = Part(
        "M_rev", "Cable", 1, transform(flipped, source("M01_M02")["Cable"][0]), ""
    )
    cases["flip_z28"] = witness(board, cable)
    low = replace(PLANS["P"], battery=True)
    holder = replace(low.poses()["P01"], z=v.t - 4 - 20.3)
    cases["holder_in_V"] = witness(
        Part("P01", "Body", 1, transform(holder, source("P01")["Body"][0]), ""),
        solid(v, "J-L"),
    )
    return cases


def sensitivity(p, parts):
    # 180° 前装局部 (dx,dy) 对应板移 (+dx,-dy)，AA 玻璃及光路固定。
    floating = [
        k
        for k in parts
        if k.owner == "D01"
        and k.role not in ("Service", "Normal")
        and k.tag != "D01/Body.2"
    ]
    others = [
        k
        for k in parts
        if k.owner not in ("D01", "Face") and k.role not in ("Service", "Route")
    ]
    rows = []
    for dx, dy in [
        (0, 0),
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (2, 2),
        (-2, -2),
        (3, 0),
        (-3, 0),
    ]:
        pairs = []
        for orig in floating:
            a = Part(
                orig.owner,
                orig.role,
                orig.index,
                orig.solid.translate((dx, -dy, 0)),
                "",
            )
            for b in others:
                sep = np.maximum(a.lo - b.hi, b.lo - a.hi)
                pairs.append(
                    (float(np.linalg.norm(sep.clip(min=0))), a, b, sep.max() < -1e-6)
                )
        best = math.inf
        hits = []
        for lower, a, b, test in sorted(pairs, key=lambda t: t[0]):
            if lower >= best and not test:
                continue
            v = common(a, b) if test else 0
            if v > 1e-6:
                hits.append([a.tag, b.tag, round(v, 5)])
            g = 0 if v > 1e-6 else distance(a, b)
            if g < best:
                best = g
                limit = [a.tag, b.tag]
        rows.append(
            {
                "offset_local": [dx, dy],
                "gap": round(best, 4),
                "limit": limit,
                "penetrations": hits,
            }
        )
    return rows


def r1_baseline():
    tops = {k: c["bbox_mm"]["max"][2] for k, c in ITEM.items()}
    stats = {}
    for code in "AB":
        q = concept(code)
        w, h, t = q.size
        area, _ = compare.material(q, AREA)
        _, _, checks = r1.analyse(code, BOXES())
        stats[code] = {
            "size": q.size,
            "volume_cm3": w * h * t / 1000,
            "active_pct": round(100 * AREA / (w * h), 3),
            "min_box": min(r[3] for r in checks if r[0] == "运行"),
            "area_mm2": area + 4000,
            "mass_cases": [compare.mass_case(q, area, tops, i, 0) for i in range(3)],
        }
    return stats


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    result = {}
    for c, p in PLANS.items():
        result[c] = {"keys": front(p), "board": mainboard(p), "bounds": bounds(p)[:12]}
        print(
            c,
            result[c]["board"]["at_least_2"],
            sum(r["at_least_2"] for r in result[c]["keys"]),
            flush=True,
        )
    f = failures()
    print(f)
    write("search.json", samples=result, witnesses=f, r1=r1_baseline())
