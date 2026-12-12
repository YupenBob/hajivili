"""装配、复算及 STEP 回读。脚本仅生成评审文件。NOT FOR FABRICATION。"""

import hashlib
import sys
from collections import Counter, defaultdict

import numpy as np

from assembly import BIRCH, END, WOOD, assembly, disk, export_step, led_xy, sound_xy
from audit import Part, clearances, common, maintenance, run
from design import AREA, CAPS, ITEM, KEYS, MARK, OUT, PLANS, WALL, compare
from routing import paths
from solve import sensitivity, write


def connectivity(p, hits):
    # 每个端口至对应干线必须有实际正体积接续。用相交图，不用线条外观判断。
    graph = defaultdict(set)
    for a, b, volume, reason in hits:
        if reason in ("同束合流", "本束端接", "开关接续"):
            graph[a].add(b)
            graph[b].add(a)

    def visit(node):
        seen = set()
        todo = [node]
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo.extend(graph[n] - seen)
        return seen

    reach = {}
    for start in [k + "/Cable.2" for k in KEYS[0] + KEYS[1]]:
        assert "E01/Cable.1" in visit(start), start
        reach[start] = "E01/Cable.1"
    for start in (
        "J-L/Cable.2",
        "J-R/Cable.2",
        "D01/Cable.1",
        "A01/Cable.1",
        "L01/Cable.2",
        "E01/Cable.2",
    ):
        banks = sorted(tag for tag in visit(start) if tag.startswith("M/Cable"))
        assert banks, start
        reach[start] = banks
    if p.battery:
        assert "M/Normal.1" in visit("P01/Connector.1")
        reach["P01/Connector.1"] = "M/Normal.1"
    return reach


def stats(p, ps):
    wood = [q for q in ps if q.color in (WOOD, BIRCH, END)]
    vol = sum(q.solid.Volume() for q in wood)
    centre = np.array([p.mid, p.h / 2, p.t / 2])
    wood_cg = (
        sum(q.solid.Volume() * np.array(q.solid.Center().toTuple()) for q in wood) / vol
    )

    # R1 相同情景，木件用实际 CAD 体积与体积中心，P 的 100 g 仅为惰性配重。
    def mass(i, weight=0):
        cases = [
            (vol * (0.35, 0.5, 0.65)[i] / 1000, wood_cg),
            ((10, 18, 26)[i], centre),
        ]
        for name, q in p.poses().items():
            m = (
                weight
                if name == "P01"
                else compare.MASS[q.model if q.model in ("J", "K") else name][i]
            )
            z = q.z + (-1 if q.front else 1) * ITEM[q.model]["bbox_mm"]["max"][2] / 2
            cases.append((m, np.array([q.x, q.y, z])))
        total = sum(m for m, _ in cases)
        cg = sum(m * xyz for m, xyz in cases) / total
        return {
            "g": round(total, 2),
            "xyz": cg.round(2).tolist(),
            "delta": (cg - centre).round(2).tolist(),
        }

    return {
        "volume_cm3": p.w * p.h * p.t / 1000,
        "face_mm2": p.w * p.h,
        "active_pct": round(100 * AREA / (p.w * p.h), 3),
        "projected_pitch": round(p.radius * 2**0.5, 3),
        "reach": p.h - p.joy - p.inset + p.radius,
        "wood_area_eq_mm2": round(vol / WALL, 2),
        "wood_count": len(wood),
        "wood_cg": wood_cg.round(2).tolist(),
        "mass_cases": [mass(i, 100 if p.battery else 0) for i in range(3)],
        "no_ballast": mass(1),
        "measured_mass": None,
        "measured_cg": None,
    }


def face_check(p, ps):
    face = next(q for q in ps if q.owner == "Face")
    for name, xys, r in [("LED", led_xy(p), 3.75), ("A01", sound_xy(p), 0.8)]:
        for i, (x, y) in enumerate(xys):
            assert common(Part(name, "ray", i, disk(x, y, r, -1, 3), ""), face) < 1e-6
    for name, (x, y) in p.targets().items():
        cap = next(
            q for q in ps if q.owner == name and q.role == "Body" and q.index == 4
        )
        assert (
            np.allclose((cap.lo + cap.hi)[:2] / 2, [x, y]) and cap.color == CAPS[name]
        )
    aa = next(q for q in ps if q.tag == "D01/Normal.1")
    assert np.allclose((aa.lo + aa.hi)[:2] / 2, [p.mid, p.h / 2])
    assert len(led_xy(p)) == 3 and len(sound_xy(p)) == 11


def build(p):
    print(p.code, MARK, flush=True)
    ps = assembly(p)
    assert all(q.solid.isValid() and q.solid.Volume() > 0 for q in ps)
    face_check(p, ps)
    report = run(ps, True)
    assert not report["counts"]["clash"]
    report["reachability"] = connectivity(p, report["intersections"])
    report["maintenance"] = maintenance(p, ps)
    assert not any(
        rec.get("opening", rec.get("withdrawal"))["hits"]
        for rec in report["maintenance"]
    )
    report["minimum_mm"], report["external_below_2"] = clearances(ps)
    print(p.code, report["minimum_mm"], report["external_below_2"], flush=True)
    report["AA_scan"] = sensitivity(p, ps)
    report["parts"] = Counter(q.role for q in ps)
    report["stats"] = stats(p, ps)
    report["assembly"] = p.export()
    report["paths"] = paths(p)
    report["step_solids"] = export_step(p, ps)
    report["step_sha256"] = hashlib.sha256(
        (OUT / (p.code + ".step")).read_bytes()
    ).hexdigest()
    write(p.code + "-audit.json", **report)
    print(p.code, report["stats"], report["step_solids"], "STEP OK", flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for code in sys.argv[1] if len(sys.argv) > 1 else PLANS:
        build(PLANS[code])
