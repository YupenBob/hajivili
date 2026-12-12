"""T47 · 统一曲线源。装饰、标识、对照单独分层，NOT FOR FABRICATION。"""

from collections import defaultdict
from html import escape
from math import pi, sin, cos
import re
from xml.etree import ElementTree as ET
import shapely as sh
import numpy as np
from unit import FINAL, BRAND, PRODUCT, REF, MARK, OUT, c, sha, dump
from pixels import bitmap, ART

PITCH = 0.56
INK = "#542b19"
FACE = ("front", "back", "top", "bottom", "left", "right")
CHOICE = "B"
TITLE = dict(
    front="正面",
    back="背面",
    top="顶面",
    bottom="底面",
    left="左面",
    right="右面",
    caps="键帽标记",
)


def poly(points):
    return [tuple(map(float, pt)) for pt in points]


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def contour(x, y, w, h, r, n=3.5, steps=28):
    # 与外壳相同的极坐标超椭圆。直边接四角。
    out = []
    for i, (u, v) in enumerate(
        ((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))
    ):
        for j in range(steps + 1):
            angle = (i + j / steps) * pi / 2
            s, t = sin(angle), -cos(angle)
            k = r / (abs(s) ** n + abs(t) ** n) ** (1 / n)
            out.append((u + k * s, v + k * t))
    return out


def polygons(geom):
    paths = []
    for p in sh.get_parts(geom):
        if p.area > 1e-8:
            for ring in (p.exterior, *p.interiors):
                paths.append(poly(list(ring.coords)[:-1]))
    return paths


def dots(rows, x, y, size):
    # 整数点阵先合并，再映射至物理网格，避免像素间抗锯齿白缝。
    w = len(rows[0])
    assert all(len(s) == w for s in rows)
    rects = [
        sh.box(m.start(), j, m.end(), j + 1)
        for j, row in enumerate(rows)
        for m in re.finditer("#+", row)
    ]
    return [
        [(x + u * size, y + v * size) for u, v in ps]
        for ps in polygons(sh.union_all(rects).simplify(0.001))
    ]


def logo(x, y, width):
    """直接合成原 SVG 逐条变换。取外形和反白叶脉为奇偶填充，删除中间渐变。"""
    src = REF / "clover-logo.svg"
    assert (
        sha(src) == "13f4b661527b886b055c6bd3e89ed9b4f0a890a97bb0fe46ca8fb79037395102"
    )
    root = ET.parse(src).getroot().find("{*}g")

    def numbers(st):
        return list(map(float, re.findall(r"-?\d+(?:\.\d+)?", st)))

    ox, oy, outer = numbers(root.get("transform"))
    out = []
    for idx in (0, 2):
        group = root.findall("{*}g")[idx]
        path = group.find("{*}path")
        sx, _, _, sy, tx, ty = numbers(group.get("transform"))
        dx, dy = numbers(path.get("transform"))
        raw = path.get("d")
        assert not set(re.findall("[A-Za-z]", raw)) - set("MLCz")
        ps = []
        for cmd, vals in re.findall("([MLC])([^MLCz]+)", raw):
            nums = numbers(vals)
            assert len(nums) == (6 if cmd == "C" else 2)
            pt = []
            for u, v in zip(nums[::2], nums[1::2]):
                pt.extend(
                    [
                        x + width / 512 * (ox - 256 + outer * (sx * (u + dx) + tx)),
                        y + width / 512 * (oy - 256 + outer * (sy * (v + dy) + ty)),
                    ]
                )
            ps.append(tuple(pt))
        out.append(ps)
    return out


class Drawing:
    def __init__(self, name, w, h, color=INK):
        self.name, self.w, self.h, self.color = name, w, h, color
        self.layers = defaultdict(list)

    def put(self, key, paths, label=""):
        if paths:
            self.layers[key].append((paths, label))

    def rect(self, key, x, y, w, h):
        self.put(key, [box(x, y, w, h)])

    def border(self, key, x, y, w, h, r, t, n=3.5):
        self.put(
            key,
            [
                contour(x, y, w, h, r, n),
                contour(x + t, y + t, w - 2 * t, h - 2 * t, r - t, n),
            ],
        )

    def symbol(self, key, s, x, y, size=PITCH):
        rows = ART[s]
        self.put(
            key,
            dots(rows, x - len(rows[0]) * size / 2, y - len(rows) * size / 2, size),
            s,
        )

    def type(self, key, text, x, y, size, display=False):
        rows = bitmap(text, display)
        self.put(
            key,
            dots(
                rows,
                x - len(rows[0]) * size / 2,
                y - (4.5 if display else 3.5) * size,
                size,
            ),
            text,
        )

    def leaf(self, x, y, size):
        self.put("clover", logo(x, y, size), "clover-logo.svg")

    def svg(self):
        def fmt(x):
            return f"{x:.5f}".rstrip("0").rstrip(".") or "0"

        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="0 0 {self.w} {self.h}" width="{round(12 * self.w)}" height="{round(12 * self.h)}">',
            f"<title>{PRODUCT} · {self.name} · {MARK}</title>",
            "<desc>评审投影，未定义雕刻深度。所有字形为路径。</desc>",
        ]
        for key, group in self.layers.items():
            lines.append(
                f'<g id="{key}" inkscape:groupmode="layer" inkscape:label="{key}" fill="{self.color}" fill-rule="evenodd">'
            )
            for paths, label in group:
                body = []
                for pts in paths:
                    body.extend(
                        ("M" if j == 0 else "L" if len(pt) == 2 else "C")
                        + " ".join(map(fmt, pt))
                        for j, pt in enumerate(pts)
                    )
                    body.append("Z")
                lines.append(
                    f'<path aria-label="{escape(label or key)}" d="{"".join(body)}"/>'
                )
            lines.append("</g>")
        return "\n".join(lines + ["</svg>", ""])


def rim(g, p):
    for tag, d, t in [("perimeter", 1.80, 0.98), ("inlay", 3.23, 0.32)]:
        g.border(tag, d, d, p.w - 2 * d, p.h - 2 * d, p.corner - d, t, p.n)


def meadow(g, m, y):
    u = PITCH
    # 两块台地的步幅一致，草台下以负形错列出石缝。
    for sign in (-1, 1):

        def at(px, py, w, h):
            g.rect(
                "ground",
                m + sign * u * px - (w * u if sign < 0 else 0),
                y + u * py,
                u * w,
                u * h,
            )

        at(0, 3, 62, 1)
        at(62, 2, 3, 2)
        at(65, 1, 3, 2)
        at(68, 0, 62, 1)
        for i in range(15):
            at(68 + 4 * i, 1, 2, 2)
            at(70 + 4 * i, 3, 2, 1)
        at(128, 1, 2, 2)
        at(130, 1, 3, 2)
        at(133, 2, 4, 1)
        for x, what in [(73, "sprig"), (118, "grass")]:
            g.symbol("vegetation", what, m + sign * x * u, y - len(ART[what]) * u / 2)
    for x, k, up in [(-94, "mushroom", 0), (94, "block", 2)]:
        g.symbol("sprites", k, m + x * u, y - (len(ART[k]) / 2 + up) * u)
    for i, j, s in [
        (-112, 19, "spark"),
        (-78, 16, "glint"),
        (111, 21, "spark"),
        (78, 14, "glint"),
    ]:
        g.symbol("starlight", s, m + i * u, y - j * u)


def front(scheme=CHOICE, p=FINAL):
    w, h, m = p.w, p.h, p.mid
    g = Drawing("front-" + scheme, w, h)
    rim(g, p)
    # 显示开口为 84.72×56.88。屏框两层完整闭合，不侵入任何开口。
    g.put(
        "screen",
        [
            contour(m - 45, h / 2 - 31.08, 90, 62.16, 5.5, p.n),
            contour(m - 42.82, h / 2 - 28.90, 85.64, 57.8, 1.34, p.n),
        ],
    )
    g.border("screen-keyline", m - 46.09, h / 2 - 32.17, 92.18, 64.34, 6.59, 0.38, p.n)
    g.leaf(m, p.strip, 16.2)
    # 保持两对线等长，以灯组最靠近中心的边界为限。
    for side in (-1, 1):
        for y, t in [(p.strip - 1.23, 0.69), (p.strip + 0.62, 0.37)]:
            g.rect("header", m + (10.1 if side == 1 else -20.35), y, 10.25, t)
    # 扩展声孔两端的视觉宽度，呼应三灯横带。
    for side in (-1, 1):
        x = p.poses()["A01"].x + side * 9.4
        g.rect("sound", x - 0.3, p.strip - 2.83, 0.60, 5.66)
        g.rect("sound", x + side * 1.9 - 0.19, p.strip - 1.75, 0.38, 3.50)
    g.type("wordmark", PRODUCT, m, 101, 0.815, True)
    g.border("nameplate", m - 32.2, 94.5, 64.4, 13.9, 3.6, 0.50, p.n)
    meadow(g, m, 108.6)
    if scheme in ("B", "C"):
        for side in (-1, 1):
            for u, v, k in [(53.5, 13, "star"), (57.7, 8.5, "glint")]:
                g.symbol("flank", k, m + side * u, h / 2 + side * v)
    if scheme == "C":
        for name in ("J-L", "J-R"):
            j = p.poses()[name]
            for i in range(4):
                t = i * pi / 2
                vs = np.linspace(t + 0.38, t + pi / 2 - 0.38, 26)
                g.put(
                    "controls",
                    [
                        [
                            (j.x + r * cos(v), j.y + r * sin(v))
                            for r, tt in [(16.3, vs), (15.81, vs[::-1])]
                            for v in tt
                        ]
                    ],
                )
        for side, (x, y) in enumerate(p.centers):
            for i in range(4):
                u, v = cos(i * pi / 2), sin(i * pi / 2)
                pts = [
                    (x + u * s - v * t, y + v * s + u * t)
                    for s, t in [(20.95, -1.25), (22.45, 0), (20.95, 1.25)]
                ]
                g.put("controls", [pts])
            g.symbol("controls", "glint", x, y, 0.62)
    return g


def back(p=FINAL):
    m = p.mid
    g = Drawing("back", p.w, p.h)
    rim(g, p)
    g.leaf(m, 33.1, 34)
    g.type("wordmark", PRODUCT, m, 59.2, 1.02, True)
    g.type("team", BRAND["team_identifier"], m, 74, 0.47)
    g.type("credit", " & ".join(BRAND["designers"]), m, 82, 0.43)
    g.type("repository", BRAND["repo"], m, 99, 0.412)
    for sign in (-1, 1):
        g.symbol("star", "star", m + sign * 26, 34)
        g.symbol("star", "glint", m + sign * 31.6, 30)
        g.rect("rules", m + (39 if sign == 1 else -59), 59.02, 20, 0.39)
        g.symbol("rules", "spark", m + sign * 63.0, 59.21)
    g.rect("rules", m - 11, 90.56, 22, 0.46)
    return g


BANDS = [(4.18, 0.54), (35.78, 0.54)]


def side(name, p=FINAL):
    top = name in ("top", "bottom")
    w = p.w if top else p.h
    g = Drawing(name, w, p.t)
    for y, h in BANDS:
        g.rect("edge", 0, y, w, h)
    if name == "bottom":
        for x, label in [(101, "DC"), (115, "MICRO"), (137, "USB-C")]:
            g.type("ports", label, x, 30.7, 0.35)
    if name == "top":
        for s in [-1, 1]:
            g.rect("rules", 110 + (7 if s == 1 else -31), 20.04, 24, 0.42)
            g.symbol("signal", "glint", 110 + s * 4.3, 20.25)
        g.symbol("signal", "star", 110, 20.25, 0.68)
    return g


def caps(p=FINAL):
    g = Drawing("caps", p.w, p.h, "#fff5dc")
    for i, (key, (x, y)) in enumerate(p.targets().items()):
        if i < 4:
            u, v = c.d.CROSS[i]
            g.put(
                "icons",
                [
                    [
                        (x + u * s - v * t, y + v * s + u * t)
                        for s, t in [(2.05, 0), (-1.45, 1.9), (-1.45, -1.9)]
                    ]
                ],
                key,
            )
        else:
            g.type("icons", key, x, y, 0.62)
    return g


def drawings(p=FINAL):
    return dict(
        front=front(CHOICE, p),
        back=back(p),
        **{n: side(n, p) for n in FACE[2:]},
        caps=caps(p),
    )


def export():
    panels = drawings()
    for s in "ABC":
        if s != CHOICE:
            panels["front-" + s] = front(s)
    logo_sheet = Drawing("monochrome", 40, 40)
    logo_sheet.leaf(20, 20, 40)
    panels["monochrome"] = logo_sheet
    signature = Drawing("wordmark", 76, 16)
    signature.type("wordmark", PRODUCT, 38, 7, 1, True)
    panels["wordmark"] = signature
    for key, g in panels.items():
        (OUT / (g.name + ".svg")).write_text(g.svg())
    dump(
        "graphics.json",
        selected=CHOICE,
        logo_sha256=sha(REF / "clover-logo.svg"),
        drawings={
            g.name: dict(
                size=[g.w, g.h],
                layers=list(g.layers),
                sha256=sha(OUT / (g.name + ".svg")),
            )
            for g in panels.values()
        },
    )


if __name__ == "__main__":
    export()
