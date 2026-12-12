"""T47 · 角柱与背板的名义净截面及偏移敏感性。NOT FOR FABRICATION。"""

from math import pi, sqrt
import numpy as np
from unit import FINAL as p, CHAMFER, assembly, a, audit, dump


def section(h):
    # 方形扣四个等腰直角三角形与中心圆，x、y 同值。
    cut = 4 * (9 * h**2 / 2 - h**3 + h**4 / 12)
    return dict(
        net_area_mm2=36 - 2 * h * h - pi * 1.5**2,
        Ix_Iy_mm4=6**4 / 12 - cut - pi * 1.5**4 / 4,
        ligament_mm=min(3, (6 - h) / sqrt(2)) - 1.5,
    )


def run():
    ps = assembly(p)
    rim = next(q for q in ps if q.tag == "Frame/Shell.1")
    posts = [q for q in ps if q.role == "Boss"]
    screws = [q for q in ps if q.role == "Fastener"]
    internal = [
        q
        for q in ps
        if q.owner not in ("Back", "Face", "Frame")
        and q.role in ("Body", "Connector", "Cable", "Route", "Motion", "Normal")
    ]
    checks = []
    for q, s in zip(posts, screws):
        center = (q.hi + q.lo) / 2
        assert np.linalg.norm(center[:2] - (s.hi + s.lo)[:2] / 2) < 1e-5
        assert audit.common(q, rim) < 1e-6
        near = min(
            (audit.distance(q, k), k.tag)
            for k in internal
            if max(np.maximum(q.lo - k.hi, k.lo - q.hi)) < 18
        )
        assert near[0] >= 2
        checks.append(
            dict(
                post=q.tag,
                shaft=s.tag,
                x=center[0],
                y=center[1],
                nearest=near,
                rim=audit.distance(q, rim),
                radial=audit.distance(q, s),
            )
        )
        print(checks[-1], flush=True)
    vals = []
    for d in (0, 0.05, 0.10, 0.20, 0.30, 0.50):
        q = posts[1]
        wire = next(k for k in internal if k.tag == "Left/Cable.1")

        def shift(u, v):
            return a.Part("Frame", "Shift", 1, q.solid.translate((u, v, 0)), "")

        # 分别朝外角和上方线束扰动。同一局部理想体，未使螺钉跟随。
        outer = shift(-d / sqrt(2), d / sqrt(2))
        inner = shift(0, -d)
        vals.append(
            dict(
                error=d,
                rim_gap=audit.distance(outer, rim),
                wire_gap=audit.distance(inner, wire),
                screw_radial_budget=0.15 - d,
                wall_thickness_if_bore_shifts=1.5 - d,
            )
        )
    dump(
        "section-check.json",
        nominal=checks,
        offsets=vals,
        square=section(0),
        clipped=section(CHAMFER),
        strength_MPa=None,
        fastener_retention_N=None,
    )
    print(vals, section(0), section(CHAMFER))


if __name__ == "__main__":
    run()
