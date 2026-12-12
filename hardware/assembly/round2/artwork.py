"""按同一前脸坐标生成独立装饰层与装配参考，无切割轮廓。NOT FOR FABRICATION。"""

from html import escape
from itertools import pairwise

from assembly import led_xy
from design import DIR, MARK, OUT


def svg(p, preview=False):
    w, h, m = p.w, p.h, p.mid
    # 预览与文件使用相同几何。外框说明位于面板外，文件无物理比例定义。
    view = f"0 0 {w} {h}" if preview else f"-4 -4 {w + 8} {h + 18}"
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="{view}" width="{w * 10}" height="{h * 10 if preview else (h + 18) * 10}">',
        f"<title>{p.code} / {MARK}</title>",
        "<desc>正面投影。无开孔或切割图层。背面定位层仅供校核方向，未翻转。</desc>",
    ]

    def layer(tag, name, hidden=False):
        if len(lines) > 3:
            lines.append("</g>")
        hide = ' style="display:none"' if hidden else ""
        lines.append(
            f'<g id="{tag}" inkscape:groupmode="layer" inkscape:label="{escape(name)}" fill="#884b29" stroke="none"{hide}>'
        )

    def line(x, y, X, Y, t=0.4):
        lines.append(
            f'<path d="M{x:.3f} {y:.3f} L{X:.3f} {Y:.3f}" stroke="#804329" stroke-width="{t}" />'
        )

    def rect(x, y, b, d, r, t=0.4):
        lines.append(
            f'<rect x="{x}" y="{y}" width="{b}" height="{d}" rx="{r}" fill="none" stroke="#804329" stroke-width="{t}"/>'
        )

    def pixels(x, y, shape, s):
        seq = []
        for j, row in enumerate(shape):
            for i, ch in enumerate(row):
                if ch == "#":
                    seq.append(
                        f"M{x + s * (i - len(row) / 2):.3f} {y + s * (j - len(shape) / 2):.3f}h{s}v{s}h-{s}Z"
                    )
        lines.append('<path d="' + " ".join(seq) + '"/>')

    layer("strip", "01 顶带 · 双线与像素飞鸟")
    for j in (-1, 1):
        line(led_xy(p)[2][0] + 8, p.strip + j, m - 9, p.strip + j, 0.55)
        line(m + 9, p.strip + j, m + 30, p.strip + j, 0.55)
    pixels(
        m,
        p.strip,
        [
            "#.........#",
            "##.......##",
            "###..#..###",
            ".####.####.",
            "..#######..",
            "....###....",
            ".....#.....",
        ],
        1.05,
    )
    layer("bezel", "02 屏框 · 双线")
    rect(m - 44.2, h / 2 - 30.3, 88.4, 60.6, 2, 1.2)
    rect(m - 45.9, h / 2 - 32, 91.8, 64, 3)
    layer("spark", "03 侧面 · 星点")
    for s in (-1, 1):
        for x, y, g in ((52, 13, 0.72), (56, 8, 0.45)):
            pixels(
                m + s * x,
                h / 2 + s * y,
                ["..#..", "..#..", "#####", "..#..", "..#.."],
                g,
            )
    layer("horizon", "04 底带 · 山脊与地面")
    for sign in (-1, 1):
        line(m + sign * 22, h - 8, m + sign * 59, h - 8, 0.55)
        for j in range(18):
            x = m + sign * (23 + 2 * j)
            pixels(x, h - 6.6, ["#.", ".#"], 0.98)
        for offset in [25, 55]:
            pixels(m + sign * offset, h - 10, ["#.#", ".#.", ".#."], 0.94)
    pixels(
        m - 40,
        h - 13,
        [
            "....#.......",
            "...#.#...#..",
            "..#...#.#.#.",
            ".#.##..#...#",
            "#......##...",
            "...##....##.",
        ],
        1.2,
    )
    pixels(
        m + 40,
        h - 14,
        [
            "...###...",
            "..#####..",
            ".##.#.##.",
            "###.#.###",
            ".#..#..#.",
            "...###...",
            "..#####..",
        ],
        1.05,
    )
    layer("reserved", "05 名称与标志留白")
    rect(m - 19, h - 18, 38, 10, 2, 0.5)
    for side in (-1, 1):
        pixels(m + side * 16, h - 13, ["#"], 0.9)
    layer("corners", "06 两端 · 折线")
    for sx, sy in ((1, 1), (-1, -1)):
        for k in (0, 2):
            x, y = (6 + k if sx > 0 else w - 6 - k), (6 + k if sy > 0 else h - 6 - k)
            pts = [
                (x, y + sy * 9),
                (x, y + sy * 4),
                (x + sx * 2, y + sy * 4),
                (x + sx * 2, y + sy * 2),
                (x + sx * 4, y + sy * 2),
                (x + sx * 4, y),
                (x + sx * 17, y),
            ]
            for a, b in pairwise(pts):
                line(*a, *b, 0.45)
    if not preview:
        layer("inside", "07 内面参考 · 正投影未镜像 · 插头朝向与中心", True)
        for name, q in p.poses().items():
            x, y = q.x, q.y
            line(x - 2, y, x + 2, y)
            line(x, y - 2, x, y + 2)
            if q.model == "K":
                c, s = DIR[q.angle // 90]
                line(x + 4 * c, y + 4 * s, x + 8 * c, y + 8 * s, 0.8)
            lines.append(f'<text x="{x + 2}" y="{y + 3}" font-size="2">{name}</text>')
        layer("legend", "08 评审标识")
        lines.append(
            f'<text x="2" y="{h + 9}" fill="#963e2a" font-size="4" font-family="sans-serif">T37  /  {p.code}   ·   {MARK}   /   CONCEPT ONLY</text>'
        )
    lines.append("</g></svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    from design import PLANS

    for code, p in PLANS.items():
        (OUT / (code + "-art.svg")).write_text(svg(p))
