"""T44 • NOT FOR FABRICATION • 六类 STEP 与新增结构逐实体复算。"""

import hashlib, sys
from collections import Counter
from unittest.mock import patch
from concept import (
    PLANS,
    MARK,
    OUT,
    d,
    a,
    assembly,
    paths,
    write,
    Part,
    disk,
)
import audit
import build as old
from sections import profile, radii
from solve import sensitivity
import numpy as np


def exact_face(p, ps):
    """只对 J 与面板界面，按完整轴向带作更紧的连续外包，不更改 Sol 库。"""
    face = [q for q in ps if q.owner == "Face"]
    result = []
    for name in ("J-L", "J-R"):
        j = p.poses()[name]
        for z, Z in ((0, p.lip_z), (p.lip_z, d.WALL), (d.WALL, p.back_z)):
            vals = radii(j.z, z, Z, guard=0.5)
            assert vals
            r = max(u or 0 for u in vals)
            slab = Part(name, "Section", 1, disk(j.x, j.y, r, z, Z), "")
            samples = {q.tag: audit.common(slab, q) for q in face}
            assert max(samples.values()) <= audit.EPS
            result.append(dict(owner=name, Z=[z, Z], radii=vals, volume_mm3=samples))
        # 回中后穿过前板和窄圈的轴向投影，最大取整段裙底半径。
        s = Part(name, "Withdrawal", 1, disk(j.x, j.y, 12.9, -1, p.back_z + 1), "")
        assert all(audit.common(s, q) <= audit.EPS for q in face)
    assert all(z["clearance"] >= 0.6 for z in profile(p, guard=0.5))
    return result


def build(p):
    print(p.code, MARK, flush=True)
    ps = assembly(p)
    assert all(q.solid.isValid() and q.solid.Volume() > 0 for q in ps)
    ps.sort(key=lambda q: q.owner == "Face" and q.role == "Shade")
    old.face_check(p, ps)
    assert len(p.poses()) == 15 and not p.battery
    for key in d.CAPS:
        cap = next(q for q in ps if q.tag == key + "/Body.4")
        assert abs(cap.lo[2] + 2.5) < 1e-5
    proof = exact_face(p, ps)
    raw = audit.run(ps, True)
    report = dict(raw_counts=dict(raw["counts"]), section_proof=proof)
    for row in raw["intersections"]:
        if row[3] is None:
            u, v = sorted(row[:2])
            assert u in ("Face/Shell.1", "Face/Shade.1", "Face/Shade.2")
            assert v in {
                j + "/Motion." + i for j in ("J-L", "J-R") for i in ("1", "2", "3")
            }
            row[3] = "Sol 整段圆柱，见 section_proof 连续带复核"
            raw["counts"]["clash"] -= 1
            raw["counts"]["refined"] += 1
    assert raw["counts"]["clash"] == 0
    report.update(raw)
    report["reachability"] = old.connectivity(p, raw["intersections"])
    report["maintenance"] = audit.maintenance(p, ps)
    for rec in report["maintenance"]:
        assert not rec["withdrawal"]["hits"], rec["withdrawal"]
    report["minimum_mm"], report["external_below_2"] = audit.clearances(ps)
    report["minimum_mm"]["coarse_face"] = report["minimum_mm"].pop("face")
    report["J_face"] = profile(p)
    report["other_face"] = min(
        (round(audit.distance(u, v), 5), u.tag, v.tag)
        for u in ps
        if u.owner == "Face"
        for v in ps
        if v.owner != "Face"
        and v.role in ("Body", "Motion", "Normal")
        and not (v.owner.startswith("J-") and v.role == "Motion")
        and not audit.exception(u, v)
        and np.max(np.maximum(u.lo - v.hi, v.lo - u.hi)) < 0.5
    )
    print(p.code, report["minimum_mm"], report["other_face"], flush=True)
    report["AA_scan"] = sensitivity(p, ps)
    report["parts"] = Counter(q.role for q in ps)
    stats = old.stats(p, ps)
    # J 横移后计算真正的同侧最远键距。
    j = p.poses()["J-L"]
    stats.update(
        reach=max(
            float(np.hypot(x - j.x, y - j.y))
            for k, (x, y) in p.targets().items()
            if k in d.KEYS[0]
        ),
        cap_gap=p.radius * 2**0.5 - d.DIMS["K"]["cap_diameter"],
        overall_z=p.t + 29.5 - j.z,
        measured_trim_mass=None,
    )
    report.update(stats=stats, assembly=p.export(), paths=paths(p, ps))
    with patch.object(a, "OUT", OUT):
        report["step_solids"] = a.export_step(p, ps)
    report["step_sha256"] = hashlib.sha256(
        (OUT / (p.code + ".step")).read_bytes()
    ).hexdigest()
    write(p.code + "-audit.json", **report)
    print(p.code, stats, report["step_solids"], "STEP OK", flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for key in sys.argv[1:] or PLANS:
        build(PLANS[key])
