"""T54 · 真实装配六面、同机位对比和光照图。NOT FOR FABRICATION。"""

from lineage import WORK, OUT, PRE, MARK, REF
from PIL import Image, ImageDraw
from functools import partial
import geometry

geometry.TEMP = WORK
import studio as s
from views import text

PAPER = "#f8f6ef"
INK = "#32251c"
COPPER = "#864220"
GRAY = "#685c4e"
shot = partial(s.shot, scheme="new")


def preview():
    for view in ("front", "back"):
        shot((1440, 780), 232, view, samples=3).save(WORK / (view + ".png"))
    for key in ("old", "ink", "new", "clear"):
        shot(
            (660, 230), 58, "front", center=(110, 15, 0), scheme=key, ss=2, samples=2
        ).save(WORK / (key + ".png"))


import sys


def board(body, name, title, detail):
    w, h = body.size
    im = Image.new("RGB", (w, h + 184), PAPER)
    im.paste(body, (0, 104))
    d = ImageDraw.Draw(im)
    text(d, (54, 53), title, 40, INK, True)
    text(d, (w - 54, 55), "HajiVILI-H1     /     R2.2.1", 28, COPPER, True, "rm")
    text(d, (54, h + 140), detail, 26, GRAY)
    text(d, (w - 54, h + 140), MARK, 24, COPPER, True, "rm")
    im.save(PRE / (name + ".jpg"), quality=96, subsampling=0, optimize=True)


def final():
    for tag, title, detail in [
        (
            "front",
            "正面    /    短弧与方向标",
            "保留八段短弧、八个尖点、双中心标和屏侧星芒     ·     铭牌宽 50.8 mm",
        ),
        (
            "back",
            "背面    /    可拆背板",
            "三叶草缩至原尺寸的 64%     ·     两侧短线各长 8 mm，保留四角紧固位置",
        ),
    ]:
        img = shot((2420, 1320), 242, tag, ss=2, samples=5)
        board(img, tag, title, detail)
        img.save(WORK / (tag + "-final.png"))


def lighting():
    for tag, view, floor, title in [
        ("front", (-0.34, -0.54, 1), 40.60, "前视    /    屏幕与操控"),
        ("back", (0.37, 0.47, -1), -12.30, "后视    /    背板与顶边"),
    ]:
        img = shot((2420, 1610), 279, view, lens=535, floor=floor, ss=2, samples=12)
        board(
            img,
            "light-" + tag,
            title,
            "哈基维利     /     浅木与深棕的光照模拟     ·     原版机械装配，更新六面显示层",
        )


def sides():
    # 四个视图均为 9 px/mm，保留摇杆突出和板缝。
    im = Image.new("RGB", (2400, 2070), PAPER)
    d = ImageDraw.Draw(im)
    for name, title, x, y, span in [
        ("top", "顶面", 120, 70, 240),
        ("bottom", "底面", 120, 750, 240),
        ("left", "左侧", 20, 1430, 130),
        ("right", "右侧", 1210, 1430, 130),
    ]:
        img = shot(
            (span * 9, 558), span, name, center=(110, 59, 14.15), ss=2, samples=4
        )
        im.paste(img, (x, y))
        text(d, (x + 47, y - 26), title, 30, COPPER, True)
    board(
        im,
        "sides",
        "四侧    /    连续边带",
        "同尺度正投影     ·     顶边、端口标记、握持区与接缝沿用 R2.2     ·     接口仅作位置识别",
    )


def compare():
    w, h = 1600, 870
    im = Image.new("RGB", (3330, 2020), PAPER)
    d = ImageDraw.Draw(im)
    for i, (version, title) in enumerate(
        [("old", "R2.2   /   C"), ("new", "R2.2.1   /   C")]
    ):
        x = 33 + 1664 * i
        text(d, (x + 65, 60), title, 42, COPPER if i else GRAY, True)
        for j, side in enumerate(("front", "back")):
            tile = shot((w, h), 236, side, scheme=version, ss=2, samples=3)
            im.paste(tile, (x, 100 + j * 946))
    d.line((1665, 26, 1665, 1980), fill="#d6c9b9", width=2)
    d.line((95, 1009, 3230, 1009), fill="#d6c9b9", width=2)
    board(
        im,
        "compare",
        "同尺度复核    /    正面与背面",
        "左列为 R2.2 C 原稿，右列为本轮正式稿     ·     同一网格、相机、光源与取景范围",
    )


def logos():
    from io import BytesIO
    import cairosvg

    im = Image.new("RGB", (2480, 1620), PAPER)
    d = ImageDraw.Draw(im)
    # 左侧使用原始曲线，右侧为实际机身顶带轮廓和灯孔的同尺度放大。
    for i, (variant, title, note) in enumerate(
        [
            ("old", "R2.2 原实心", "外形清楚，深色块较重"),
            ("ink", "轮廓与深色叶柄", "缩至 66%，叶柄仍显厚"),
            ("new", "轮廓与留白叶柄", "正式稿    /    叶面和叶柄透木色"),
            ("clear", "移去标志作对照", "双线间失去焦点，仅供比较"),
        ]
    ):
        y = 18 + i * 397
        if i == 0:
            raw = (REF / "clover-logo.svg").read_bytes()
            title2 = "用户原稿"
        else:
            raw = (OUT / "clover-front.svg").read_bytes() if i == 2 else None
            title2 = "单色曲线"
        if raw:
            img = cairosvg.svg2png(bytestring=raw, output_width=255, output_height=255)
            img = Image.open(BytesIO(img)).convert("RGBA")
            im.paste(img, (66, y + 30), img)
            text(d, (193, y + 325), title2, 26, GRAY, anchor="mm")
        text(d, (418, y + 144), title, 40, COPPER if i == 2 else INK, True)
        text(d, (418, y + 221), note, 26, GRAY)
        im.paste(
            shot(
                (1520, 348), 116, center=(110, 15, 0), scheme=variant, ss=2, samples=4
            ),
            (914, y + 8),
        )
        if i < 3:
            d.line((52, y + 378, 2412, y + 378), fill="#dfd5c4", width=2)
    board(
        im,
        "clover",
        "三叶草    /    减重对照",
        "左侧为原稿及正式曲线放大，右侧为同一台机身的顶带局部     ·     深色叶柄和无标志只用于比较",
    )


if __name__ == "__main__":
    jobs = dict(
        final=final,
        lighting=lighting,
        sides=sides,
        compare=compare,
        logos=logos,
        test=preview,
    )
    for key in sys.argv[1:] or ["final", "lighting", "sides", "compare", "logos"]:
        jobs[key]()
