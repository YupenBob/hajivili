"""T47 · 等视角消融、转角、品牌和尺度评审。NOT FOR FABRICATION。"""

import json
from io import BytesIO
import cairosvg
import numpy as np
from PIL import Image, ImageDraw
from studio import BG, DARK, PALE, ACCENT, text, save, shot
from unit import OLD, REF, OUT, BASE, FINAL, CASES, sha, dump
from geometry import TEMP, SCALE
from pixels import ART
from graphics import Drawing


def png(data, w):
    return Image.open(
        BytesIO(cairosvg.svg2png(bytestring=data, output_width=w))
    ).convert("RGBA")


def original():
    # T44 只读前层。相同帽标、材质、屏幕和相机控制观察变量。旧图的说明在壳体之外。
    path = OLD / "results" / "C14-A.svg"
    arr = np.asarray(png(path.read_bytes(), 228 * SCALE))[:, :, 3]
    raw = (TEMP / "C14B.raw").read_bytes()
    with (TEMP / "C14old.raw").open("wb") as fp:
        fp.write(raw[:8])
        arr[SCALE * 4 : SCALE * 122, SCALE * 4 : SCALE * 224].tofile(fp)
        fp.write(raw[8 + SCALE * SCALE * 220 * 118 :])
    return sha(path)


def compare():
    hu = original()
    board = Image.new("RGB", (2340, 806), BG)
    draw = ImageDraw.Draw(board)
    controls = Image.new("RGB", (1840, 2360), BG)
    cd = ImageDraw.Draw(controls)
    for i, (scheme, title, lines) in enumerate(
        [
            (
                "A",
                "全部留空",
                ["删除轮廓、刻度和辅线", "只保留键帽功能符号", "重点集中，屏侧较空"],
            ),
            (
                "B",
                "两组星芒",
                ["取消键组与摇杆外圈", "星芒在留白处成对呼应", "推荐此案，保留呼吸感"],
            ),
            (
                "C",
                "短弧与方向标",
                ["分段弧线提示摇杆", "四个尖点标出键组方向", "指向与帽标重复"],
            ),
        ]
    ):
        view = shot((1350, 745), 232, scheme=scheme, samples=3, ss=2)
        y = 14 + i * 780
        controls.paste(view, (18, y))
        text(cd, (1432, y + 185), scheme, 75, ACCENT, True)
        text(cd, (1432, y + 285), title, 40, DARK, True)
        for j, line in enumerate(lines):
            text(cd, (1432, y + 380 + j * 55), line, 28, PALE)
        if scheme == "B":
            old = shot(view.size, 232, scheme="old", p=BASE, samples=3, ss=2)
            for col, (tile, tag, desc) in enumerate(
                [
                    (old, "C14    /    R2.1 · A", "16 mm 转角，旧图层保留原样"),
                    (
                        view,
                        "HajiVILI-H1    /    R2.2 · B",
                        "28 mm 转角，统一边框与品牌",
                    ),
                ]
            ):
                x = 24 + 1162 * col
                board.paste(
                    tile.resize((1140, 629), Image.Resampling.LANCZOS), (x, 105)
                )
                text(draw, (x + 32, 68), tag, 36, DARK, True)
                text(draw, (x + 32, 763), desc, 28, PALE)
    save(
        board,
        "before-after",
        "同尺度比较    /    C14 与本轮推荐",
        "共用灯光、空白屏和键帽功能标记     ·     左图取原 C14-A.svg，右图取 front-B.svg",
    )
    save(
        controls,
        "controls",
        "控制区取舍    /    三案共用同一装配",
        "三幅同尺度、同照明     ·     标准十字与菱形不变，均保留遮蔽圈",
    )
    return hu


def corners():
    # 同一物理左下角。背视时 X 反向。尺寸由各自 OCCT 实体投射。
    board = Image.new("RGB", (2490, 2040), BG)
    d = ImageDraw.Draw(board)
    samples = json.loads((OUT / "corners.json").read_text())["candidates"]
    for i, p in enumerate([BASE, *CASES.values(), FINAL]):
        x = 32 + (i % 3) * 820
        y = 36 + (i // 3) * 995
        if p == FINAL:
            desc = "推荐   ·   10 × 8.75   /   削角柱"
            clearance = json.loads((OUT / "pillar.json").read_text())["post_wire_gap"]
        else:
            b = samples[i]["b"]
            desc = ("C14   ·   " if not i else "") + f"{b:g} × {b:g}   /   方柱"
            report = json.loads(
                (
                    (OLD / "results" if not i else OUT) / (p.code + "-audit.json")
                ).read_text()
            )
            clearance = report["minimum_mm"]["skin"][0]
        text(
            d,
            (x + 19, y + 46),
            f"{p.corner} mm     /     n = {p.n:g}",
            37,
            ACCENT if p == FINAL else DARK,
            True,
        )
        text(d, (x + 19, y + 112), desc, 29, PALE)
        board.paste(shot((786, 425), 232, p=p, ss=2, samples=2), (x, y + 148))
        for j, mode in enumerate(["closed", "inside"]):
            board.paste(
                shot(
                    (384, 322),
                    33.4,
                    view="back",
                    center=(14, p.h - 11, 20),
                    p=p,
                    mode=mode,
                    ss=2,
                    samples=3,
                ),
                (x + 400 * j, y + 583),
            )
        text(
            d,
            (x + 16, y + 950),
            ("外部最小" if i == 0 else "键线至角柱") + f"   {clearance:.3f} mm",
            26,
            PALE,
        )
    save(
        board,
        "corners",
        "轮廓与紧固    /    角区尺寸 × 超椭圆指数",
        "统一使用 B 装饰以隔离变量     ·     每组下排为同一左下角的背面、开盖放大图     ·     柱心距相邻两边，单位 mm",
    )


def study():
    board = Image.new("RGB", (2160, 1410), BG)
    draw = ImageDraw.Draw(board)

    def asset(path, w, x, y):
        im = png(path.read_bytes(), w)
        board.paste(im, (x, y), im)

    for x, source, label in [
        (80, REF / "clover-logo.svg", "用户原稿"),
        (580, OUT / "monochrome.svg", "单色反白"),
    ]:
        asset(source, 402, x, 61)
        text(draw, (x + 201, 514), label, 30, PALE, anchor="mm")
    asset(OUT / "wordmark.svg", 965, 1070, 155)
    text(draw, (1552, 514), "自绘字标   /   上下伸部共 11 格", 30, PALE, anchor="mm")
    draw.line((78, 588, 2082, 588), fill="#d4c8b5", width=2)
    scene = Drawing("scene", 158, 20)
    from graphics import meadow

    meadow(scene, 79, 16.9)
    name = OUT / "scene.svg"
    name.write_text(scene.svg())
    asset(name, 2000, 80, 623)
    for k, x in [("mushroom", 157), ("block", 603)]:
        pitch = 17
        for r, row in enumerate(ART[k]):
            for c, v in enumerate(row):
                xx = x + c * pitch
                yy = 965 + r * pitch
                draw.rectangle(
                    (xx, yy, xx + pitch - 1, yy + pitch - 1),
                    fill="#542b19" if v == "#" else "#f1e4d4",
                    outline="#dfcdb9",
                )
    text(draw, (1086, 1033), "22 × 22   /   0.56 mm", 49, ACCENT, True)
    for j, line in enumerate(
        [
            "问号的弯钩与落点分开两格，四角留铆点。",
            "右缘和底沿加厚一格，方块浮离台地。",
            "格线供审阅，图层中相邻像素已合并。",
        ]
    ):
        text(draw, (1086, 1145 + j * 68), line, 32, DARK)
    save(
        board,
        "identity",
        "识别与细节    /    原稿、字标、像素地景",
        "细节放大，非物理比例     ·     问号两格空隙名义宽度 1.12 mm     ·     颜色和细节保留以同材试样为准",
    )


if __name__ == "__main__":
    study()
    old = compare()
    corners()
    dump(
        "proofs.json",
        old_front=old,
        scene=sha(OUT / "scene.svg"),
        source="CAD · mesh.json + graphics.json",
    )
