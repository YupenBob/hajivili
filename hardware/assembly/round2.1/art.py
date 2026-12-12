"""装饰投影 • T44 • NOT FOR FABRICATION。无结构轮廓、切割层、深度或设备参数。"""

from math import cos, radians, sin
from concept import MARK, OUT, PLANS, a, KEYS

SCHEMES = {"A": "林间寻星", "B": "夜航观测", "C": "海岸日出"}

# 原创点阵。每行合并为矢量短段，图案组可以单独移动。
sprites = {
    "fox": [
        "##.........##",
        "###.......###",
        "####.....####",
        "##.#######.##",
        "##..#####..##",
        ".###########.",
        ".#..#####..#.",
        ".#.#.###.#.#.",
        "..#..###..#..",
        "...##...##...",
        ".....###.....",
    ],
    "mushroom": [
        "....#####....",
        "...#..####...",
        "..##..#..##..",
        ".#..###...##.",
        ".#..####..##.",
        "####..###..##",
        "#.##..###..##",
        "#############",
        "..#.......#..",
        "..#.#...#.#..",
        "..#.......#..",
        "...#######...",
    ],
    "star": [
        "...#...",
        "..###..",
        "..###..",
        "#######",
        "..###..",
        "..###..",
        "...#...",
    ],
    "leaf": [".....##", "....###", "#..###.", "##..#..", ".####..", "...#..."],
    "ship": [
        "......#......",
        ".....###.....",
        ".....#.#.....",
        "....##.##....",
        "....#####....",
        "..###.#.###..",
        ".####...####.",
        "###.#####.###",
        "#..##...##..#",
        "....#.#.#....",
        "......#......",
    ],
    "tower": [
        "...##...",
        "..####..",
        ".######.",
        "..#..#..",
        ".######.",
        "..#..#..",
        "..####..",
        "..####..",
        "..#..#..",
        ".##..##.",
        ".######.",
        "########",
    ],
    "boat": [
        "......#.....",
        ".....##.....",
        "....###.#...",
        "...##.#.##..",
        "..##..#.###.",
        ".######.####",
        "......#.....",
        "############",
        ".##########.",
        "..########..",
    ],
    "pine": [
        "...#...",
        "..###..",
        ".#####.",
        "..###..",
        ".#####.",
        "#######",
        "...#...",
    ],
    "cloud": [
        "...####.....",
        "..#....#....",
        ".#......###.",
        "#..........#",
        ".##########.",
    ],
    "moon": [
        "...####..",
        "..###....",
        ".###.....",
        ".###.....",
        ".###....#",
        "..#######",
        "...#####.",
    ],
}


def svg(p, scheme="A", preview=False):
    w, h, m = p.w, p.h, p.mid
    s = p.strip
    y0 = h - 9
    data = []
    emit = data.append
    view = f"0 0 {w} {h}" if preview else f"-4 -4 {w + 8} {h + 17}"
    emit(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="{view}" width="{10 * (w if preview else w + 8)}" height="{10 * (h if preview else h + 17)}">'
    )
    emit(
        f"<title>{MARK} · T44 / {scheme} · {SCHEMES[scheme]}</title><desc>正面装饰示意。无物理比例。产品名和标志留空。定位参考层按正面看，未经翻转。</desc>"
    )

    def layer(tag, name, hide=False):
        if len(data) > 2:
            emit("</g>")
        style = ' style="display:none"' if hide else ""
        emit(
            f'<g id="{tag}" inkscape:groupmode="layer" inkscape:label="{name}" stroke="none" fill="#7b4223" stroke-linejoin="round" stroke-linecap="round"{style}>'
        )

    def line(d, t=0.36):
        emit(f'<path d="{d}" fill="none" stroke="#804323" stroke-width="{t}"/>')

    def rect(x, y, b, c, r=0, t=None):
        pen = f'fill="none" stroke="#804323" stroke-width="{t}"' if t else ""
        emit(f'<rect x="{x}" y="{y}" width="{b}" height="{c}" rx="{r}" {pen}/>')

    def point(x, y, r):
        emit(f'<circle cx="{x}" cy="{y}" r="{r}"/>')

    def sprite(key, x, y, f):
        grid = sprites[key]
        runs = []
        for j, row in enumerate(grid):
            start = None
            for i, c in enumerate(row + "."):
                if c == "#" and start is None:
                    start = i
                if c == "." and start is not None:
                    runs.append(f"M{start} {j}h{i - start}v1H{start}Z")
                    start = None
        emit(
            f'<path transform="translate({x} {y}) scale({f}) translate({-len(grid[0]) / 2} {-len(grid) / 2})" d="{"".join(runs)}"/>'
        )

    def local(x, y, ang=0):
        emit(f'<g transform="translate({x} {y}) rotate({ang})">')

    def arc(x, y, r, a0, a1, b=0.37):
        u, v = map(radians, (a0, a1))
        line(
            f"M{x + r * cos(u):.3f} {y + r * sin(u):.3f} A{r} {r} 0 {int(a1 - a0 > 180)} 1 {x + r * cos(v):.3f} {y + r * sin(v):.3f}",
            b,
        )

    layer("strip", "01 · 灯组和声窗")
    leds = a.led_xy(p)
    for x, y in leds:
        for ang in [0, 180]:
            arc(x, y, 5.2, ang + 13, ang + 167, 0.32)
    sound = p.poses()["A01"]
    for i in [-1, 1]:
        local(sound.x, s, 90 - 90 * i)
        if scheme == "A":
            line("M6 -4.4 h1.3 v1.5 h1.4 v5.8 H7.3 v1.5 H6", 0.45)
        elif scheme == "B":
            arc(0, 0, 8, -42, 42, 0.56)
            arc(0, 0, 9.4, -22, 22, 0.3)
        else:
            for n in range(3):
                line(f"M{7.6 + n * 1.3} {-3 + n * 0.75}v{6 - n * 1.5}", 0.5)
        emit("</g>")
    layer("signal", "02 · 中央像素图与节奏线")
    sprite({"A": "fox", "B": "ship", "C": "boat"}[scheme], m, s, 0.82)
    for side in [-1, 1]:
        local(m, s, 90 - 90 * side)
        limit = min(m - leds[-1][0] - 7.7, sound.x - m - 11)
        if scheme == "A":
            line(f"M8 -1 H{limit} M8 1 H{limit}", 0.6)
            rect(limit + 1.3, -1.35, 0.8, 2.7)
        elif scheme == "B":
            line(f"M8 0h3l2 -1.7H{limit} M12 1.7H{limit - 4}", 0.5)
            point(limit - 1, 1.7, 0.72)
        else:
            for i in [-1, 0, 1]:
                line(
                    f"M{8 + abs(i) * 1.6} {i * 1.6}H{limit - abs(i) * 2}",
                    0.35 if i else 0.65,
                )
        emit("</g>")
    layer("bezel", "03 · 显示框和护角")
    # 窗角以外保留木桥，所有转角均在开窗之外。
    rect(m - 43.8, h / 2 - 29.9, 87.6, 59.8, 2, 0.85)
    if scheme != "B":
        rect(m - 45.1, h / 2 - 31.2, 90.2, 62.4, 3, 0.29)
    for xdir in [-1, 1]:
        for ydir in [-1, 1]:
            emit(f'<g transform="translate({m} {h / 2}) scale({xdir} {ydir})">')
            if scheme == "A":
                line("M34 32.4H43.2l3.1 -3.1V22", 0.52)
            if scheme == "B":
                line("M8 31.4H42.4L45.6 28.2V6", 0.48)
                for t in [0, 2, 4]:
                    line(f"M{35 + t} 33.2l.65 -.8", 0.55)
            if scheme == "C":
                line("M34 32.6H41.6Q46.5 32.6 46.5 27.7V19", 0.38)
            emit("</g>")
    layer("dial", "04 · 摇杆四向与校准弧")
    for key in ["J-L", "J-R"]:
        j = p.poses()[key]
        for i in range(4):
            local(j.x, j.y, 90 * i)
            arc(0, 0, 15.35, 6, 84, 0.39)
            if scheme == "A":
                arc(0, 0, 16.45, 17, 73, 0.62)
                line("M15.6 -1.25 L16.85 0L15.6 1.25", 0.58)
                for t in [20, 70]:
                    local(0, 0, t)
                    rect(17.35, -0.34, 0.7, 0.68)
                    emit("</g>")
            if scheme == "B":
                for k in range(9):
                    local(0, 0, k * 10)
                    line(
                        "M16.1 0h" + ("2.2" if k % 3 == 0 else ".8"),
                        0.52 if not k % 3 else 0.3,
                    )
                    emit("</g>")
                point(15.32, 0, 0.58)
            if scheme == "C":
                arc(0, 0, 17, 9, 81, 0.4)
                emit('<path d="M14.95 0l2 -1.3 1.25 1.3 -1.25 1.3Z"/>')
            emit("</g>")
    layer("controls", "05 · 十字导向和菱形连线")
    for side, (x, y) in enumerate(p.centers):
        r = p.radius
        for i, key in enumerate(KEYS[side]):
            u, v = p.targets()[key]
            local(u, v, i * 90)
            arc(0, 0, 7.42, 225 if side else 202, 315 if side else 338, 0.46)
            if scheme == "B":
                for angle in (243, 270, 297):
                    local(0, 0, angle)
                    line("M8.1 0h.86", 0.38)
                    emit("</g>")
            if scheme == "C":
                arc(0, 0, 8.45, 241, 299, 0.5)
            emit("</g>")
            local(x, y, i * 90)
            if side:
                t = 7.42 / 2**0.5
                line(f"M{t} {-r - t}l{r} {r}", 0.46)
                if scheme == "A":
                    point(r * 0.67, -r * 0.67, 0.5)
            else:
                line(f"M7.46 {-r}V-9.3Q7.46 -7.46 9.3 -7.46H{r}", 0.51)
            emit("</g>")
        local(x, y)
        if side:
            line("M0 -2.4L2.4 0 0 2.4 -2.4 0Z", 0.41)
        else:
            line("M-2.15 0H2.15M0 -2.15V2.15", 0.85)
        emit("</g>")
    layer("flanks", "06 · 两翼呼应")
    for side in (-1, 1):
        local(m + side * 54, h / 2 + side * 8, 0 if side == 1 else 180)
        if scheme == "A":
            sprite("star", -1.5, -2, 0.55)
            sprite("star", 2.7, 2.9, 0.34)
        elif scheme == "B":
            sprite("moon", 0, 0, 0.6)
            for x, y in [(3, -4.6), (-3.6, 3), (2.5, 5)]:
                point(x, y, 0.52)
        else:
            line("M-4 -1q2 -2 4 0q2 -2 4 0M-1 2q1 -1 2 0q1 -1 2 0", 0.48)
        emit("</g>")
    layer("ground", "07 · 连续底景")
    for sign in [-1, 1]:
        emit(f'<g transform="translate({m} {y0}) scale({sign} 1)">')
        if scheme == "A":
            line("M0 2H29v-1h2V0h41v1h2v1h3", 0.46)
            for i in range(20):
                x = 32 + i * 2
                rect(x, 0.25 if i % 2 else 1.5, 1.95, 1.25)
            for x in (36, 63):
                sprite("leaf", x, -1.7, 0.56)
        if scheme == "B":
            line("M0 2H26l4 -2H43l3 2H76", 0.53)
            for n in range(7):
                x = 54 + n * 3
                hgt = [5, 8, 6, 9, 4, 6, 3][n]
                rect(x, 2 - hgt, 2.65, hgt, 0, 0.37)
                for k in range(hgt // 2 - 1):
                    rect(x + 0.7, 2 - hgt + 1 + k * 1.7, 1.24, 0.55)
            for x, y in [(28, -8), (38, -12), (50, -5), (48, -11)]:
                sprite("star", x, y, 0.25)
        if scheme == "C":
            for i in range(8):
                line(f"M{29 + 6 * i} 1q1.5 -1.8 3 0t3 0", 0.45)
            line("M0 2.6 H67 M33 -2h7m17 0h9", 0.34)
            for x in (67, 73):
                sprite("pine", x, -2.4 if x == 67 else -1.6, 0.55 if x == 67 else 0.39)
        emit("</g>")
    layer("sprites", "08 · 前景点阵")
    if scheme == "A":
        sprite("mushroom", m - 49, y0 - 6, 0.98)
        local(m + 49, y0 - 6.7)
        rect(-5.3, -5.3, 10.6, 10.6, 0.94, 0.64)
        for x in [-4, 4]:
            for y in [-4, 4]:
                rect(x - 0.33, y - 0.33, 0.66, 0.66)
        sprite("star", 0, 0, 0.92)
        emit("</g>")
        sprite("star", m - 60, y0 - 9, 0.36)
        sprite("star", m + 58, y0 - 11, 0.33)
    elif scheme == "B":
        local(m - 38, y0 - 6, -21)
        arc(0, 0, 4.6, 0, 360 - 0.01, 0.61)
        line("M-4.3 -1.6C-13 -1.1 -8 2 0 2S13 -.55 4.3 -1.6", 0.65)
        point(2, -1.9, 0.83)
        emit("</g>")
        sprite("ship", m + 37, y0 - 6, 0.88)
    else:
        sprite("tower", m - 49, y0 - 5, 0.99)
        sprite("cloud", m - 36, y0 - 9, 0.53)
        arc(m + 47, y0 - 0.9, 6, 180, 360, 0.8)
        for i in range(9):
            local(m + 47, y0 - 1, 192 + i * 19.5)
            line("M7.7 0h1.8", 0.5)
            emit("</g>")
        line(f"M{m + 38} {y0 - 1}h18", 0.65)
    layer("corners", "09 · 四角收边")
    for x, sign in [(0, 1), (w, -1)]:
        for y, v in [(h, -1), (0, 1)]:
            emit(f'<g transform="translate({x} {y}) scale({sign} {v})">')
            span = 29 if y else 22
            if scheme == "A":
                for n, b in [(5, 0.59), (6.7, 0.31)]:
                    line(f"M{n} 19V15Q{n} {n} 15 {n}H{span}", b)
            elif scheme == "B":
                line(f"M5 17V10L10 5H{span}", 0.59)
                for i in range(3):
                    line(f"M{9 + 2.2 * i} 9l2 -2", 0.5)
            else:
                line(f"M5.5 18Q5.5 5.5 18 5.5H{span}", 0.55)
                for t in range(5):
                    point(17 - 3 * t + 0.36 * t * t, 8 + 0.43 * t * t, 0.52)
            emit("</g>")
    layer("blank", "10 · 名称及标志预留")
    if scheme == "A":
        rect(m - 25, y0 - 10.8, 50, 8.7, 2.1, 0.48)
    elif scheme == "B":
        line(f"M{m - 24} {y0 - 3}v-6h5m38 0h5v6", 0.43)
    else:
        line(f"M{m - 23} {y0 - 3}h46", 0.37)
    layer("registration", "11 · 内面参考方向及走线分区，未翻转", True)
    for key, pose in p.poses().items():
        local(pose.x, pose.y, pose.angle)
        line("M-1 0H1m-1 -1V1M2 0H7l-1 -1M7 0l-1 1", 0.3)
        emit(f'<text y="-2" font-size="2.3">{key}</text></g>')
    line(f"M{p.axis} {h - 7.2}H{w - p.axis}M{m - 60} {h - 7.2}V{p.ey}", 0.32)
    layer("review", "12 · 评审说明", preview)
    emit(
        f'<text x="{m}" y="{h + 8}" text-anchor="middle" font-size="3.3">{MARK}  ·  T44  /  {p.code}  /  {scheme}</text>'
    )
    emit("</g></svg>")
    return "\n".join(data) + "\n"


if __name__ == "__main__":
    for key in SCHEMES:
        (OUT / f"C14-{key}.svg").write_text(svg(PLANS["C14"], key))
