"""OCCT 布尔、间隙和分序后抽。全部距离 mm，体积 mm³。NOT FOR FABRICATION。"""

import sys
from collections import Counter, defaultdict

import cadquery as cq
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from assembly import Part, assembly, box
from design import KEYS, PLANS

EPS = 1e-6
SOL = {"Body", "Connector", "Cable", "Motion", "Normal", "Mount", "Service"}
RIGID = {"Body", "Connector"}
SHELL = {"Face", "Back", "Frame", "Hatch"}


def common(a, b):
    op = BRepAlgoAPI_Common(a.solid.wrapped, b.solid.wrapped)
    if not op.IsDone():
        raise RuntimeError((a.tag, b.tag))
    return sum(v.Volume() for v in cq.Shape.cast(op.Shape()).Solids())


def distance(a, b):
    op = BRepExtrema_DistShapeShape(a.solid.wrapped, b.solid.wrapped)
    assert op.IsDone()
    return op.Value()


def pairs(parts):
    low = np.array([a.lo for a in parts])
    high = np.array([a.hi for a in parts])
    for i, a in enumerate(parts):
        sep = np.maximum(low[i + 1 :] - a.hi, a.lo - high[i + 1 :])
        g = np.linalg.norm(sep.clip(min=0), axis=1)
        for j, b in enumerate(parts[i + 1 :]):
            if a.owner == b.owner and a.role in SOL and b.role in SOL:
                continue  # G1 本件内部
            yield a, b, g[j], sep[j].max() < -EPS


def exception(a, b):
    if a.owner == "E01" and a.role == "Mount" and b.role == "Crossrail":
        return "安装参考"
    if a.role == b.role == "Route" and a.owner == b.owner:
        return "同束合流"
    if b.role == "Route":
        a, b = b, a
    if (
        a.role == "Route"
        and b.role == "Cable"
        and (
            (
                a.owner == "Keys"
                and (
                    b.owner in KEYS[0] + KEYS[1] or (b.owner == "E01" and b.index == 1)
                )
            )
            or (
                a.owner == "Signals"
                and (
                    b.owner in ("J-L", "J-R", "A01", "L01", "D01", "M")
                    or (b.owner == "E01" and b.index == 2)
                )
            )
        )
    ):
        return "本束端接"
    if a.owner == "Power" and (
        (b.owner == "M" and b.role == "Normal" and b.index == 1)
        or (b.owner == "P01" and b.role == "Connector")
        or b.owner == "Switch"
    ):
        return "开关接续"
    if a.owner == b.owner and "Mount" in (a.role, b.role):
        return "安装参考"
    if a.owner == "Face":
        a, b = b, a
    if b.owner == "Face" and a.role == "Normal" and a.owner in ("L01", "A01"):
        return "声光窗木桥"
    return None


def run(parts, verbose=False):
    live = [q for q in parts if q.role != "Service"]
    counts = Counter()
    hits = []
    for a, b, lower, over in pairs(live):
        counts["pairs"] += 1
        if not over:
            continue
        counts["common"] += 1
        v = common(a, b)
        if v > EPS:
            why = exception(a, b)
            counts[why or "clash"] += 1
            hits.append([a.tag, b.tag, round(v, 5), why])
            if verbose and not why:
                print("!", hits[-1], flush=True)
        else:
            counts["false_positive"] += 1
    print(dict(counts), flush=True)
    return {"counts": counts, "intersections": hits}


def gap_class(a, b):
    """区分功能配合和无关件，不把接触计作负间隙。"""
    if a.owner == b.owner or exception(a, b):
        return
    if a.owner in SHELL or b.owner in SHELL:
        if b.owner in SHELL:
            a, b = b, a
        if b.owner in SHELL:
            return
        if a.owner == "Face":
            if b.role in ("Motion", "Body", "Normal"):
                return "face"
            if b.role == "Foot":
                return
        if b.role == "Normal" and b.owner == "M" and b.index < 4 and a.owner == "Frame":
            return "ports"
        if b.owner == "Switch":
            return "switch"
        return "skin"
    if a.role == "Route" or b.role == "Route":
        return "routes"
    if a.role in SOL and b.role in SOL:
        return "module"
    for owners in [set(KEYS[0] + ["Pad-L"]), set(KEYS[1] + ["Pad-R"]), {"M", "E01"}]:
        if {a.owner, b.owner} <= owners:
            return "carrier"
    return "mounts"


def clearances(parts):
    live = [q for q in parts if q.role != "Service"]
    cand = defaultdict(list)
    for a, b, lower, _ in pairs(live):
        category = gap_class(a, b)
        if category:
            cand[category].append((lower, a, b))
        if "M/Normal.4" in (a.tag, b.tag):
            cand["antenna"].append((lower, a, b))
        if a.owner != b.owner and a.role in RIGID and b.role in RIGID:
            cand["material"].append((lower, a, b))
        if (
            a.owner != b.owner
            and a.role in SOL
            and b.role in SOL
            and "Motion" in (a.role, b.role)
        ):
            cand["motion"].append((lower, a, b))
    nearest = {}
    below = []
    for cat, rows in cand.items():
        best = 1e6
        for lower, a, b in sorted(rows, key=lambda item: item[0]):
            inspect = cat in ("skin", "routes", "mounts", "module")
            if lower >= max(2 - EPS if inspect else 0, best - EPS):
                break
            d = distance(a, b)
            if d < best:
                nearest[cat] = [round(d, 4), a.tag, b.tag]
                best = d
            if inspect and d < 2 - EPS:
                below.append([round(d, 4), a.tag, b.tag])
    return nearest, sorted(below)


def maintenance(p, parts):
    # 已释放背层分支，保留所有 Sol 局部插线，预接小组连线退出，台外再拔。
    order = [
        ["Back", "Hatch"],
        ["P01"],
        ["M", "E01"],
        ["J-L"],
        ["J-R"],
        ["D01"],
        KEYS[0] + ["Pad-L"],
        KEYS[1] + ["Pad-R"],
        ["L01", "A01"],
    ]
    live = [
        q
        for q in parts
        if q.role not in ("Route", "Motion", "Normal", "Mount", "Service")
    ]
    report = []

    def test(checks, obstacles):
        hits = []
        total = bools = 0
        for a in checks:
            for b in obstacles:
                total += 1
                if np.any(np.maximum(a.lo - b.hi, b.lo - a.hi) >= -EPS):
                    continue
                bools += 1
                v = common(a, b)
                if v > EPS:
                    hits.append([a.tag, b.tag, round(v, 5)])
        return {"pairs": total, "booleans": bools, "hits": hits}

    if p.battery:
        report.append(
            {
                "group": ["Hatch"],
                "opening": test(
                    [q for q in parts if q.tag == "P01/Service.1"],
                    [q for q in live if q.owner in ("Frame", "Back")],
                ),
            }
        )
    for names in order:
        removed = [q for q in live if q.owner in names]
        if not removed:
            continue
        live = [q for q in live if q.owner not in names]
        # 后抽为各实体沿 +Z 的连续外包。已在窗内的部分后抽时对面板的投影不扩张。
        sweeps = []
        for a in removed:
            x, y, z = a.lo
            X, Y, _ = a.hi
            if a.role == "Fastener":
                # 旋出端外包沿同轴孔
                s = cq.Solid.makeCylinder(
                    (X - x) / 2, p.t + 2 - z, ((x + X) / 2, (y + Y) / 2, z)
                )
            else:
                s = box(x, X, y, Y, max(z, 2), p.t + 2)
            sweeps.append(Part(a.owner, a.role, a.index, s, a.color))
        withdrawal = test(sweeps, [q for q in live if q.owner != "Face"])
        # 对照现场直拔，额外考虑同一托架的其他模块及边壁。
        service = {}
        for name in names:
            checks = [q for q in parts if q.owner == name and q.role == "Service"]
            if checks:
                others = live + [q for q in removed if q.owner != name]
                service[name] = test(checks, others)
        report.append({"group": names, "withdrawal": withdrawal, "in_place": service})
    return report


if __name__ == "__main__":
    for code in sys.argv[1]:
        p = PLANS[code]
        ps = assembly(p)
        print(code, len(ps), flush=True)
        near, below = clearances(ps)
        print(near, len(below), below[:40], flush=True)
        for row in maintenance(p, ps):
            print(
                row["group"],
                row.get("withdrawal", row.get("opening")),
                {n: q["hits"][:12] for n, q in row.get("in_place", {}).items()},
                flush=True,
            )
