"""T44 • 任意方位连续截面 • mm • NOT FOR FABRICATION。
h 为沿板法线从枢轴向前的高度，加回下压。s 是未转动时同一基准的轴向坐标。
"""

from dataclasses import asdict, dataclass, replace
from math import atan2, cos, hypot, radians, sin, sqrt
from concept import d, PLANS, WALL, write, source


@dataclass(frozen=True)
class Travel:
    pivot: float = d.ITEM["J"]["motion_parameters"]["pivot_local_mm"][2]
    angle: float = 35
    press: float = 1.5
    top: float = d.ASSUME["A-J-03"]
    crown: float = d.ASSUME["A-J-04"]
    cap: float = d.ASSUME["A-J-05"]
    cap_h: float = d.ASSUME["A-J-06"]
    total: float = d.ASSUME["A-J-01"]
    shaft: float = d.ASSUME["A-J-07"]
    skirt: float = d.DIMS["J"]["skirt_diameter"]

    def segments(self):
        # 帽外圆柱含倒角。裙锥随枢转，静止情况包含在内。
        return [
            (13, self.top, self.skirt / 2, self.crown / 2),
            (self.top, self.total - self.cap_h, self.shaft / 2, self.shaft / 2),
            (self.total - self.cap_h, self.total, self.cap / 2, self.cap / 2),
        ]


def maximum(segment, t, h0, h1):
    """连续全角与下压，正 h 区域，允许 pivot 在裙底附近变化。
    轮缘任意点可达高度区间包含同一轴截面内部各点，故取轮缘。
    对 s 分段，在各段端点计算上界，避免角度网格漏检。
    """
    low, high, r0, r1 = segment
    lo, hi = low - t.pivot, high - t.pivot
    assert 0 <= h0 <= h1 and hi > lo and t.angle < 90
    k = (r1 - r0) / (hi - lo)
    b = r0 - lo * k
    sn, cs = sin(radians(t.angle)), cos(radians(t.angle))
    test = [lo, hi, 0.0]
    # h_min = min(s cosθ − R sinθ)，本区间内最小值在 θ=A。
    assert min(s * sn + (k * s + b) * cs for s in [lo, hi]) > 0

    def root(u, v):
        if abs(u) > 1e-12:
            test.append(-v / u)

    for h in [h0, h1]:
        root(cs - k * sn, -b * sn - h)
    # h_max 的两支及转换点
    root(cs + k * sn, b * sn - h0)
    root(k * cs - sn, b * cs)
    disc = (1 + k * k) * h0 * h0 - b * b
    if disc >= 0:
        for sign in [-1, 1]:
            test.append((-k * b + sign * sqrt(disc)) / (1 + k * k))
    best = None
    for s in test:
        if not lo - 1e-9 <= s <= hi + 1e-9:
            continue
        R = k * s + b
        top = hypot(s, R) if atan2(R, s) <= radians(t.angle) else s * cs + R * sn
        h = max(h0, s * cs - R * sn)
        if h > min(top, h1) + 1e-9:
            continue
        rho = sqrt(max(0.0, s * s + R * R - h * h))
        if best is None or rho > best:
            best = rho
    return best


def radii(jz, z, Z, t=Travel(), guard=0):
    h0 = jz - t.pivot - Z - guard
    h1 = jz - t.pivot - z + t.press + guard
    # 扰动若进入固定方体区，单独判失效，不外推正 h 公式。
    if h0 < -1e-8:
        return None
    return [maximum(seg, t, max(0, h0), h1) for seg in t.segments()]


def zones(p):
    return [
        ("panel", 0, WALL, p.hole),
        ("throat", p.lip_z, WALL, p.lip),
        ("flange", WALL, p.back_z, p.flange),
    ]


def profile(p, t=Travel(), guard=0):
    out = []
    for label, z, Z, bore in zones(p):
        r = radii(p.jz, z, Z, t, guard)
        req = max(v or 0 for v in r) if r else None
        out.append(
            dict(
                zone=label,
                Z=[z, Z],
                bore_R=bore,
                sweep_R=r,
                clearance=bore - req if r else None,
            )
        )
    return out


def refinements(p):
    """开口预算、正视漏光上界与 Sol 实体倾转的独立抽查。"""
    from math import asin, ceil, pi
    from concept import assembly, Part, transform
    import audit

    t = Travel()
    vals = profile(p, t, guard=0.5)
    # 单边另留 0.60，按 0.05 向上圆整。台阶宽和套合另验。
    lip_min = max(v or 0 for v in vals[1]["sweep_R"]) + 0.6
    assert abs(ceil(lip_min * 20) / 20 - p.lip) < 1e-6

    # 暗片内边 11.2、实体方体 11；圈口半径 < 排针让位边 13.7。
    # 两个正方形之差在孔内是四条不相交的窄带，减去裙底保证覆盖的圆盘。
    def strips(r):
        def area(x):
            x = min(r, x)
            return 0.5 * (x * sqrt(max(0, r * r - x * x)) + r * r * asin(x / r))

        return 8 * (area(11.2) - area(11))

    sight = []
    for angle in (0, 20, 25, 35):
        minor = t.skirt / 2 * cos(radians(angle))
        sight.append(
            dict(
                deg=angle,
                uncovered_before_mask_upper_mm2=pi * (p.lip**2 - minor**2),
                pcb_after_mask_upper_mm2=strips(p.lip) - strips(minor),
            )
        )
    # 不缩短任何行程。原始芯体是实心占位，保留内部重叠以说明实物待核。
    ps = assembly(p)
    j = p.poses()["J-L"]
    obs = [
        q
        for q in ps
        if q.tag in ("Face/Shell.1", "Face/Shade.1", "J-L/Mask.1", "J-L/Body.2")
    ]
    checks = []
    for tilt, az, press in [
        (0, 0, 0),
        (0, 0, 1.5),
        (25, 0, 1.5),
        (35, 0, 0),
        (35, 45, 1.5),
        (35, 90, 1.5),
    ]:
        for index, body in enumerate(source("J")["Body"][2:5], 3):
            s = body.rotate((0, 0, t.pivot), (0, 1, t.pivot), tilt).rotate(
                (0, 0, 0), (0, 0, 1), az
            )
            part = Part(
                "J-L", "Pose", index, transform(j, s.translate((0, 0, -press))), ""
            )
            volume = {q.tag: audit.common(part, q) for q in obs}
            assert all(v < audit.EPS for k, v in volume.items() if k != "J-L/Body.2")
            checks.append(
                dict(deg=tilt, azimuth=az, press=press, body=index, common_mm3=volume)
            )
    return dict(
        min_R_at_pose=lip_min,
        rounded_R=p.lip,
        axial_guard=0.5,
        radial_budget=0.6,
        mask_sight=sight,
        spot_tests=checks,
    )


def report(p):
    nominal = Travel()
    orig = source("J")["Body"][2:5]
    for q, (z, Z, R, S) in zip(orig, nominal.segments()):
        b = q.BoundingBox()
        assert max(abs(b.zmin - z), abs(b.zmax - Z), abs(b.xmax - max(R, S))) < 1e-5

    def scan(t):
        return dict(
            params=asdict(t), nominal=profile(p, t), axial_guard=profile(p, t, 0.5)
        )

    trials = {
        str(k) + "=" + str(x): scan(replace(nominal, **{k: x}))
        for k, xs in dict(
            angle=[20, 25, 40],
            press=[0.5, 1, 2],
            pivot=[12.5, 13.5],
            cap=[13.8, 15.8, 19.8],
            total=[28.6],
            skirt=[24.8, 26.8],
            crown=[12, 16],
            top=[18, 21],
            cap_h=[3.5, 6],
            shaft=[5, 7],
        ).items()
        for x in xs
    }
    trials["combined"] = scan(
        replace(nominal, cap=15.8, cap_h=6, total=28.6, angle=35, skirt=26.8)
    )
    cases = []
    for n in range(32, 41):
        q = replace(p, jz=n / 2)
        cases.append(
            dict(
                jz=q.jz,
                protrusion=nominal.total - q.jz,
                sections=profile(q),
                pot_gap=q.jz - nominal.pivot - p.back_z,
            )
        )
    # 返回投影中的最大未覆盖径向带。裙底圆倾斜成椭圆，短半轴 R cos A。
    view = []
    for angle in [0, 20, 25, 35]:
        projected = nominal.skirt / 2 * cos(radians(angle))
        view.append(
            dict(
                deg=angle,
                skirt_minor_R=projected,
                V=18 - projected,
                panel=p.hole - projected,
                lip=p.lip - projected,
            )
        )
    grid = [
        dict(
            z=i / 20,
            still=radii(p.jz, i / 20, i / 20, Travel(angle=0, press=0)),
            full=radii(p.jz, i / 20, i / 20),
        )
        for i in range(-20, 81)
    ]
    write(
        "sections.json",
        layout=p.code,
        measured=None,
        segments=nominal.segments(),
        baseline_jz18=radii(18, 0, 2),
        design=scan(nominal),
        heights=cases,
        radial_view=view,
        sensitivity=trials,
        sections=grid,
        refinement=refinements(p),
    )
    print("J", profile(p), profile(p, guard=0.5), view, flush=True)


if __name__ == "__main__":
    report(PLANS["C14"])
