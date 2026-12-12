"""T44 • C14 固定转角族的 2 mm 临界点整机复算 • NOT FOR FABRICATION。"""

from dataclasses import replace
from concept import OUT, PLANS, assembly, write, Part
from deliver import exact_face
from gallery import load
import audit
import build as old
from search import pair


def boundary():
    limit = load(OUT / "search.json")["fixed_angle_family"]["C14"]["pcb_gap2"]
    p = replace(PLANS["C14"], radius=limit)
    ps = assembly(p)
    ps.sort(key=lambda q: q.owner == "Face" and q.role == "Shade")
    old.face_check(p, ps)
    proof = exact_face(p, ps)
    raw = audit.run(ps)
    coarse = [row for row in raw["intersections"] if not row[3]]
    assert len(coarse) == 6 and all(
        x[0].startswith(("J-L/Motion.", "J-R/Motion.")) and x[1].startswith("Face/")
        for x in coarse
    )
    reachable = old.connectivity(p, raw["intersections"])
    near, below = audit.clearances(ps)
    assert not below and near["module"][0] == 2
    maintenance = audit.maintenance(p, ps)
    assert not any(g["withdrawal"]["hits"] for g in maintenance)
    # 仅对 C14 名义键组独立扰动一个按键板，模拟帽心相对板偏差的二次补偿。
    k = {
        x.tag: x
        for x in assembly(PLANS["C14"])
        if x.tag in ("Up/Body.1", "Right/Body.1")
    }
    q = k["Up/Body.1"]
    from math import radians, cos, sin

    t = radians(p.rot[0])
    drift = []
    for mm in (-0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5):
        moved = Part(
            q.owner,
            q.role,
            q.index,
            q.solid.translate((mm * cos(t), mm * sin(t), 0)),
            q.color,
        )
        drift.append(dict(local_dx=mm, **pair(moved, k["Right/Body.1"])))
    write(
        "boundary.json",
        family="C14",
        constraint_mm=2,
        assembly=p.export(),
        raw=raw,
        proof=proof,
        reachability=reachable,
        minimum_mm=near,
        external_below_2=below,
        maintenance=maintenance,
        nominal_C14_one_board_drift=drift,
    )
    print(
        "C14 / fixed angles, radius",
        limit,
        "nearest",
        near,
        "drift",
        [(v["local_dx"], v["gap"]) for v in drift],
    )


if __name__ == "__main__":
    boundary()
