"""T61 • 每对装配关系、连续运动和按顺序后抽。NOT FOR FABRICATION"""

from core import F, I, Q, a, c, dump, hexagon, p, pos, t
from shapely.geometry import Point
from shapely.geometry import Polygon
from dataclasses import asdict
import audit
from shapely.geometry import box
import math
import numpy as np
import build as previous
from dataclasses import replace
import sections
import shapely as sh
from shapely.ops import unary_union as union
from assembly61 import COVER, Project
from collections import Counter, defaultdict
from itertools import product

eps = 1e-6


def special(m, u, v):
    old = audit.exception(u, v)
    if old:
        return old
    for q, k in [(u, v), (v, u)]:
        if (
            q.role == "Mount"
            and m.groups[q.owner] == m.groups[k.owner]
            and k.role in ("Ply", "Pad", "Screw")
        ):
            return "安装参考"
        if (
            q.role == "Normal"
            and q.owner in ("L01", "A01")
            and (
                k.owner == "F01"
                or k.owner.startswith({"L01": "LR", "A01": "AR"}[q.owner])
            )
        ):
            return "声光窗之间的木桥，见名义光路复核"
        if (
            q.role == "Motion"
            and q.owner.startswith("J-")
            and k.owner in ("F01", "J" + q.owner[-1] + "C", "J" + q.owner[-1] + "M")
        ):
            return "摇杆分带复检"


def classify(m, u, v):
    if (u.owner, v.owner) == ("M", "M"):
        return
    if "M/Normal.4" in (u.tag, v.tag):
        return "antenna"
    if special(m, u, v):
        return
    if u.role == "Mount" or v.role == "Mount":
        return
    if u.role == "Route" or v.role == "Route":
        return "loom"
    if u.role == "Normal" and u.owner == "M" and v.role == "Ply":
        return "ports"
    if u.role in audit.SOL and v.role in audit.SOL:
        if u.role in audit.RIGID and v.role in audit.RIGID:
            return "rigid"
        return "motion" if "Motion" in (u.role, v.role) else "modules"
    if v.role == "Ply" and u.role in audit.SOL:
        if v.owner in COVER[1:] or v.owner[:2] in ("CA", "CB", "CC", "CD"):
            return "shell"
        if v.owner == "F01":
            return "face"
        if u.role == "Cable":
            return "cable_mount"


def pairs(m):
    counts = Counter()
    hits = []
    candidates = defaultdict(list)
    live = [q for q in m.ps if q.role != "Service"]
    for u, v, lower, over in audit.pairs(live):
        counts["pairs"] += 1
        if over:
            counts["booleans"] += 1
            vol = audit.common(u, v)
            if vol > eps:
                why = special(m, u, v)
                counts[why or "clash"] += 1
                hits.append([u.tag, v.tag, round(vol, 6), why])
                if not why:
                    print("CLASH", hits[-1], flush=True)
        if lower < 8:
            cat = classify(m, u, v)
            if cat:
                candidates[cat].append((lower, u, v))
    print(counts, flush=True)
    result = {}
    for cat, checks in candidates.items():
        best = math.inf
        for lower, u, v in sorted(checks, key=lambda row: row[0]):
            if lower >= best - eps:
                break
            d = audit.distance(u, v)
            if d < best:
                best = d
                result[cat] = [round(d, 5), u.tag, v.tag]
    print("min", result, flush=True)
    return dict(
        counts=counts,
        minimum=result,
        intersections=hits,
        connected=previous.connectivity(p, hits),
    )


def optics(m):
    ps = [q for q in m.ps if q.role == "Ply"]
    out = []
    for tag, xy, r, z in [
        ("L01", a.led_xy(p), 3.75, 2.5),
        ("A01", a.sound_xy(p), 0.8, 2.9),
    ]:
        for x, y in xy:
            ray = a.Part(tag, "Test", 1, a.disk(x, y, r, -1, z), "")
            hits = [audit.common(ray, u) for u in ps if bbox(ray, u)]
            assert max(hits + [0]) < eps
            out.append([tag, x, y, r, z])
    return out


def bbox(u, v):
    return bool(np.max(np.maximum(u.lo - v.hi, v.lo - u.hi)) < -eps)


def movement(m):
    j = pos["J-L"]
    center = Point(j.x, j.y)
    window = Polygon(m.boards["JLM"].region.interiors[0])
    mask_r = window.boundary.distance(center)
    core = next(q for q in m.ps if q.tag == "J-L/Body.2")
    fixed = box(*core.lo[:2], *core.hi[:2])
    assert window.contains(fixed)
    t0 = replace(
        sections.Travel(),
        cap=I["stick_cap_d"],
        angle=I["tilt_deg"],
        press=I["push"],
        skirt=I["skirt_d"],
    )

    def gaps(travel, dz=0):
        ans = {}
        for id, r in [
            ("F01", p.hole),
            ("JLC", I["stick_lip"]),
            ("JLM", mask_r),
        ]:
            b = m.boards[id]
            if id != "JLM":
                vals = sections.radii(j.z, b.z, b.z + t, travel, dz)
                radius = None if vals is None else max(v or 0 for v in vals)
            else:
                # 后侧 h<0。裙锥生成线两端取距枢轴较大者；轴、帽经最小投影检验。
                h = j.z - travel.pivot + travel.press - b.z + dz
                assert h < 0
                low, high, r0, r1 = travel.segments()[0]
                bound = max(
                    math.hypot(low - travel.pivot, r0),
                    math.hypot(high - travel.pivot, r1),
                )
                for low, high, r0, r1 in travel.segments()[1:]:
                    theta = math.radians(travel.angle)
                    assert (low - travel.pivot) * math.cos(theta) - max(
                        r0, r1
                    ) * math.sin(theta) > h
                radius = math.sqrt(max(0, bound**2 - h**2))
            ans[id] = dict(
                radius=radius,
                gap=None if radius is None else r - radius,
                z=[b.z, b.z + t],
            )
        return ans

    data = gaps(t0)
    guard = gaps(t0, Q["lip_guard"])
    # 只增加需要的轴向运动余量。比较方窗与四个局部圆弧，按实际弦取最小距离。
    trials = []
    a0 = I["mask_width"] / 2
    square = box(j.x - a0, j.y - a0, j.x + a0, j.y + a0)
    pupil = center.buffer(I["stick_lip"], quad_segs=512)
    for r in sorted({a0, 11.5, 11.6, 11.7, 11.75, 11.8, 11.85, 11.9, I["mask_relief"]}):
        candidate = square.union(center.buffer(r, quad_segs=24))
        shortest = min(
            np.linalg.norm(np.diff(candidate.exterior.coords, axis=0), axis=1)
        )
        plots = {}
        for ang in (0, 20, 25, 35):
            disc = center.buffer(
                t0.skirt / 2 * math.cos(math.radians(ang)), quad_segs=512
            )
            plots[ang] = (
                pupil.intersection(candidate).difference(fixed).difference(disc).area
            )
        trials.append(
            dict(
                r=r,
                added_area=candidate.area - square.area,
                shortest_edge=shortest,
                guard=candidate.boundary.distance(center) - guard["JLM"]["radius"],
                pcb_frontal_upper_mm2=plots,
            )
        )
        if r == I["mask_relief"]:
            assert candidate.symmetric_difference(window).area < 1e-6
    print("sweep", data, guard, flush=True)
    for row in [data, guard]:
        assert all(z["gap"] > 0 for z in row.values())
    tests = []
    for tilt, angle, press in [
        (0, 0, 1.5),
        (25, 0, 1.5),
        (35, 0, 0),
        (35, 0, 1.5),
        (35, 90, 1.5),
        (35, 45, 1.5),
        (35, 135, 1.5),
    ]:
        for i, k in enumerate(c.source("J")["Body"][2:5], 3):
            pivot = t0.pivot
            s = k.rotate((0, 0, pivot), (0, 1, pivot), tilt).rotate(
                (0, 0, 0), (0, 0, 1), angle
            )
            q = a.Part(
                "J-L", "Check", i, a.transform(j, s.translate((0, 0, -press))), ""
            )
            chk = {
                r.tag: audit.common(q, r)
                for r in m.ps
                if (
                    r.owner in ("F01", "JLC", "JLM", "JLB1", "JLB2")
                    or r.tag == "J-L/Body.2"
                )
                and bbox(q, r)
            }
            assert all(v < eps for label, v in chk.items() if label != "J-L/Body.2")
            tests.append(dict(tilt=tilt, az=angle, push=press, solid=i, overlap=chk))
    sweep = []
    for cap, skirt, tilt, push, pivot, total in product(
        (13.8, 14.8, 15.8, 19.8),
        (24.8, 25.8, 26.8),
        (25, 30, 35, 40),
        (1, 1.5, 2),
        (12.5, 13, 13.5),
        (28.6, 29.5),
    ):
        trial = replace(
            t0, cap=cap, skirt=skirt, angle=tilt, press=push, pivot=pivot, total=total
        )
        limits = [item["gap"] for item in gaps(trial).values()]
        sweep.append([cap, skirt, tilt, push, pivot, total, *limits])
    valid = sum(all(q is not None and q > 0 for q in row[-3:]) for row in sweep)
    keys = {}
    for k, (x, y) in p.targets().items():
        cap = next(q for q in m.ps if q.tag == k + "/Body.4")
        assert np.allclose((cap.lo + cap.hi)[:2] / 2, [x, y])
        gap = I["button_radius"] - I["button_d"] / 2
        foot = m.boards[m.groups[k] + "R"]
        keys[k] = dict(
            center=[x, y],
            radial=gap,
            rest=I["button_height"] - p.kz,
            pressed=I["button_height"] - p.kz - I["key_stroke"],
            solder_gap=foot.z - p.kz - I["solder"],
        )
        assert min(keys[k]["pressed"], gap, keys[k]["solder_gap"]) > 0
    dump(
        "motion.json",
        mask_trials=trials,
        mask_core_gap=fixed.distance(window.boundary),
        mask_inscribed=mask_r,
        assumption=asdict(t0),
        nominal=data,
        guard=guard,
        guard_mm=Q["lip_guard"],
        tests=tests,
        buttons=keys,
        grid_columns=[
            "cap",
            "skirt",
            "angle",
            "press",
            "pivot",
            "total",
            "panel",
            "collar",
            "mask",
        ],
        grid=sweep,
        positive=valid,
    )
    return [valid, len(sweep)]


def footprint(m, q):
    if q.role == "Ply":
        b = m.boards[q.owner]
        if b.plane == "XY":
            return b.region
        if b.id == "S02":
            return box(*q.lo[:2], *q.hi[:2])  # 后抽不借用端口
    if q.role == "Screw":
        return Point(q.lo[:2] / 2 + q.hi[:2] / 2).buffer(F["shaft_d"] / 2, quad_segs=64)
    if q.role == "Nut":
        center = ((q.lo + q.hi) / 2)[:2]
        return hexagon(*center, F["nut_af"]).difference(
            Point(center).buffer(F["shaft_d"] / 2, quad_segs=64)
        )
    if q.tag == "L01/Body.1":
        face = min(q.solid.Faces(), key=lambda f: f.Center().z)
        return union(
            [
                Polygon([pt[i].toTuple()[:2] for i in tri])
                for pt, tris in [face.tessellate(0.001)]
                for tri in tris
            ]
        )
    if q.role in ("Body", "Connector", "Cable", "Pad") and all(
        edge.geomType() == "LINE" for edge in q.solid.Edges()
    ):
        return sh.MultiPoint([v.toTuple()[:2] for v in q.solid.Vertices()]).convex_hull
    if (
        q.tag == "A01/Body.2"
        or q.role == "Body"
        and q.owner.startswith("J-")
        and 3 <= q.index <= 5
        or q.role == "Body"
        and q.owner in c.d.CAPS
        and 3 <= q.index <= 4
    ):
        return Point(((q.lo + q.hi) / 2)[:2]).buffer(
            (q.hi[0] - q.lo[0]) / 2 + 0.001, quad_segs=96
        )
    return box(*q.lo[:2], *q.hi[:2])


def service(m):
    # 盖钉及键托中钉先轴向取出。头部在座面外侧，只考核贯通轴和上方工具空间。
    order = ["Back", "Wires", "ME", "J-L", "J-R", "D01", "K1", "K2", "L01", "A01"]
    fixed = list(m.live)
    shapes = {q.tag: footprint(m, q) for q in fixed}
    steps = []
    for group in order:
        gone = [q for q in fixed if m.groups[q.owner] == group]
        fixed = [q for q in fixed if m.groups[q.owner] != group]
        hits = []
        count = 0
        risks = []
        tools = []
        if group != "Wires":
            for u in gone:
                for v in fixed:
                    count += 1
                    if v.hi[2] <= u.lo[2] + eps or any(
                        np.maximum(u.lo - v.hi, v.lo - u.hi)[:2] >= -eps
                    ):
                        continue
                    fn = shapes[v.tag]
                    area = shapes[u.tag].intersection(fn).area
                    if area > eps:
                        hits.append((u.tag, v.tag, round(area, 5)))
                if u.role == "Screw" and group in ("Back", "K1", "K2"):
                    x, y = ((u.lo + u.hi) / 2)[:2]
                    tool = a.Part(
                        u.owner, "Tool", 1, a.disk(x, y, 2.5, u.hi[2], 60), ""
                    )
                    tools.extend(
                        q.tag
                        for q in fixed + gone
                        if bbox(tool, q) and audit.common(tool, q) > eps
                    )
            for u in m.ps:
                if u.role != "Service" or m.groups[u.owner] != group:
                    continue
                for v in fixed + gone:
                    if u.owner == v.owner or not bbox(u, v):
                        continue
                    vol = audit.common(u, v)
                    if vol > eps:
                        risks.append([u.tag, v.tag, round(vol, 4)])
        print(
            "withdraw",
            group,
            count,
            hits[:9],
            "blocked plugs/maintenance envelopes",
            len(risks),
            "tool",
            tools,
            flush=True,
        )
        steps.append(
            dict(group=group, pairs=count, sweep_hits=hits, service=risks, tool=tools)
        )
    return steps


def main(m=None):
    m = m or Project()
    motion = movement(m)
    withdrawal = service(m)
    dump("service.json", steps=withdrawal)
    raw = pairs(m)
    dump(
        "validation.json",
        **raw,
        windows=optics(m),
        motion_grid=motion,
        stats=previous.stats(
            p, [replace(q, color=a.WOOD) if q.role == "Ply" else q for q in m.ps]
        ),
        AA_scan=previous.sensitivity(
            p, [q for q in m.ps if q.owner not in ("F01", "DR1", "DR2", "DR1G", "DR2G")]
        ),
    )
    assert raw["counts"]["clash"] == 0
    assert not any(r["sweep_hits"] or r["tool"] for r in withdrawal)
    print("T61 cross-assembly OK")


if __name__ == "__main__":
    main()
