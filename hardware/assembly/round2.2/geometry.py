"""T47 · 由同一装配生成光照图和离线转台。非制造网格，NOT FOR FABRICATION。"""

import numpy as np
import sys, json
from pathlib import Path
from io import BytesIO
from PIL import Image
import cairosvg
from unit import BASE, FINAL, CASES, OUT, OLD, assembly, sha, c, a, dump
from graphics import drawings, front, CHOICE

TEMP = Path("/tmp/hajivili-t47")
TEMP.mkdir(exist_ok=True)
SCALE = 16


def sources(p, scheme):
    drawings_all = drawings(p)
    drawings_all["front"] = front(scheme, p)
    for g in drawings_all.values():
        fp = OUT / (g.name + ".svg")
        if p != FINAL and g.name.startswith(("front", "back")):
            fp = OUT / (p.code + "-" + g.name + ".svg")
            fp.write_text(g.svg())
        assert g.svg() == fp.read_text()
        yield fp, g


def alpha(path, g, scale=SCALE):
    w, h = int(g.w * scale), int(g.h * scale)
    png = cairosvg.svg2png(
        bytestring=path.read_bytes(), output_width=w, output_height=h
    )
    return np.asarray(Image.open(BytesIO(png)).convert("RGBA"))[:, :, 3]


def texture(p, scheme):
    f = TEMP / (p.code + scheme + ".raw")
    with f.open("wb") as tex:
        for path, g in sources(p, scheme):
            ar = alpha(path, g)
            np.array(ar.shape[::-1], "<i4").tofile(tex)
            ar.tofile(tex)
    return f


def normals(tri):
    u, v, w = np.moveaxis(tri, 1, 0)
    flat = np.cross(v - u, w - u)
    valid = np.linalg.norm(flat, axis=1) > 1.0e-9
    tri = tri[valid]
    flat = flat[valid]
    flat /= np.linalg.norm(flat, axis=1)[:, None]
    # 平滑同一曲面小三角片，所有硬边保留。
    out = np.repeat(flat, 3, axis=0)
    if len(tri) > 20:
        _, idx = np.unique(tri.reshape(-1, 3).round(5), axis=0, return_inverse=True)
        idx = idx.reshape(-1)
        src = out.copy()
        for rows in np.split(idx.argsort(), np.cumsum(np.bincount(idx))[:-1]):
            nn = src[rows]
            smooth = ((nn @ nn.T) > 0.92) @ nn
            out[rows] = smooth / np.linalg.norm(smooth, axis=1)[:, None]
    return tri, out.reshape(-1, 3, 3)


def triangles(part, p):
    vs, ids = part.solid.tessellate(0.025, 0.11)
    tri, ns = normals(np.asarray([v.toTuple() for v in vs])[ids])
    x, y, z = tri.mean(1).T
    paint = np.zeros(len(tri))
    who, role = part.owner, part.role
    wood = part.color in (a.WOOD, a.BIRCH, a.END)
    # 材质 1 浅木，2 屏，3 键，4 指示灯，5 五金，6 摇杆。
    mat = 1 if wood else 0
    color = part.color
    if who == "Face" and role == "Shell":
        paint[abs(z) < 0.0001] = 1
    elif who == "Back" and role == "Shell":
        paint[abs(z - p.t) < 0.0001] = 2
    elif part.tag == "Frame/Shell.1":
        r = p.corner
        vx, vy = tri[:, :, 0], tri[:, :, 1]
        dx, dy = np.minimum(vx, p.w - vx), np.minimum(vy, p.h - vy)
        rho = (np.maximum(0, r - dx) ** p.n + np.maximum(0, r - dy) ** p.n) ** (1 / p.n)
        outer = np.all(rho > r - 0.02, axis=1) & (np.abs(ns[:, :, 2].mean(1)) < 0.1)
        sides = np.argmin(np.array([y, p.h - y, x, p.w - x]), axis=0) + 3
        paint[outer] = sides[outer]
        color = "#e2b27c"
    elif part.tag == "D01/Body.2":
        mat, color = 2, "#152a37"
    elif who in c.d.CAPS and role == "Body" and part.index == 4:
        mat = 3
        paint[abs(z + 2.5) < 0.00001] = 7
    elif who == "L01" and role == "Body" and part.index > 1:
        mat = 4
    elif color in (a.STEEL, a.BRASS):
        mat = 5
    elif who.startswith("J-") and role == "Body" and part.index >= 3:
        mat = 6
    # 1 面板 2 前组 3 框 4 后组 5 背盖 6 预留走线；实际位姿在所有视图一致。
    group = (
        6
        if role in ("Cable", "Route")
        else {"Face": 1, "Frame": 3, "M": 4, "E01": 4, "Back": 5}.get(who, 2)
    )
    rgb = np.array(list(bytes.fromhex(color[1:]))) / 255.0
    return np.column_stack(
        (
            tri.reshape(-1, 9),
            ns.reshape(-1, 9),
            np.tile([*rgb, mat], (len(tri), 1)),
            paint,
            np.full(len(tri), group),
        )
    ).astype("f")


def build(p):
    ps = assembly(p)
    root = OLD / "results" if p == BASE else OUT
    audit = json.loads((root / (p.code + "-audit.json")).read_text())
    assert sha(root / (p.code + ".step")) == audit["step_sha256"]
    visible = [q for q in ps if q.role not in ("Normal", "Motion", "Service", "Mount")]
    assert len(visible) == audit["step_solids"]
    arr = np.vstack([triangles(q, p) for q in visible])
    assert np.isfinite(arr).all()
    np.save(TEMP / (p.code + ".npy"), arr)
    for s in "ABC" if p == FINAL else CHOICE:
        texture(p, s)
    print(
        p.code, len(arr), len(visible), np.bincount(arr[:, 22].astype(int)), flush=True
    )
    return dict(
        solids=len(visible),
        faces=len(arr),
        step=audit["step_sha256"],
        projection={fp.name: sha(fp) for fp, _ in sources(p, CHOICE)},
    )


if __name__ == "__main__":
    models = [FINAL, BASE, *CASES.values()] if len(sys.argv) < 2 else [FINAL]
    data = {p.code: build(p) for p in models}
    if len(models) > 1:
        dump("mesh.json", models=data, texture_px_per_mm=SCALE)
