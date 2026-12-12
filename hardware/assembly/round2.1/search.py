"""T44 • NOT FOR FABRICATION • 连续旋转 + 独立高度分支 + STEP 反证。"""

import ctypes as ct
import subprocess, tempfile
from dataclasses import replace
from math import cos, sin, radians, sqrt
import numpy as np
from scipy.optimize import differential_evolution
from concept import HERE, PLANS, Part, d, components, pads, disk, write
import audit


def optimize(f, r, w, h, j, seed, scope=2):
    def cost(vector):
        x = np.ascontiguousarray(vector.T.reshape(-1, 7))
        y = np.empty(len(x))
        f(len(y), x.ctypes.data, y.ctypes.data, r, w, h, 1.5, scope)
        return y if vector.ndim == 2 else y[0]

    bounds = [(-180, 180)] * 4 + [(25, 31), (31, 42), (j, j)]
    q = differential_evolution(
        cost,
        bounds,
        seed=seed,
        popsize=20,
        maxiter=400,
        tol=1e-6,
        vectorized=True,
        updating="deferred",
    )
    return dict(
        seed=seed, gap=float(-q.fun), angles_xyj=q.x.tolist(), generations=q.nit
    )


def screening():
    out = []
    with tempfile.TemporaryDirectory() as folder:
        path = folder + "/pack.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                str(HERE / "packing.cpp"),
                "-shared",
                "-O3",
                "-fPIC",
                "-o",
                path,
            ],
            check=True,
        )
        f = ct.CDLL(path).batch
        f.argtypes = (
            [ct.c_int, ct.c_void_p, ct.c_void_p] + [ct.c_double] * 4 + [ct.c_int]
        )
        f.restype = None
        for w, h, j in [
            (218, 118, 35.5),
            (220, 118, 35.5),
            (216, 118, 35.5),
            (212, 115, 35.3),
        ]:
            for r in [12, 13, 14, 14.5, 15]:
                trials = [optimize(f, r, w, h, j, i) for i in range(5)]
                best = max(trials, key=lambda v: v["gap"])
                print("SAT", w, h, r, best, flush=True)
                out.append(dict(w=w, h=h, r=r, trials=trials, best=best))
    return out


def pair(a, b):
    vol = audit.common(a, b)
    return dict(
        pair=[a.tag, b.tag],
        volume_mm3=vol,
        aabb_overlap=(np.minimum(a.hi, b.hi) - np.maximum(a.lo, b.lo)).tolist(),
        gap=0 if vol > audit.EPS else audit.distance(a, b),
    )


def check(p):
    # 单簇错层比较。右簇是绕中心转 180° 的副本。加高托垫，深装键叠按片并留全行程。
    keys = d.KEYS[0]
    ps = [q for q in components(p, keys) if q.role != "Service"]

    def add(name, role, shape, color):
        if name not in keys + ["Pad-L"]:
            return
        ps.append(Part(name, role, 1, shape, color))

    pads(p, add)
    for key, dz in zip(keys, p.levels):
        if dz > 0:
            x, y = p.targets()[key]
            # 帽面贴合到 Z=-2.5，按片占位含 1.5 下压，非零件图。
            add(key, "PusherSweep", disk(x, y, 5.35, -2.5, -2.5 + dz + 1.5), "")
    count = 0
    hits = []
    for a, b, _, over in audit.pairs(ps):
        if not over or a.owner == b.owner and "PusherSweep" in (a.role, b.role):
            continue
        count += 1
        res = pair(a, b)
        if res["volume_mm3"] > audit.EPS and not audit.exception(a, b):
            hits.append(res)

    def pcb(key):
        return next(q for q in ps if q.tag == key + "/Body.1")

    return dict(
        r=p.radius,
        angles=p.rot,
        Z=p.levels,
        deck=max(p.levels) + p.kz + 2,
        calls=count,
        hits=hits,
        trigger=pair(pcb("Up"), pcb("Right")),
        base_exposure=[2.5 - z for z in p.levels],
        effective_exposure=2.5,
        feel_test=None,
    )


def radial_limit(p):
    # 仅适用于四块板按 90° 循环的同层族。取相邻轴在分离轴上的分量。
    assert all(abs((b - a) % 360 - 90) < 1e-6 for a, b in zip(p.rot, p.rot[1:]))
    k = d.BOXES()["K"]["Body"][0]
    support = k[1, 0] + d.ASSUME["A-K-04"]["x"] + k[1, 1]
    t = radians(p.rot[0])
    factor = abs(cos(t)) + abs(sin(t))
    touching = support / factor
    target = (support + 2) / factor

    def boards(r):
        ps = [
            q
            for q in components(replace(p, radius=r), ["Up", "Right"])
            if q.tag.endswith("/Body.1")
        ]
        return pair(*ps)

    below = boards(touching - 0.01)
    above = boards(target)
    assert below["volume_mm3"] > 0 and abs(above["gap"] - 2) < 1e-6
    return dict(
        contact=touching, pcb_gap2=target, below_contact_001=below, at_gap2=above
    )


def evidence():
    c12 = PLANS["C12"]
    c14 = PLANS["C14"]
    v = replace(c12, rot=d.PLANS["V"].rot)
    checks = {}
    for key, p in [
        ("V_rot_12", v),
        ("C14_rot_12", replace(c14, radius=12)),
        ("C12", c12),
        ("C14", c14),
    ]:
        for dz in (0, 1, 2):
            checks[key + "_" + str(dz)] = check(replace(p, levels=(0, dz, 0, dz)))
    lim = {k: radial_limit(PLANS[k]) for k in ("C12", "C14")}
    # 插头长度、屏偏和帽心补偿的反向验证。只平移干涉实体，不修改 Sol。
    failures = []
    for p in [c12, c14]:
        ps = {q.tag: q for q in components(p, ["D01", "Up", "Right", "B"])}
        D = ps["D01/Body.1"]
        for dx in (0, -1, -2, -3):
            test = Part("D01", "Body", 1, D.solid.translate((dx, 0, 0)), "")
            for k in ["Up", "Right"]:
                failures.append(
                    dict(plan=p.code, dx=dx, **pair(test, ps[k + "/Cable.1"]))
                )
    print("PCB only", lim, flush=True)
    for k, v in checks.items():
        print(k, len(v["hits"]), v["trigger"]["volume_mm3"], flush=True)
    return dict(group_checks=checks, fixed_angle_family=lim, screen_examples=failures)


if __name__ == "__main__":
    evidence_data = evidence()
    write(
        "search.json",
        **evidence_data,
        search=screening(),
        pitches=[
            dict(radius=r, pitch=r * sqrt(2), gap=r * sqrt(2) - 11.3)
            for r in (12, 13, 14, 14.5, 15, 18)
        ],
    )
