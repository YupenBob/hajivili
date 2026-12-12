"""真实接合投影、装配边界及偏差试探。T61 / mm / NOT FOR FABRICATION"""

from core import C, F, H, I, OUT, Q, S, back, dump, front, g, n, p, read, rect, t
from shapely.geometry import Polygon
from shapely.geometry import box
import math
import numpy as np
from assembly61 import Project
from itertools import product


def witness(m):
    # 在标记周围 0.8 mm 方区的四顶点和中心，检查同一邻件是否遮盖。
    # 从实际面法线跨越已定义胶层，进入邻件 0.01 mm；不借用线束。
    evidence = []
    candidates = [q for q in m.live if q.role in ("Ply", "Pad", "Body")]
    for b in m.boards.values():
        d = {"F01": 1, "F02": -1, "S01": 1, "S02": -1, "S03": 1, "S04": -1}.get(
            b.id, 1 if b.flip == "u" else -1
        )
        k = {"XY": 2, "YZ": 0, "XZ": 1}[b.plane]
        for u, v in b.marks:

            def test():
                for gap in [0, g, S["lap_gap"]]:
                    w = b.z + (t if d > 0 else 0) + d * (gap + 0.01)
                    pts = []
                    for dx, dy in [(0, 0), *product([-0.4, 0.4], repeat=2)]:
                        xyz = [u + dx, v + dy]
                        xyz.insert(k, w)
                        pts.append(xyz)
                    coords = np.array(pts)
                    lo, hi = coords.min(0), coords.max(0)
                    for q in candidates:
                        if (
                            q.owner == b.id
                            or any(lo < q.lo - 1e-6)
                            or any(hi > q.hi + 1e-6)
                        ):
                            continue
                        if all(q.solid.isInside(tuple(pt), 1e-6) for pt in pts):
                            return [q.tag, gap]

            match = test()
            evidence.append(
                dict(
                    id=b.id,
                    uv=b.uv(u, v),
                    normal="XYZ"[k] + ("+" if d > 0 else "-"),
                    mate=match,
                )
            )
            if not match:
                print("uncovered", evidence[-1], flush=True)
    dump(
        "registration.json",
        probes=evidence,
        marked_boards=len(set(q["id"] for q in evidence)),
        edges_on_mate=[b.id for b in m.boards.values() if not b.marks],
    )
    assert all(q["mate"] for q in evidence)
    print("backed", len(evidence), flush=True)


def stock_cases():
    trials = []
    for ply, bond in product(Q["ply"], Q["bond"]):
        z = ply + n * (ply + bond)
        trials.append(
            dict(
                ply=ply,
                glue=bond,
                body=z + ply,
                straight=z - ply - bond,
                fixed_wall_error=z - ply - bond - (back - front),
                back_vs_M=z - (p.mz + 25),
                collar_vs_pot=p.jz - 13 - (2 * ply + bond),
                key_pad=ply + 6 * (ply + bond) - ply - bond - p.kz,
            )
        )
    # 板厚批次系统偏差与层内散差分开，不把试探采样的比例当合格率。
    rng = np.random.default_rng(6103)
    size = 100000
    batch = rng.uniform(-0.04, 0.04, (size, 1, 1))
    spread = rng.uniform(-0.02, 0.02, (size, 4, n))
    glue = rng.uniform(-0.012, 0.012, (size, 4, n))
    offsets = (batch + spread + glue).sum(2)
    return dict(
        grid=trials,
        seed=6103,
        draws=size,
        distribution="独立均匀试探，板厚同批±0.04、片内±0.02、胶层±0.012；不含前后盖",
        percentiles=[5, 50, 95, 99],
        stack_error=np.percentile(offsets, [5, 50, 95, 99]),
        corner_range=np.percentile(np.ptp(offsets, axis=1), [5, 50, 95, 99]),
    )


def sections61(m):
    out = []
    for i in range(1, n + 1):
        b = m.boards[f"CA{i:02}"]
        ring = b.region
        holes = [Polygon(r) for r in ring.interiors]
        area = ring.intersection(box(5, 3.75, 15, 13.75)).area
        offset = 0 if not holes else holes[0].distance(ring.exterior)
        # 与旧柱同一中心与 6×6 取样方框，比较剩余材料及整体接触。
        local = ring.intersection(rect(C["x"], C["y"], 6, 6))
        mate = m.boards["F01" if i == 1 else "CA%02d" % (i - 1)]
        out.append(
            dict(
                layer=i,
                z=b.z,
                net=b.area,
                contact=ring.intersection(mate.region).area,
                ligament=offset if holes else None,
                local6=local.area,
                local10=area,
            )
        )
    return out


def tolerance(m):
    valid = read(OUT / "validation.json")
    motion = read(OUT / "motion.json")
    engraving = read(OUT / "engraving.json")
    lig = read(OUT / "search.json")["trap_ligament"]
    table = []
    for kerf, err in product(sorted(set(Q["kerf"] + [S["kerf"]])), Q["registration"]):
        # 切缝补偿为零。分别考核通孔增大与轮廓最不利单边偏差，不能相互抵销。
        table.append(
            dict(
                kerf=kerf,
                offset=err,
                clearance_no_comp=(F["clear_d"] + kerf - F["shaft_d"]) / 2 - err,
                head_land=(F["back_head_d"] - F["clear_d"] - kerf) / 2 - err,
                trap_fit=(F["trap_af"] - F["nut_af"] + kerf) / 2 - err,
                trap_wood=lig - kerf,
                mask_margin=motion["guard"]["JLM"]["gap"] - err - kerf / 2,
                screen_visible=I["screen_window_allowance"] - err - kerf / 2,
                key_radial=I["button_radius"] - I["button_d"] / 2 - err - kerf / 2,
                edge_to_ink=engraving["metrics"]["F01"]["edge"] - err - kerf / 2,
                ports=I["port_allowance"] - err - kerf / 2,
            )
        )

    def gap(cat):
        return valid["minimum"][cat][0]

    cables = [
        dict(
            growth=extra,
            route_skin=gap("loom") - extra,
            cable_skin=gap("shell") - extra,
            cable_mount=gap("cable_mount") - extra,
            antenna=gap("antenna") - extra,
            port_side=gap("ports") - extra,
        )
        for extra in Q["cable_growth"]
    ]
    # 所有平面件检查外形连通和内孔边距。腐蚀量是每侧丢料，报告断桥而非强度。
    web = []
    for b in m.boards.values():
        inner = [Polygon(r) for r in b.region.interiors]
        distances = [u.distance(b.region.exterior) for u in inner] + [
            a.distance(v) for j, a in enumerate(inner) for v in inner[:j]
        ]
        loss = []
        for k in [0.12, 0.25, 0.4, 0.5, 0.75, 1]:
            eroded = b.region.buffer(-k)
            if eroded.is_empty or eroded.geom_type != "Polygon":
                loss.append(k)
        web.append(
            dict(
                id=b.id,
                inner=min(distances, default=None),
                split_or_vanish=min(loss, default=None),
            )
        )
    print(
        "bridges",
        sorted((q["inner"], q["id"]) for q in web if q["inner"])[:4],
        [
            (q["id"], q["split_or_vanish"])
            for q in web
            if q["split_or_vanish"] and q["split_or_vanish"] <= 0.4
        ],
        flush=True,
    )
    ports = [
        dict(
            channel=q.index,
            window=list(m.ports[q.index - 1].bounds),
            clear_box=[q.lo, q.hi],
            reach=q.hi[1] - H,
            depth=H - q.lo[1],
        )
        for q in m.ps
        if q.owner == "M" and q.role == "Normal" and q.index <= 3
    ]
    lens = []
    for j, (bus, points, r) in enumerate(m.paths, 1):
        length = sum(math.dist(u, v) for u, v in zip(points, points[1:]))
        lens.append(dict(segment=j, bus=bus, length=length, half_box=r))
    # 不预设每根线截面积或最小弯曲半径。
    dump(
        "fit.json",
        corner=sections61(m),
        lap_area_per_end=n * t * (S["lap"] - S["lap_gap"]),
        stack=stock_cases(),
        fit=table,
        cables=cables,
        web=web,
        ports=ports,
        routes=lens,
        actual=None,
    )


if __name__ == "__main__":
    m = Project()
    tolerance(m)
    witness(m)
