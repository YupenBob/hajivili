"""T54 · C 为唯一控制区。局部修整、字距和标志均为物理坐标的显示路径。NOT FOR FABRICATION。"""

from lineage import (
    p,
    art,
    PRODUCT,
    OUT,
    BASE,
    REF,
    sha,
    dump,
    pin,
    geometry,
    WORK,
)
import emblem
from unit import BRAND
from math import hypot
import numpy as np

FRONT_SCALE = 0.66
BACK_SCALE = 0.64
TYPE = 0.60
BACK_TYPE = 0.735
TRACK = (0.14, 0.10, 0.15, 0.10, 0.11, 0.12, 0.12, 0.15, 0.13, 0.08)
FACE_ORDER = ("front", "back", "top", "bottom", "left", "right", "caps")
OLD = art.front("C"), art.back()
LOGOS = ("clover-outline", "clover-veins")


def word(g, x, y, size):
    """保留原像素字形。只在字符之间调距，y 是九行大写字身中线。"""
    assert len(TRACK) == len(PRODUCT) - 1
    rows = [art.bitmap(ch, True) for ch in PRODUCT]
    gaps = [size * (1 + gap / TYPE) for gap in TRACK] + [0.0]
    span = sum(len(r[0]) * size + gap for r, gap in zip(rows, gaps))
    pos = x - span / 2
    paths = []
    for grid, gap in zip(rows, gaps):
        paths += art.dots(grid, pos, y - 4.5 * size, size)
        pos += len(grid[0]) * size + gap
    g.put("wordmark", paths, PRODUCT)


def tune(g):
    # 以旧弧中心线为准微减线宽，尖点径向稍向外，原中心十字不动。
    marks = g.layers["controls"]
    assert len(marks) == 18
    for i in range(8):
        j = p.poses()["J-L" if i < 4 else "J-R"]
        (pts,), tag = marks[i]
        out = []
        for x, y in pts:
            dx, dy = x - j.x, y - j.y
            r = hypot(dx, dy)
            assert abs(abs(r - 16.055) - 0.245) < 1e-6
            ratio = (16.055 + (0.215 if r > 16.055 else -0.215)) / r
            out.append((j.x + dx * ratio, j.y + dy * ratio))
        marks[i] = [out], tag
    for j, (x, y) in enumerate(p.centers):
        for i, (u, v) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
            marks[8 + j * 5 + i] = (
                [
                    [
                        (x + u * a - v * b, y + v * a + u * b)
                        for a, b in ((21.32, -1.10), (22.7, 0), (21.32, 1.10))
                    ]
                ],
                "",
            )


def front(variant="open"):
    g = art.front("C")
    g.name = {"open": "front-C", "ink": "proof-dark-stem", "clear": "proof-no-logo"}[
        variant
    ]
    for key in ("clover", "header", "wordmark", "nameplate"):
        del g.layers[key]
    tune(g)
    if variant != "clear":
        emblem.add(g, p.mid, p.strip, 16.2 * FRONT_SCALE, variant)
    for sign in (-1, 1):
        for dy, width, t in [(-0.76, 11.05, 0.43), (0.76, 7.6, 0.30)]:
            g.rect(
                "header",
                p.mid + (7.75 if sign > 0 else -7.75 - width),
                p.strip + dy - t / 2,
                width,
                t,
            )
    word(g, p.mid, 100.55, TYPE)
    g.border("nameplate", p.mid - 25.4, 95.40, 50.8, 11.30, 2.94, 0.38, p.n)
    return g


def back():
    g = art.Drawing("back", p.w, p.h)
    art.rim(g, p)
    emblem.add(g, p.mid, 35.6, 34 * BACK_SCALE)
    word(g, p.mid, 55.45, BACK_TYPE)
    g.type("team", BRAND["team_identifier"], p.mid, 68.8, 0.47)
    g.type("credit", " & ".join(BRAND["designers"]), p.mid, 76.8, 0.43)
    g.type("repository", BRAND["repo"], p.mid, 93.6, 0.412)
    for sign in (-1, 1):
        g.rect("rules", p.mid + (30.6 if sign > 0 else -38.6), 55.30, 8, 0.30)
        g.symbol("star", "glint", p.mid + sign * 41.6, 55.45, 0.45)
    return g


def panels():
    return dict(
        front=front(),
        back=back(),
        **{side: art.side(side) for side in FACE_ORDER[2:-1]},
        caps=art.caps(),
    )


def assets():
    out = list(panels().values()) + [front("ink"), front("clear")]
    for name, w in [
        ("clover-front", 16.2 * FRONT_SCALE),
        ("clover-back", 34 * BACK_SCALE),
    ]:
        g = art.Drawing(name, w, w)
        emblem.add(g, w / 2, w / 2, w)
        out.append(g)
    g = art.Drawing("wordmark", 47, 9)
    word(g, 23.5, 4, TYPE)
    return out + [g]


def export():
    pin()
    info = {}
    for g in assets():
        path = OUT / (g.name + ".svg")
        path.write_text(g.svg())
        info[g.name] = dict(layers=list(g.layers), sha256=sha(path), size_mm=[g.w, g.h])
    dump(
        "graphics.json",
        scheme="C",
        logo=sha(REF / "clover-logo.svg"),
        front_scale=FRONT_SCALE,
        back_scale=BACK_SCALE,
        drawings=info,
    )
    print(len(info), "SVG", list(info))


def textures():
    with_file = {}
    base = panels()
    for key in ("new", "old", "ink", "clear"):
        path = WORK / (PRODUCT + key + ".raw")
        with path.open("wb") as fp:
            for name in FACE_ORDER:
                g = base[name]
                parent = OUT
                if key == "old" and name in ("front", "back"):
                    g = OLD[int(name == "back")]
                    parent = BASE
                if key in ("ink", "clear") and name == "front":
                    g = front(key)
                source = parent / (g.name + ".svg")
                assert source.read_text() == g.svg()
                if source not in with_file:
                    with_file[source] = geometry.alpha(source, g)
                mask = with_file[source]
                np.array(mask.shape[::-1], "<i4").tofile(fp)
                mask.tofile(fp)
        print(key, sha(path), flush=True)


if __name__ == "__main__":
    export()
    textures()
