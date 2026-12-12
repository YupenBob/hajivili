"""T61 • 真实 CAD 网格，外表雕刻仅用本次 SVG。"""

from core import (
    F,
    H,
    HERE,
    MARK,
    OUT,
    T57,
    TMP,
    W,
    dump,
    front,
    height,
    p,
    read,
    sha,
    t,
)
from shapely.geometry import Polygon
from shapely import affinity as aff
import numpy as np
import sys
from assembly61 import COVER, Project
from collections import defaultdict
from art61 import paths, vector
import geometry, ctypes as ct, subprocess

geometry.TEMP = TMP
import studio
from views import text
from PIL import Image, ImageDraw
import cairosvg, io


def group(m, q):
    if q.role in ("Cable", "Route"):
        return 6
    if q.owner in ["F01", "JLC", "JRC"]:
        return 1
    if m.groups[q.owner] == "Back":
        return 5
    if m.groups[q.owner] == "ME":
        return 4
    if q.owner[:2] in ["CA", "CB", "CC", "CD"] or q.owner.startswith(("S0", "HB")):
        return 3
    return 2


def mesh(m):
    data = []
    opaque = []
    for q in m.live:
        tri = geometry.triangles(q, p)
        tri[:, 23] = group(m, q)
        if q.owner in COVER:
            i = COVER.index(q.owner)
            axis, level = [(2, 0), (2, height), (1, 0), (1, H), (0, 0), (0, W)][i]
            tri[np.all(abs(tri[:, axis:9:3] - level) < 1e-4, axis=1), 22] = i + 1
        if q.role == "Ply" and q.owner not in ("JLC", "JRC", "JLM", "JRM"):
            tri[:, 21] = 1
        data.append(tri)
        if q.role not in ("Cable", "Route") and not (
            q.owner in ["J-L", "J-R"] and q.role == "Body" and q.index >= 3
        ):
            opaque.append(tri)
    arr = np.ascontiguousarray(np.vstack(data), dtype="f")
    np.save(TMP / (p.code + ".npy"), arr)
    return arr, np.ascontiguousarray(np.vstack(opaque), dtype="f")


def texture(m):
    f = TMP / (p.code + "R3.raw")
    with f.open("wb") as handle:
        for id in COVER + ["caps"]:
            if id == "caps":
                xml = (T57 / "caps.svg").read_bytes()
                w, h = W, H
            else:
                b = m.boards[id]
                w, h = (W, H) if id[0] == "F" else (W if b.plane == "XZ" else H, height)
                area = paths(b)
                if id.startswith("S"):
                    area = {
                        k: aff.translate(shape, b.u, t if id == "S01" else front)
                        for k, shape in area.items()
                    }
                from types import SimpleNamespace

                xml = vector(SimpleNamespace(id=id, w=w, h=h), area).encode()
            ar = np.asarray(
                Image.open(
                    io.BytesIO(
                        cairosvg.svg2png(
                            bytestring=xml,
                            output_width=round(16 * w),
                            output_height=round(16 * h),
                        )
                    )
                ).convert("RGBA")
            )[:, :, 3]
            np.array(ar.shape[::-1], "<i4").tofile(handle)
            ar.tofile(handle)
    return f


def sight(m, opaque, maps):
    lib = TMP / "sight.so"
    subprocess.run(
        [
            "g++",
            "-shared",
            "-fPIC",
            "-std=c++17",
            "-fopenmp",
            "-O3",
            str(HERE / "sight.cpp"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    f = ct.CDLL(str(lib)).sight
    ptr, integer = ct.c_void_p, ct.c_int
    f.restype = None
    f.argtypes = [ptr, integer, ct.c_char_p, ptr, ptr, integer, ptr, integer, ptr]
    samples = []
    # 从可透视孔抽样，PVA 处保留空隙。没有借用线束占位或活动摇杆作为遮挡。
    for id in ("F01", "F02", "S02"):
        b = m.boards[id]
        for ring in b.region.interiors:
            q = Polygon(ring)
            for s in (0.15, 0.55, 0.91, 0.99):
                for d in np.arange(0, 1, 1 / 56):
                    x, y = (
                        np.array(q.centroid.coords[0]) * (1 - s)
                        + np.array(ring.interpolate(d, normalized=True).coords[0]) * s
                    )
                    samples.append(
                        (x, H, y)
                        if id == "S02"
                        else (x, y, height if id == "F02" else 0)
                    )
    pts = []
    normals = []
    ids = []
    for b in m.boards.values():
        nrm = {"XY": (0, 0, -1), "XZ": (0, 1, 0), "YZ": (-1, 0, 0)}[b.plane]
        if b.id in COVER:
            nrm = [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)][
                COVER.index(b.id)
            ]
        elif b.flip == "u":
            nrm = (0, 0, 1)
        for i, (u, v) in enumerate(b.marks):
            for dx, dy in [(0, 0), (0.36, 0), (-0.36, 0), (0, 0.36), (0, -0.36)]:
                for sign in (1, -1):
                    x, y = u + dx, v + dy
                    normal = np.array(nrm) * sign
                    z = b.z + (t if sum(normal) > 0 else 0)
                    at = {"XY": (x, y, z), "XZ": (x, z, y), "YZ": (z, x, y)}[b.plane]
                    pts.append(np.array(at) + normal * 0.003)
                    normals.append(normal)
                    ids.append((b.id, i, sign))
    xyz, direction, targets = [np.array(v, dtype="f") for v in (pts, normals, samples)]
    hits = np.zeros(len(pts), dtype="i")
    f(
        opaque.ctypes.data,
        len(opaque),
        bytes(maps),
        xyz.ctypes.data,
        direction.ctypes.data,
        len(pts),
        targets.ctypes.data,
        len(targets),
        hits.ctypes.data,
    )
    fail = defaultdict(int)
    opposite = defaultdict(int)
    for (id, i, sign), count in zip(ids, hits):
        if count:
            (fail if sign == 1 else opposite)[id + "-" + str(i)] += int(count)
    print("visible", dict(fail), "other", [(k, opposite[k]) for k in fail], flush=True)
    dump(
        "sight.json",
        marks=len(ids) // 10,
        targets=len(samples),
        pairs=len(pts) * len(targets) // 2,
        visible=fail,
        assumption="贴合垫为不透光整面，待创作者确认；PVA 层按空隙。",
        opposite_count=sum(opposite.values()),
        excluded=["Cable", "Route", "J movable cap/shaft/skirt"],
    )


def gallery(m, mesh):
    dest = OUT / "preview"
    dest.mkdir(exist_ok=True)

    def send(name, caption, sz, span, view, **kw):
        im = studio.shot(sz, span, view, scheme="R3", ss=1, samples=5, **kw)
        w, h = im.size
        img = Image.new("RGB", (w, h + 114), "#f8f6ef")
        img.paste(im, (0, 60))
        pen = ImageDraw.Draw(img)
        for at, txt, size, fill, anchor in [
            ((36, 39), caption, 26, "#342823", "lm"),
            ((w - 36, 39), "HajiVILI-H1    /    R3", 22, "#8e4025", "rm"),
            ((w - 36, h + 80), MARK, 18, "#8e4025", "rm"),
        ]:
            text(pen, at, txt, size, fill, True, anchor)
        if name == "exploded":
            for i, s in enumerate(
                [
                    "F01 · 暗圈",
                    "前组与承托",
                    "四边 · 四角",
                    "M / E01 共架",
                    "F02 · 背钉",
                ]
            ):
                x = int(w * (0.15 + 0.173 * i))
                text(pen, (x, h + 45), f"0{i + 1}   {s}", 24, "#704329", True, "mm")
        img.save(dest / (name + ".jpg"), quality=95, subsampling=0)

    for i, (name, caption) in enumerate(
        zip(studio.DIRECTIONS, ["正面", "背面", "顶边", "底边 · 接口", "左边", "右边"])
    ):
        send(
            name,
            caption,
            [
                (1980, 1080),
                (1980, 1080),
                (1760, 480),
                (1760, 480),
                (1180, 540),
                (1180, 540),
            ][i],
            236 if i < 4 else 129,
            name,
        )
    send(
        "open",
        "背板移除 · 橙色为八键通道，青色为信号通道",
        (1980, 1080),
        236,
        "back",
        mode="inside",
    )
    send(
        "front-group",
        "前组 · 隐藏共架、背板及线束包络",
        (1980, 1080),
        236,
        "back",
        mode="boards",
    )
    send(
        "hero",
        "混合木壳 · 端口侧",
        (2100, 1380),
        280,
        (-0.34, -0.54, 1),
        lens=540,
        floor=height + F["head_h"] + 0.05,
    )
    send(
        "exploded",
        "编号爆炸图 · 隐藏线束包络，沿 Z 分组展开",
        (2720, 1250),
        688,
        (-1.52, -0.52, 1),
        center=(110, 59, 154),
        mode="explode",
    )
    dump(
        "render.json",
        triangles=len(mesh),
        solids=len(m.live),
        groups=np.bincount(mesh[:, 23].astype(int)),
        wood_parts=len(m.boards),
        views=sorted(x.name for x in dest.glob("*.jpg")),
        assembly=sha(OUT / "HajiVILI-H1-R3.step"),
    )


if __name__ == "__main__":
    model = Project()
    arr, opaque = mesh(model)
    np.save(TMP / "opaque.npy", opaque)
    maps = texture(model)
    sight(model, opaque, maps)
    assert not read(OUT / "sight.json")["visible"]
    if "--check" not in sys.argv:
        gallery(model, arr)
