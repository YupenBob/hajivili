"""T61 • 带件号的矢量图册和装配索引。机械原图、板面均为毫米原大。"""

from core import C, F, I, MARK, OUT, Q, R, S, back, front, height, hexagon, n, read, t
from shapely.geometry import LineString
from shapely import affinity as aff
from shapely.geometry import box
import shapely as sh
from shapely.ops import unary_union as union
from assembly61 import COVER, Project
from art61 import face_geometry, paths, rings
from drawings import LAYERS
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

INK = "#172D36"
GREEN = "#007669"
RED = "#A2381F"
MUTE = "#52656C"
TAN = "#E8BC80"
PALE = "#F1F5F4"
COPPER = "#9B572D"
for alias, path in [
    ("CN", "droid/DroidSansFallbackFull"),
    ("R", "dejavu/DejaVuSans"),
    ("B", "dejavu/DejaVuSans-Bold"),
]:
    pdfmetrics.registerFont(TTFont(alias, "/usr/share/fonts/truetype/" + path + ".ttf"))


def runs(s, bold):
    from itertools import groupby

    for cn, group in groupby(str(s), lambda c: ord(c) > 255 and c not in "–—→"):
        yield ("CN" if cn else ("B" if bold else "R")), "".join(group)


class Book:
    def __init__(self, name, w, h):
        self.w = w
        self.h = h
        self.pdf = Canvas(
            str(OUT / (name + ".pdf")),
            pagesize=(w * mm, h * mm),
            pageCompression=1,
            invariant=1,
        )
        self.pdf.setTitle("HajiVILI-H1 / R3 / " + name + " / " + MARK)
        self.pdf.setAuthor("HajiVILI_official")
        self.idx = 0

    def start(self, title, tag="T61", scale="mm    /    1:1"):
        self.idx += 1
        self.pdf.scale(mm, mm)
        self.line(12, 23, self.w - 12, 23, INK, 0.4)
        self.txt(13, 16, title, 6, INK, True, limit=self.w - 127)
        self.txt(
            self.w - 13,
            15,
            "HajiVILI-H1    /    R3     +     " + tag,
            3.4,
            GREEN,
            True,
            "r",
        )
        self.line(12, self.h - 16, self.w - 12, self.h - 16, INK, 0.25)
        self.txt(13, self.h - 8, MARK, 3.1, RED, True)
        self.txt(self.w / 2, self.h - 8, scale, 3.1, MUTE, False, "c")
        self.txt(
            self.w - 13,
            self.h - 8,
            "HajiVILI_official    /    Yulsoh & Jutzly     +     %03d" % self.idx,
            2.9,
            INK,
            True,
            "r",
        )
        self.pdf.bookmarkPage(f"p{self.idx}")
        self.pdf.addOutlineEntry(title, f"p{self.idx}")

    def end(self):
        self.pdf.showPage()

    def save(self):
        self.pdf.save()

    def txt(self, x, y, txt, sz=3.6, c=INK, b=False, anchor="l", limit=None):
        spans = list(runs(txt, b))
        width = sum(pdfmetrics.stringWidth(s, font, sz) for font, s in spans)
        if limit and width > limit:
            sz *= limit / width
            width = limit
        if anchor == "r":
            x -= width
        if anchor == "c":
            x -= width * 0.5
        assert x > -0.1 and x + width < self.w + 0.1 and 0 < y < self.h, (
            txt,
            x,
            y,
            width,
        )
        self.pdf.setFillColor(HexColor(c))
        for font, s in spans:
            self.pdf.setFont(font, sz)
            self.pdf.drawString(x, self.h - y, s)
            x += pdfmetrics.stringWidth(s, font, sz)

    def line(self, x, y, X, Y, c=MUTE, w=0.2):
        self.pdf.setLineWidth(w)
        self.pdf.setStrokeColor(HexColor(c))
        self.pdf.line(x, self.h - y, X, self.h - Y)

    def rect(self, x, y, w, h, c):
        self.pdf.setFillColor(HexColor(c))
        self.pdf.rect(x, self.h - y - h, w, h, fill=1, stroke=0)

    def image(self, id, x, y, w, h):
        file = OUT / "preview" / (id + ".jpg")
        a, b = Image.open(file).size
        k = min(w / a, h / b)
        self.pdf.drawImage(
            str(file), x + (w - k * a) / 2, self.h - y - (h + k * b) / 2, a * k, b * k
        )

    def shape(self, geom, x, y, s=1, fill=None, color=INK, lw=0.2):
        tube = self.pdf.beginPath()
        for ring in rings(geom):
            for i, (u, v) in enumerate(ring):
                (tube.moveTo if i == 0 else tube.lineTo)(x + s * u, self.h - y - s * v)
            tube.close()
        if color:
            self.pdf.setStrokeColor(HexColor(color))
        if fill:
            self.pdf.setFillColor(HexColor(fill))
        self.pdf.setLineWidth(lw)
        self.pdf.drawPath(
            tube, stroke=int(bool(color)), fill=int(bool(fill)), fillMode=0
        )

    def part(self, b, x, y, inside=False, dim=False):
        r = face_geometry(b)
        if inside:
            r = aff.scale(r, -1, 1, origin=(b.w / 2, b.h / 2))
        self.shape(
            r,
            x,
            y,
            fill=PALE if inside else "#FBF1DE",
            color=MUTE if inside else RED,
            lw=0.18,
        )
        if b.id in COVER and not inside:
            for k, geom in paths(b).items():
                self.shape(geom, x, y, fill=COPPER, color=None)
        if inside or b.id not in COVER:
            for u, v in b.marks:
                a, h = b.uv(u, v)
                a = x + (b.w - a if inside else a)
                h += y
                self.line(a - 0.36, h, a + 0.36, h, "#B3009F", 0.14)
                self.line(a, h - 0.36, a, h + 0.36, "#B3009F", 0.14)
        if dim:
            for x1 in (x, x + b.w):
                self.line(x1, y - 1, x1, y - 10)
                self.line(x1 - 1, y - 7, x1 + 1, y - 9)
            self.line(x, y - 8, x + b.w, y - 8)
            self.txt(x + b.w / 2, y - 10, f"{b.w:.3f}", 3.2, GREEN, True, "c")
            for y1 in (y, y + b.h):
                self.line(x - 11, y1, x - 1, y1)
                self.line(x - 9, y1 + 1, x - 7, y1 - 1)
            self.line(x - 8, y, x - 8, y + b.h)
            self.txt(x - 10, y + b.h / 2 + 1, f"{b.h:.3f}", 3.2, GREEN, True, "r")

    def table(self, x, y, widths, rows, dy=9, sz=3.1):
        for j, row in enumerate(rows):
            if j == 0 or j % 2 == 0:
                self.rect(x, y + dy * j, sum(widths), dy, INK if not j else PALE)
            u = x
            for s, w in zip(row, widths):
                self.txt(
                    u + 2,
                    y + j * dy + dy * 0.66,
                    s,
                    sz,
                    "#FFFFFF" if not j else INK,
                    j == 0,
                    limit=w - 4,
                )
                u += w

    def notes(self, x, y, w, items):
        for header, lines in items:
            self.txt(x, y, header, 4.6, GREEN, True, limit=w)
            for line in lines:
                y += 7.3
                self.txt(x, y, line, 3.75, INK, limit=w)
            y += 14
        assert y < self.h + 3, y


def books(m):
    sheets = read(OUT / "nest.json")["sheets"]
    page = Book("parts", 297, 210)
    key = []
    detail = []
    for stock, items in sheets.items():
        for id, x0, y0 in items:
            b = m.boards[id]
            for internal in [False, True] if id in COVER else [False]:
                name = id + ("-I" if internal else "")
                side = (
                    "内面镜向定位"
                    if internal
                    else (
                        "外表正读"
                        if id in COVER
                        else ("内件接合面" if b.marks else "立板 · 对位见承板")
                    )
                )
                page.start(f"{name}    /    {b.name}    /    {side}", stock)
                page.part(b, 149 - b.w / 2, 100 - b.h / 2, internal, True)
                page.txt(
                    14,
                    174,
                    f"胶合板   × 1      /      {t:g} mm      /      {b.area:.2f} mm²      /      {b.plane}     {b.group}",
                    3.4,
                    INK,
                    True,
                )
                turn = (
                    "绕竖轴左右翻面"
                    if internal
                    else (
                        "U 反向"
                        if b.flip == "u"
                        else "V 反向"
                        if b.flip == "v"
                        else "轴向不变"
                    )
                )
                page.txt(283, 174, turn, 3.3, GREEN, True, "r")
                desc = (
                    "仅十字为内标，灰色边界为对位参考。内面图不重复计件。"
                    if internal
                    else "红线为外廓与内孔，棕色为雕刻边界。精确节点见同号设计 DXF。"
                    if id in COVER
                    else "紫色十字只在内接面，立板在承板对位。件号与装配 STEP 同名。"
                )
                page.txt(14, 185, desc, 3.2, MUTE)
                page.txt(283, 185, "design/" + name + ".dxf", 3.1, INK, False, "r")
                page.end()
                if not internal:
                    key.append((b, stock, page.idx))
                    for u, v, r in b.circles:
                        X, Y = b.uv(u, v)
                        detail.append([id, f"{X:.3f}", f"{Y:.3f}", f"{2 * r:.3f}"])
    page.save()
    board = Book("nest", 460, 350)
    for name, items in sheets.items():
        for inner in [False, True] if name == "N01" else [False]:
            board.start(
                name
                + (
                    "–I    /    外板内标 · 整张左右镜向"
                    if inner
                    else "    /    整板排版 · 假设幅面 420 × 297"
                ),
                str(len(items)) + " PCS",
            )
            board.rect(20, 29, 420, 297, "#FCFCF9")
            for u, v, U, V in [
                (20, 29, 440, 29),
                (20, 29, 20, 326),
                (440, 29, 440, 326),
                (20, 326, 440, 326),
            ]:
                board.line(u, v, U, V)
            for k, x, y in items:
                b = m.boards[k]
                u = 20 + (420 - x - b.w if inner else x)
                v = 29 + y
                board.part(b, u, v, inner)
                board.txt(u, v - 1.6, k, 2.6, GREEN, True)
            board.end()
    board.save()
    return key, detail


def section(book, m):
    # 从角片、直板和紧固件的真实截面取图。A-A 水平过后盖螺孔中心；B-B 过第一层。
    y0 = C["y"]
    x0 = C["x"]
    s = 4.6
    X, Y = 16, 47
    book.txt(15, 36, "A—A    /    左上角轴剖     Y = %.2f" % y0, 4.8, GREEN, True)
    for b in (
        [m.boards["F01"]]
        + [m.boards["CA%02d" % i] for i in range(1, n + 1)]
        + [m.boards["F02"]]
    ):
        ref = b.region.intersection(LineString([(0, y0), (28, y0)]))
        for geom in sh.get_parts(ref):
            if geom.length < 0.0001:
                continue
            u, _, v, _ = geom.bounds
            book.shape(box(u, b.z, v, b.z + t), X, Y, s, fill=b.color)
        if b.id not in COVER:
            book.txt(150, Y + (b.z + t * 0.72) * s, b.id, 2.9, MUTE)
    h = m.hardware[0]
    z = h["nut_z"]
    nut = hexagon(x0, y0, F["nut_af"]).intersection(LineString([(0, y0), (28, y0)]))
    lo, _, hi, _ = nut.bounds
    book.shape(box(lo, z, hi, z + F["nut_h"]), X, Y, s, fill="#DB9631")
    book.shape(
        union(
            [
                box(x0 - F["shaft_d"] / 2, h["tip"], x0 + F["shaft_d"] / 2, height),
                box(
                    x0 - h["head_d"] / 2,
                    height,
                    x0 + h["head_d"] / 2,
                    height + F["head_h"],
                ),
            ]
        ),
        X,
        Y,
        s,
        fill="#6C7C8B",
    )
    book.txt(150, Y + 6, "F01", 3, INK, True)
    book.txt(150, Y + (back + 1.25) * s, "F02", 3, INK, True)
    book.txt(
        17,
        251,
        "HBA  /  M2 × 9    ·    CA16 螺母腔    ·    盖外另凸 1.25",
        3.7,
        INK,
        True,
    )
    x, y = 201, 49
    book.txt(
        x, 36, "B—B    /    角片与直段     Z = %.3f" % (front + t / 2), 4.8, GREEN, True
    )
    book.shape(m.boards["CA01"].region, x, y, s, fill=TAN)
    book.shape(box(R + S["lap_gap"], 0, 43, t), x, y, s, fill="#94C6BE")
    book.shape(box(0, R + S["lap_gap"], t, 36), x, y, s, fill="#94C6BE")
    book.txt(x + 170, y + 21, "S01", 3.6, GREEN, True)
    book.txt(x + 14, y + 163, "S03", 3.6, GREEN, True)
    book.txt(x + 82, y + 67, "CA01", 4.3, INK, True)
    book.line(x + 31 * s, y + 4.08 * s, x + 33 * s, y + 9 * s)
    book.txt(x + 29 * s, y + 11 * s, f"搭舌 {S['lap']:.2f}", 3.5)
    book.notes(
        204,
        232,
        197,
        [
            (
                f"净搭接 {S['lap'] - S['lap_gap']:.2f}    /    单端名义贴合 {read(OUT / 'fit.json')['lap_area_per_end']:.2f} mm²",
                [
                    f"直段止口 {S['lap_gap']:.2f}，木材与胶层均待试样。角片转向以件号为准。",
                    "A—A 保留 18 层与胶缝，正板永久接合，背板仅靠紧固件压合。",
                    "截面为结构说明图，板件实际大小见同号 1:1 零件页。",
                ],
            )
        ],
    )


def atlas(m, keys, holes):
    b = Book("atlas", 420, 297)

    def start(title, tag):
        b.start(title, tag, "mm     /     审查插图 · 非比例量取")

    start("混合木壳与可拆背板", "T61")
    b.image("hero", 12, 31, 265, 222)
    b.notes(
        287,
        48,
        116,
        [
            (
                "01    设计基准",
                [
                    "220 × 118 × 40.5 mm 名义木壳",
                    "28 mm 角区，指数 3.5，C14 操控",
                    "正背星核 H，外接电源，无电池",
                ],
            ),
            (
                "02    工程图索引",
                [
                    "atlas.pdf     装配、剖面、零件索引",
                    "parts.pdf     单件原大与内面定位",
                    "nest.pdf       四张板与外板内面",
                ],
            ),
            (
                "03    交付边界",
                [
                    "136 件木板，材料名义厚度 2 mm",
                    "不设设备参数，未知孔位均待复核。",
                    "审核、实物与试样未完成。",
                ],
            ),
        ],
    )
    b.txt(
        16,
        269,
        "哈基维利     /     HajiVILI_official     /     Yulsoh & Jutzly",
        4,
        INK,
        True,
    )
    b.end()
    start("六面核对    /    操控与雕刻", "01")
    for idx, id in enumerate(["front", "back", "top", "bottom", "left", "right"]):
        b.image(
            id,
            12 + (idx % 2) * 202,
            [28, 155, 216][idx // 2],
            194,
            [121, 56, 58][idx // 2],
        )
    b.end()
    start("编号爆炸图    /    图示组与装配件号", "02")
    b.image("exploded", 12, 26, 396, 188)
    b.table(
        15,
        218,
        [22, 65, 112, 192],
        [
            ["组", "作用", "主要件号", "核对要点"],
            [
                "01",
                "前板与遮蔽",
                "F01 · JLC / JRC",
                "正板孔与暗圈同心，暗片随轴组后抽。",
            ],
            [
                "02",
                "前层与固定支承",
                "J-L / J-R · K1 / K2 · D01 · L01 · A01",
                "固定在正板的立脚在图中一并拉开，维修时留在壳内。",
            ],
            [
                "03",
                "侧框与捕获螺母",
                "CA01–CD18 · S01–S04 · HBAN 至 HBDN",
                "沿前向后逐层读号。角区 A 左上、B 右上、C 右下、D 左下。",
            ],
            [
                "04",
                "双板共架",
                "MR · ER1 / ER2 · M01/M02 · E01",
                "支架托起两板，不以屏面承受主控荷载。",
            ],
            [
                "05",
                "背板与背钉",
                "F02 · HBA–HBD",
                "图中隐藏线束，拉开距离只供识别。实际次序见维修页。",
            ],
        ],
        dy=9,
    )
    b.end()
    start("角部承力、直板接合与正背连接", "03")
    section(b, m)
    b.end()
    start("前组    /    装配基准与拆卸边界", "04")
    b.image("front-group", 12, 29, 253, 151)
    b.notes(
        274,
        40,
        128,
        [
            (
                "键托 K1 与 K2",
                [
                    "每组按 P1 至 P6 排列，第五片收螺母。",
                    "T1 至 T4 隔开焊点，R 为四臂托，HK 为中钉。",
                    "K1 对应上右下左，K2 对应 X、A、B、Y。",
                ],
            ),
            (
                "摇杆 JL 与 JR",
                [
                    "C 暗圈随前板，M 暗片隔着 B1、B2 覆盖 PCB。",
                    "R1、R2 通过暂定孔固定，F1 至 F4 为可拆立脚。",
                    "孔坐标、行程和垫片保持力必须实测。",
                ],
            ),
            (
                "显示、声光与共架",
                [
                    "DR1、DR2 只承 PCB 长边外带，避开玻璃。",
                    "LR1 至 LR3 落在灯座之间和连接端。",
                    "AR11 至 AR22 支承声板四角。",
                    "MF1 至 MF4 固定于正板，MR 从垫面释放。",
                ],
            ),
        ],
    )
    rows = [["界面", "名义位置或尺寸", "核验要求"]]
    for label, design, check in [
        ("屏 AA", "83.52 × 55.68", "横竖各留 0.60，玻璃距前板 0.40"),
        ("键帽", "名义露出 2.50", "按下 1.50 后余 1.00，焊点背隙 1.667"),
        ("轴圈", "前孔 R14.25，圈 R13.60", "连续转角至 35°，实际枢轴、按压量待核"),
        (
            "暗片",
            f"方窗 {I['mask_width']:.2f}，局部让位 R{I['mask_relief']:.2f}",
            f"轴向扩 {Q['lip_guard']:.2f} 后余 {read(OUT / 'motion.json')['guard']['JLM']['gap']:.3f}，优先试配",
        ),
        ("背板", "孔 D2.60，头 D3.60", "配合、木材承压与螺母保持力待核"),
    ]:
        rows.append([label, design, check])
    b.table(16, 190, [46, 81, 118], rows, dy=11, sz=3.55)
    b.end()
    start("共架与线束    /    端口开窗", "05")
    b.image("open", 13, 31, 251, 149)
    b.image("bottom", 13, 186, 251, 86)
    b.notes(
        275,
        42,
        127,
        [
            (
                "橙色    八键至 E01",
                [
                    "两端 Y109.20，中央 Y110.80，底部 Z33。",
                    "端部绕过 5 mm 搭舌，保留原通道截面。",
                    "按键 PCB 斜放，禁止把线束压入转角。",
                ],
            ),
            (
                "青色    信号至 M01/M02",
                [
                    "沿上侧和两肩汇入排针，D01 与天线预留",
                    "名义相距 2.43。通道是占位，未验证弯曲半径、",
                    "实线束容量、接头深度与维修余线。",
                ],
            ),
            (
                "底板 S02    正读坐标",
                [
                    "接口以装配 X、Z 定位。左侧两窗合成阶梯口。",
                    "DC      X94–108      Z10.35–26.35",
                    "MICRO    X108–122    Z10.35–19.35",
                    "USB-C    X130–144    Z10.35–19.35",
                    "字标只作识别。电源兼容性由加工负责人核实。",
                ],
            ),
        ],
    )
    b.end()
    start("装配顺序与分组维修", "06")
    b.table(
        14,
        36,
        [23, 83, 136, 148],
        [
            ["序", "前置条件", "装配核对", "维修与退回条件"],
            [
                "01",
                "G2 尺寸、方向与无电试配",
                "CA 至 CD 分角，01 靠正板，18 靠背板。",
                "逐角核高度和孔轴，确认锁母不转、不窜。",
            ],
            [
                "02",
                "木件与胶层试样由创作者认可",
                "侧板端对止口、内搭舌贴合，正板接合。",
                "固定圈、轴座、屏承轨和承脚位置用内面图复核。",
            ],
            [
                "03",
                "灯声、右键、左键、显示各自成组",
                "检验胶区、焊点与排针方向，屏只压 PCB 支承带。",
                "禁止借孔硬拔。先移出整个键托或整组声光板。",
            ],
            [
                "04",
                "摇杆回中，暗片随轴组",
                "右轴、左轴分别从背侧落位，再核下压及回中。",
                "全部轴孔为假设，确认后才允许采用螺钉方案。",
            ],
            [
                "05",
                "MR 与两板、局部插头预组",
                "承脚落位后检查端口、走线与天线，保持背板净空。",
                "共架从四个承脚释放，维修不触碰屏面。",
            ],
            [
                "06",
                "分束预留、点检内标与松动",
                "背板只用 HBA–HBD。名义头高在板外另计。",
                "背板严禁上胶。反复拆装和保持力待实物审查。",
            ],
        ],
        dy=13,
        sz=3.4,
    )
    b.notes(
        16,
        152,
        188,
        [
            (
                "维修次序    /    无电状态，按组取出",
                [
                    "先解除背钉、取下 F02，释放公共线束。",
                    "M/E 共架 → 左轴 → 右轴 → 屏 → 左键 → 右键 → 灯 → 声。",
                    "沿 +Z 后抽，局部插头随组，移出后再处理受阻插接。",
                    "拆装界面垫应可更换。胶层脱开力、余线和工具实物复核。",
                ],
            ),
            (
                "不可逆接合",
                [
                    "PVA 优先用于木与木。捕获螺母失效可能需要换框，",
                    "封闭前必须检验。内部木柱与暗圈永久随正板。",
                ],
            ),
        ],
    )
    b.notes(
        221,
        152,
        181,
        [
            (
                "放行条件    /    本版全部开放",
                [
                    "G2  量具、基准、三次读数及证据归档。",
                    "G2b  同材切缝、板厚分布、胶层、孔配和细线试样。",
                    "G3 / G4  加工负责人核实电气安全，创作者确认方案。",
                    "G5  无电试装、握持、全行程、天线和分组拆装。",
                    "G6  修订 DXF，复查图层、镜向、闭线，创作者书面签字。",
                ],
            ),
            (
                "创作者复核记录",
                [
                    "审核人 __________________    日期 ______________",
                    "修订号 __________________    结论 ______________",
                ],
            ),
        ],
    )
    b.end()
    start("分层与基准    /    防止内外面混用", "07")
    b.table(
        14,
        37,
        [60, 22, 56, 132, 120],
        [["图层", "ACI", "线型", "用途", "归档范围"]]
        + [
            [
                k,
                v,
                "CONTINUOUS",
                desc,
                "只留在原始工程图"
                if k.startswith("REF")
                else "内部基准面"
                if k == "MARK_POSITION"
                else "原图与白名单副本",
            ]
            for k, (v, desc) in LAYERS.items()
        ],
        dy=11,
        sz=3.6,
    )
    b.notes(
        16,
        157,
        188,
        [
            (
                "外板 F01、F02、S01–S04",
                [
                    "外观图与内标图分开。-I 只留内面十字，U 坐标镜向。",
                    "内面图灰色轮廓仅供对位，机器副本已剔除。",
                    "零件坐标先按正读左上建表，DXF 的 Y 向上。",
                ],
            ),
            (
                "内件定位",
                [
                    "立板在承板对位，ER2 相对 ER1 沿 Y 加 28。",
                    "角件朝向以 parts.csv 翻轴栏及 registration.json 为准。",
                    "贴合垫必须不透光，装配后复查缝隙和斜视孔口。",
                ],
            ),
        ],
    )
    b.notes(
        220,
        157,
        182,
        [
            (
                "图版边界",
                [
                    "图纸只给设计几何，切缝补偿暂为零。",
                    "雕刻路径用奇偶填充识别，字形已矢量化。",
                    "键帽图标保留在渲染参考，未写入木件加工层。",
                ],
            ),
            (
                "索引读法",
                [
                    "N01 至 N04 为示例幅面，各件仅计一次。",
                    "下一组索引末列为 parts.pdf 页号。",
                    "孔表的 U、V 以零件正读左上为原点，V 向下。",
                ],
            ),
        ],
    )
    b.end()
    for k in range(0, len(keys), 32):
        b.start(
            "板件分类索引    /    %03d – %03d" % (k + 1, min(k + 32, len(keys))),
            "INDEX",
            "mm    /    每号一件",
        )
        for col in range(2):
            entries = keys[k + 16 * col : min(k + 16 * (col + 1), len(keys))]
            if not entries:
                continue
            rows = [["件号", "名称", "展开宽 × 高", "组", "板号", "页"]]
            for q, stock, page in entries:
                rows.append(
                    [q.id, q.name, f"{q.w:.3f} × {q.h:.3f}", q.group, stock, page]
                )
            b.table(14 + col * 200, 36, [26, 55, 52, 22, 23, 13], rows, dy=13, sz=3.7)
        b.end()
    b.start(
        "圆孔坐标表    /    各件正读左上为原点", "DATUM", "mm    /    U 向右，V 向下"
    )
    for i in range(3):
        block = holes[i * 20 : (i + 1) * 20]
        if block:
            b.table(
                14 + i * 132,
                35,
                [30, 32, 32, 30],
                [["件号", "U", "V", "直径"]] + block,
                dy=11,
                sz=3.7,
            )
    b.txt(
        16,
        276,
        "圆孔以外的矩形窗、六角腔及阶梯槽见同号 DXF。摇杆孔组仅为装配假设。",
        3.6,
        MUTE,
    )
    b.end()
    b.save()
    print(
        "PDF",
        b.idx,
        "review pages,",
        len(keys),
        "parts,",
        len(holes),
        "round holes",
        flush=True,
    )


if __name__ == "__main__":
    m = Project()
    atlas(m, *books(m))
