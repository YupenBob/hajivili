"""D59 • MASTER 原大 A1 索引与外板镜向页。NOT FOR FABRICATION。"""

from sheets61 import Book, INK, GREEN, RED, MUTE, PALE, COPPER
from core import OUT, read, MARK
from assembly61 import Project, COVER
import pypdfium2 as pdfium


def render(page, target, scale):
    sheet = page.render(scale=scale)
    im = sheet.to_pil().convert("RGB")
    from PIL.PngImagePlugin import PngInfo

    meta = PngInfo()
    meta.add_text("Status", MARK)
    im.save(target, pnginfo=meta, dpi=(72 * scale, 72 * scale))


def poster(m, d):
    W, H = d["size"]
    book = Book("MASTER", 841, 594)
    X, Y = 20, 63
    col = 466
    assert X + W <= col - 12 and H < 450
    for inner in [False, True]:
        title = (
            "MASTER-I    /    外板内面定位     ·     左右镜向"
            if inner
            else "MASTER    /    单板紧凑总图     ·     136 件"
        )
        book.start(
            title,
            "T61    ·    D59",
            "A1     /     mm      /      1:1      /      量取以同名 DXF 为准",
        )
        book.txt(X, 37, f"{W} × {H} mm    /    局部占料框", 6.4, INK, True)
        book.txt(
            X + W,
            37,
            f"留边 {d['margin']:g}   /   件距 ≥ {d['gap']:g}   /   切缝未补偿",
            4.1,
            GREEN,
            True,
            "r",
        )
        book.txt(
            X,
            48,
            "U 向右     ·     V 向下     ·     以左上角为局部零点。外围矩形和绿色件号仅供审阅。",
            3.7,
            MUTE,
        )
        book.rect(X, Y, W, H, "#EEF4F2")
        e = d["margin"]
        book.rect(X + e, Y + e, W - 2 * e, H - 2 * e, "#FFFFFF")
        for i, j, u, v in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
            book.line(X + i, Y + j, X + u, Y + v, INK, 0.32)
        book.line(X, Y - 6, X + W, Y - 6, GREEN)
        book.line(X - 6, Y, X - 6, Y + H, GREEN)
        for x in [X, X + W]:
            book.line(x, Y - 8, x, Y - 4, GREEN)
        for y in [Y, Y + H]:
            book.line(X - 8, y, X - 4, y, GREEN)
        book.txt(X + W / 2, Y - 7, str(W), 3.4, GREEN, True, "c")
        book.txt(X - 7, Y + H / 2, str(H), 3.3, GREEN, True, "r")
        items = [a for a in d["items"] if not inner or a["id"] in COVER]
        # 面板先绘，屏窗内的独立角片后绘。
        for a in sorted(items, key=lambda a: a["id"] not in COVER):
            q = m.boards[a["id"]]
            book.part(
                q, X + (a["inside_x"] if inner else a["x"]), Y + a["y"], inside=inner
            )
        for a in items:
            k = a["id"]
            x, y = a["label"]
            if inner:
                x = W - x
            sz = min(3.0, max(1.3, a["w"] * 0.38), a["h"] * 0.74)
            if k.startswith("C"):
                sz = 2.18
            if k.startswith("F"):
                sz = 2.45
            book.txt(
                X + x,
                Y + y + sz * 0.32,
                k + ("-I" if inner else ""),
                sz,
                GREEN,
                True,
                "c",
                limit=min(a["w"] + 2, 23),
            )
        book.txt(X, 509, "图层索引   /   以层名区分，颜色为审阅示意", 4.2, INK, True)
        for i, (tag, desc, color) in enumerate(
            [
                ("CUT_OUTER / CUT_INNER", "闭合外廓、孔槽", RED),
                ("ENGRAVE_ART / ENGRAVE_LOGO", "图案、标志和字标", COPPER),
                ("MARK_POSITION", "内部接合十字", "#B3009F"),
                ("REF_*", "尺寸、件号、图框及说明", GREEN),
            ]
        ):
            x = X + (i % 2) * 213
            y = 521 + 10 * (i // 2)
            book.line(x, y - 1.5, x + 8, y - 1.5, color, 0.75)
            book.txt(x + 11, y, tag, 3.3, color, True)
            book.txt(x + 92, y, desc, 3.45, INK)
        book.txt(
            X,
            548,
            "外板只能在 -I 图出现定位十字。相邻内件各按单件正读面，翻轴见 CSV。切勿合并为同面。",
            4.0,
            RED,
            True,
        )
        book.txt(
            X,
            560,
            "板材、纹理、翻面配准、切缝与工艺待创作者确认。大板可超过 3 × 2 m，未测实际幅面。",
            3.65,
            MUTE,
        )
        if not inner:
            book.txt(
                col,
                38,
                "件号索引    /    每号一件，尺寸为正读展开外接框",
                5.3,
                INK,
                True,
            )
            rows = [["件号", "组", "数量", "宽 × 高   mm", "内标面"]]
            for a in items:
                k = a["id"]
                b = m.boards[k]
                face = (
                    "-I"
                    if k in COVER
                    else ("承板" if not b.marks else ("+Z" if b.flip == "u" else "-Z"))
                )
                rows.append([k, b.group, "1", f"{b.w:.3f} × {b.h:.3f}", face])
            for i in range(2):
                book.table(
                    col + i * 183,
                    47,
                    [33, 31, 21, 65, 23],
                    [rows[0]] + rows[1 + 68 * i : 1 + 68 * (i + 1)],
                    6.84,
                    3.12,
                )
            book.txt(
                col,
                535,
                "CA / CB / CC / CD    ·    01 靠正板，18 靠背板。交错排布与叠层次序无关。",
                3.8,
                INK,
                True,
            )
            book.txt(
                col,
                547,
                "CB07、CD07 位于 F01 屏窗余料区，分件时单独点收。外板的 -I 图不重复计件。",
                3.8,
                GREEN,
                True,
            )
            book.txt(
                col,
                559,
                f"净料 {d['net'] / 1e6:.6f} m²    /    占料 {d['area'] / 1e6:.6f} m²    /    区内余量 {d['unused'] / 1e6:.6f} m²    /    利用率 {d['net'] / d['area']:.2%}",
                3.95,
                INK,
            )
        else:
            book.txt(
                col, 40, "六件内标对照    /    只保留 MARK_POSITION", 5.5, INK, True
            )
            rows = [["件号", "正面 U", "镜面 U", "两面 V", "宽", "高", "十字数"]]
            for a in items:
                rows.append(
                    [
                        a["id"] + "-I",
                        *[f"{a[z]:.3f}" for z in ["x", "inside_x", "y", "w", "h"]],
                        str(len(m.boards[a["id"]].marks)),
                    ]
                )
            book.table(col, 54, [48, 48, 48, 48, 50, 50, 46], rows, 12, 4.0)
            for j, (title, txt) in enumerate(
                [
                    (
                        "01    对位基准",
                        [
                            f"局部翻面框宽 {W}，点 U’ = {W} − U，件左缘 U’ = {W} − U − 件宽，V 不变。",
                            "母板整体左右翻转时，局部框在母板上的新左缘为实际板宽减去原框左缘和局部框宽。",
                            "母板实际宽度和原点未测，禁止直接把局部坐标当整张母板坐标。",
                        ],
                    ),
                    (
                        "02    同一套件的两个面",
                        [
                            "本页灰色轮廓只作比对。MASTER-I 的机器副本没有切割线、装饰或参考层。",
                            "正读 MASTER 的外板仅含切口与外饰。内件的十字随单件正读图，不重复翻面。",
                            "用 F01 的灯声孔、S02 的阶梯窗确认左右。错向、错位或漏标时隔离该批。",
                        ],
                    ),
                    (
                        "03    归档与质量门",
                        [
                            "136 件总数对应 parts.csv。局部坐标见 master.csv，内标配对见 registration.json。",
                            "未实测定位误差。须由创作者核验翻面试样与合盖遮挡，确认端口和开孔斜视不可见。",
                            "工艺和现场安全由加工负责人负责。T50b 修订图与创作者书面放行前禁止加工。",
                        ],
                    ),
                ]
            ):
                y = 172 + j * 102
                book.rect(col, y - 10, 350, 72, PALE)
                book.txt(col + 8, y + 6, title, 5.6, GREEN, True)
                for n, line in enumerate(txt):
                    book.txt(col + 8, y + 21 + n * 12, line, 4.25, INK, limit=330)
            book.txt(col, 512, "复核记录    /    创作者", 5.3, INK, True)
            book.txt(
                col,
                532,
                "版次 __________________     批次 __________________     配准误差 __________________ mm",
                4.1,
                INK,
            )
            book.txt(
                col,
                552,
                "实物证据 ____________________________     签字 __________________     日期 _______________",
                4.1,
                INK,
            )
        book.end()
    book.save()
    pdf = pdfium.PdfDocument(OUT / "MASTER.pdf")
    for i, stem in enumerate(["MASTER", "MASTER-I"]):
        render(pdf[i], OUT / "preview" / (stem + ".png"), 2.5)
    print("A1 MASTER + MASTER-I", W, H, flush=True)


if __name__ == "__main__":
    poster(Project(), read(OUT / "master.json"))
