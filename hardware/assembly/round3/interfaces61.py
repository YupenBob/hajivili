"""T61 • 接合区双侧截面积与锁母转动上限。NOT FOR FABRICATION"""

from core import dump, F, Q
from assembly61 import Project
import math
import numpy as np


def evaluate(m):
    evidence = []
    for a in m.contacts:
        pad = next(q for q in m.live if q.owner == a["id"])
        probe = 0.01
        sides = []
        for sign in [-1, 1]:
            z = a["z"][int(sign > 0)]
            adj = {}
            tip = pad.solid.translate((0, 0, sign * probe))
            for v in m.live:
                if v.role not in ("Ply", "Body"):
                    continue
                if min(v.hi[2], z + probe) - max(v.lo[2], z - probe) < probe * 0.95:
                    continue
                if any(
                    np.minimum(pad.hi[:2], v.hi[:2]) - np.maximum(pad.lo[:2], v.lo[:2])
                    <= 1e-6
                ):
                    continue
                area = tip.intersect(v.solid).Volume() / probe
                if area > 1e-6:
                    adj[v.tag] = round(area, 5)
            sides.append(adj)
        ratio = min(sum(q.values()) for q in sides) / a["area"]
        evidence.append(
            dict(
                id=a["id"],
                target=a["target"],
                area=a["area"],
                front=sides[0],
                back=sides[1],
                ratio=ratio,
            )
        )
    print(
        "pad checks",
        len(evidence),
        "min",
        min(a["ratio"] for a in evidence),
        flush=True,
    )
    for a in evidence:
        if a["ratio"] < 0.999:
            print(a)
    limit = F["nut_af"] / math.cos(math.pi / 6)
    trial = [
        dict(
            kerf=k, pocket_af=F["trap_af"] + k, free_rotation=F["trap_af"] + k >= limit
        )
        for k in Q["kerf"]
    ]
    dump(
        "interfaces.json",
        probe=probe,
        pads=evidence,
        nut_diagonal=limit,
        trap_limit=limit - F["trap_af"],
        rotation=trial,
        torque=None,
        cycle_count=None,
        shear=None,
        pad_material=None,
    )
    assert all(
        a["ratio"] > 0
        and any(k.split("/")[0] == a["target"] for k in [*a["front"], *a["back"]])
        for a in evidence
    )


if __name__ == "__main__":
    evaluate(Project())
