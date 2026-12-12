"""T47 · HajiVILI-H1 · mm · NOT FOR FABRICATION。仅改 C14 轮廓和四角紧固组。"""

from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from math import ceil, sqrt
import sys, json, hashlib

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "round2.1"
OUT = HERE / "results"
PRE = OUT / "preview"
REF = HERE.parents[2] / "docs/references/r2"
sys.path.insert(0, str(OLD))
import concept as c
import deliver
import audit

a = c.a
BASE = c.PLANS["C14"]
MARK = c.MARK
BRAND = json.loads((HERE.parents[1] / "constraints.json").read_text())
PRODUCT = BRAND["product_name"]
assert PRODUCT == "HajiVILI-H1" and BRAND["team_identifier"] == "HajiVILI_official"


def dump(name, **data):
    (OUT / name).write_text(
        json.dumps(
            dict(status=MARK, unit="mm", **data),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan(r, n):
    return replace(BASE, code="R%d-N%03d" % (r, round(n * 100)), corner=r, n=n)


def diagonal(p, offset=0):
    return p.corner - (p.corner - offset) * 2 ** (-1 / p.n)


def inset(p):
    # 保留原 6×6 柱与同轴螺钉。内弧和方柱外角沿单轴至少留 0.15 的情景预算。
    if p.code == PRODUCT:
        return BX
    return max(8, ceil((diagonal(p, 2) + 3 + 0.15) * 4) / 4)


def bosses(p, add):
    b = inset(p)
    bores = []
    by = BY if p.code == PRODUCT else b
    for x in (b, p.w - b):
        for y in (by, p.h - by):
            t = p.t
            bores.append(a.disk(x, y, 1.5, t - 3, t + 1))
            post = a.block(x, y, 6, 6, 2, t - 2)
            if p.code == PRODUCT:
                post = (
                    a.cq.Workplane("XY")
                    .newObject([post])
                    .edges("|Z")
                    .chamfer(CHAMFER)
                    .val()
                )
            add("Frame", "Boss", post.cut(a.disk(x, y, 1.5, t - 10, t)), a.END)
            add("Back", "Fastener", a.disk(x, y, 1.35, t - 9, t), a.STEEL)
    add("Back", "Shell", a.contour(p, 0, p.t - 2, p.t).cut(*bores), a.WOOD)


def assembly(p):
    parts = c.assembly(p)
    fixed = [q for q in parts if q.owner != "Back" and q.role != "Boss"]

    def add(owner, role, solid, color):
        idx = 1 + sum(q.owner == owner and q.role == role for q in fixed)
        fixed.append(a.Part(owner, role, idx, solid, color))

    bosses(p, add)
    assert p.poses() == BASE.poses() and len(fixed) == len(parts)
    return fixed


def full(p):
    # 明确重定向 T44 输出，避免覆盖历史交付。
    with (
        patch.object(deliver, "OUT", OUT),
        patch.object(deliver, "assembly", assembly),
        patch.object(c, "OUT", OUT),
    ):
        deliver.build(p)
    print("boss center", inset(p), flush=True)


def grid():
    # 真实几何的局部复核。各角镜像，取最靠近键线的左下角，与对角旋转对称。
    parts = c.assembly(BASE)
    wires = [q for q in parts if q.owner == "Left" and q.role == "Cable"]
    rows = []
    for r in range(20, 33):
        for num in range(300, 401, 5):
            p = plan(r, num / 100)
            b = inset(p)
            post = a.Part("Frame", "Boss", 2, a.block(b, p.h - b, 6, 6, 2, p.t - 2), "")
            rows.append(
                dict(
                    r=r,
                    n=p.n,
                    b=b,
                    original_post_gap=sqrt(2) * (5 - diagonal(p, 2)),
                    adjusted_post_gap=sqrt(2) * (b - 3 - diagonal(p, 2)),
                    hole_to_skin=sqrt(2) * (b - diagonal(p)) - 1.5,
                    # 斜对角处曲率半径
                    curve_radius=r * 2 ** (0.5 - 1 / p.n) / (p.n - 1),
                    cable_to_post=min(audit.distance(post, q) for q in wires),
                )
            )
    raw = []
    for p in [BASE, *CASES.values()]:
        frame = a.contour(p, 0, 2, p.t - 2).cut(a.contour(p, 2, 1, p.t - 1))
        before = a.Part("Frame", "Boss", 1, a.block(8, 8, 6, 6, 2, p.t - 2), "")
        rim = a.Part("Frame", "Shell", 1, frame, "")
        b = inset(p)
        after = a.Part("Frame", "Boss", 1, a.block(b, b, 6, 6, 2, p.t - 2), "")
        bore = a.Part("Back", "Bore", 1, a.disk(b, b, 1.5, p.t - 2, p.t), "")
        profile = a.contour(p, 0, p.t - 2, p.t)
        edge = min(
            audit.distance(bore, a.Part("Back", "Edge", i, face, ""))
            for i, face in enumerate(profile.Faces())
            if face.BoundingBox().zlen > 1
        )
        row = dict(
            code=p.code,
            corner=p.corner,
            n=p.n,
            b=b,
            old_common=audit.common(before, rim),
            new_common=audit.common(after, rim),
            rim_gap=audit.distance(after, rim),
            hole_edge=edge,
            post_wood=3 - 1.5,
            skin_min_diagonal=2 * 2 ** (0.5 - 1 / p.n),
            curve_radius=p.corner * 2 ** (0.5 - 1 / p.n) / (p.n - 1),
        )
        assert row["new_common"] < 1e-6 and edge > 2
        raw.append(row)
        print(row, flush=True)
    dump("corners.json", candidates=raw, local=rows)


CASES = {r: plan(r, n) for r, n in [(20, 3.0), (24, 3.25), (28, 3.5), (32, 3.75)]}
BX, BY, CHAMFER = 10, 8.75, 1.60
FINAL = replace(BASE, code=PRODUCT, corner=28, n=3.5)


def detail():
    p = FINAL
    ps = assembly(p)
    rim = next(q for q in ps if q.tag == "Frame/Shell.1")
    post = next(q for q in ps if q.tag == "Frame/Boss.2")
    wire = next(q for q in ps if q.tag == "Left/Cable.1")
    back = next(q for q in ps if q.tag == "Back/Shell.1")
    hole = a.Part("Back", "Bore", 1, a.disk(BX, BY, 1.5, p.t - 2, p.t), "")
    e = min(
        audit.distance(hole, a.Part("Back", "Edge", i, face, ""))
        for i, face in enumerate(a.contour(p, 0, p.t - 2, p.t).Faces())
        if face.BoundingBox().zlen > 1
    )
    samples = []
    from math import pi

    for h in [0, 1, 1.25, 1.5, 1.55, 1.6, 1.65, 1.7]:
        solid = a.block(BX, p.h - BY, 6, 6, 2, p.t - 2)
        if h:
            solid = a.cq.Workplane("XY").newObject([solid]).edges("|Z").chamfer(h).val()
        q = a.Part("Frame", "Boss", 2, solid, "")
        samples.append(
            dict(
                chamfer=h,
                post_net_area=36 - 2 * h * h - pi * 1.5**2,
                wire_gap=audit.distance(wire, q),
                rim_gap=audit.distance(rim, q),
                overlap=audit.common(q, rim),
            )
        )
    sweep = []
    for R, n in [(24, 3.25), (26, 3.35), (28, 3.5), (30, 3.7), (32, 3.8)]:
        f = plan(R, n)
        shell = a.Part(
            "Frame",
            "Rim",
            1,
            a.contour(f, 0, 2, p.t - 2).cut(a.contour(f, 2, 1, p.t - 1)),
            "",
        )
        for x, y, h in [
            (9, 9, 1.65),
            (10, 8.75, 1.6),
            (10, 8.75, 1.55),
            (10, 8.75, 1.45),
            (10.25, 8.75, 1.5),
        ]:
            s = (
                a.cq.Workplane("XY")
                .newObject([a.block(x, p.h - y, 6, 6, 2, p.t - 2)])
                .edges("|Z")
                .chamfer(h)
                .val()
            )
            q = a.Part("Frame", "Boss", 2, s, "")
            sweep.append(
                dict(
                    corner=R,
                    n=n,
                    bx=x,
                    by=y,
                    chamfer=h,
                    post_gap=audit.distance(q, shell),
                    cable_gap=min(
                        audit.distance(q, w)
                        for w in ps
                        if w.owner == "Left" and w.role == "Cable"
                    ),
                )
            )
    dump(
        "pillar.json",
        fine=sweep,
        chamfer=CHAMFER,
        inset=(BX, BY),
        hole_edge=e,
        rim_gap=audit.distance(post, rim),
        post_wire_gap=audit.distance(post, wire),
        samples=samples,
        back_volume=back.solid.Volume(),
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    PRE.mkdir(exist_ok=True)
    if sys.argv[1] == "grid":
        grid()
    elif sys.argv[1] == "H1":
        full(FINAL)
    elif sys.argv[1] == "detail":
        detail()
    else:
        full(CASES[int(sys.argv[1])])
