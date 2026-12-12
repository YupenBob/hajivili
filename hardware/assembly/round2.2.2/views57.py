"""T57 · 同网格、相机和光照，读取已导出的真实 SVG。NOT FOR FABRICATION。"""

from hashlib import sha256
import numpy as np
from PIL import Image, ImageDraw
from original import CACHE, OUT, BEFORE, old, record
from star import panels, X, Y, BACK_Y
from palette import FACE_ORDER
from showcase import mesh_stream

old.geometry.TEMP = CACHE
import studio
from views import text


def masks():
    mesh = np.load(CACHE / (old.PRODUCT + ".npy"))
    digest = sha256(mesh_stream(mesh)).hexdigest()
    assert digest == old.read(OUT / "structure.json")["vertex_stream_sha256"]
    drawings = panels()
    diffs = {}
    scale = old.geometry.SCALE
    with (CACHE / (old.PRODUCT + "T57.raw")).open("wb") as fp:
        for name in FACE_ORDER:
            g = drawings[name]
            path = OUT / (g.name + ".svg")
            assert path.read_text() == g.svg()
            array = old.geometry.alpha(path, g)
            if name in ("front", "back"):
                prior = old.geometry.alpha(BEFORE / path.name, g)
                y, x = np.where(array != prior)
                box = [
                    int(x.min()) / scale,
                    int(y.min()) / scale,
                    int(x.max() + 1) / scale,
                    int(y.max() + 1) / scale,
                ]
                a, b, c, d = (90, 10, 130, 20) if name == "front" else (99, 25, 121, 46)
                assert box[0] >= a and box[1] >= b and box[2] <= c and box[3] <= d, box
                assert (
                    array[
                        int((Y if name == "front" else BACK_Y) * scale), int(X * scale)
                    ]
                    == 0
                )
                diffs[name] = dict(bounds=box, pixels=len(x))
                print("alpha changes, mm", name, box, "pixels", len(x), flush=True)
            else:
                assert path.read_bytes() == (BEFORE / path.name).read_bytes()
            np.array(array.shape[::-1], "<i4").tofile(fp)
            array.tofile(fp)
    record(
        "render.json",
        vertex_stream_sha256=digest,
        alpha_scale=scale,
        changes=diffs,
        sources={g.name: old.sha(OUT / (g.name + ".svg")) for g in drawings.values()},
        texture_sha256=old.sha(CACHE / (old.PRODUCT + "T57.raw")),
    )


PAPER = "#f8f6ef"
INK = "#32251c"
ACCENT = "#864220"
NOTE = "#675e54"


def board(img, key, heading, caption):
    w, h = img.size
    out = Image.new("RGB", (w, h + 184), PAPER)
    out.paste(img, (0, 104))
    pen = ImageDraw.Draw(out)
    text(pen, (54, 53), heading, 40, INK, True)
    text(pen, (w - 54, 55), "HajiVILI-H1     /     R2.2.2", 28, ACCENT, True, "rm")
    text(pen, (54, h + 140), caption, 26, NOTE)
    text(pen, (w - 54, h + 140), old.MARK, 24, ACCENT, True, "rm")
    out.save(OUT / "preview" / (key + ".jpg"), quality=96, subsampling=0, optimize=True)


def shot(key, *args, **kw):
    # 中断恢复仅在网格、纹理和渲染参数完全匹配时读取缓存。
    recipe = (
        old.sha(CACHE / (old.PRODUCT + ".npy")),
        old.sha(CACHE / (old.PRODUCT + kw["scheme"] + ".raw")),
        old.sha(old.V22 / "light.cpp"),
        old.sha(old.V22 / "studio.py"),
        args,
        kw,
    )
    fp = CACHE / (key + "-" + sha256(repr(recipe).encode()).hexdigest()[:18] + ".png")
    if fp.exists():
        print("reuse", fp.name, flush=True)
        with Image.open(fp) as im:
            return im.copy()
    image = studio.shot(*args, **kw)
    tmp = fp.with_suffix(".tmp.png")
    image.save(tmp)
    tmp.replace(fp)
    print("saved", fp.name, flush=True)
    return image


def comparison(current):
    # 同一相机 2420 × 1320、视野宽 242 mm。历史图只引用 T54 已有的产品投影区。
    sheet = Image.new("RGB", (3480, 2110), PAPER)
    pen = ImageDraw.Draw(sheet)
    prev = old.read(BEFORE / "validation.json")
    for i, (side, cy) in enumerate([("front", Y), ("back", BACK_Y)]):
        with Image.open(BEFORE / "preview" / (side + ".jpg")) as plate:
            assert plate.size == (2420, 1504)
            archive = plate.crop((0, 104, 2420, 1424))
        # 遮住归档标志与其抗锯齿边缘，覆以测量区标记，不为旧机身虚构新图案。
        w, h = prev[side]["logo"]["after"]
        x, y = 1210, 660 + round((cy - 59) * 10)
        a, b = round(w * 5) + 7, round(h * 5) + 7
        layer = ImageDraw.Draw(archive)
        layer.rectangle(
            (x - a, y - b, x + a, y + b), fill="#e8e2d7", outline=NOTE, width=2
        )
        text(layer, (x, y), "旧标", 30, NOTE, True, "mm")
        for j, frame in enumerate([archive, current[side]]):
            pos = (36 + 1720 * j, 105 + i * 1002)
            sheet.paste(frame.resize((1660, 905), Image.Resampling.LANCZOS), pos)
            label = (
                ("R2.2.1 C    /    归档    ·    旧标宽 %.2f mm" % w)
                if j == 0
                else (
                    "R2.2.2 C    /    星核 H    ·    宽 "
                    + ("11.5" if i == 0 else "20")
                    + " mm"
                )
            )
            text(
                pen,
                (pos[0] + 75, pos[1] - 48),
                label,
                36,
                NOTE if j == 0 else ACCENT,
                True,
            )
    pen.line((1730, 26, 1730, 2050), fill="#d7ccbb", width=2)
    board(
        sheet,
        "compare",
        "同尺度对照    /    正面与背面",
        "灰框仅遮挡归档标志，框内文字为说明     ·     两列共用装配、光照、相机与比例",
    )


def render():
    current = {}
    for side, title, detail in [
        (
            "back",
            "背面    /    星核 H",
            "徽记宽 20 mm     ·     文字、双线与星点保持原位",
        ),
        ("front", "正面    /    星核 H", "徽记宽 11.5 mm     ·     C 短弧与方向标"),
    ]:
        frame = shot(side, (2420, 1320), 242, side, scheme="T57", ss=2, samples=5)
        board(frame, side, title, detail)
        current[side] = frame
    comparison(current)
    for side, angle, floor in [
        ("back", (0.37, 0.47, -1), -12.30),
        ("front", (-0.31, -0.49, 1), 40.60),
    ]:
        hero = shot(
            "light-" + side,
            (2240, 1460),
            278,
            angle,
            scheme="T57",
            lens=535,
            floor=floor,
            ss=2,
            samples=7,
        )
        board(
            hero,
            "light-" + side,
            "光照    /    " + ("背面铭文" if side == "back" else "顶带与整机"),
            "HajiVILI_official     /     原装配与实际图层     ·     木纹、光照和材质为模拟",
        )


if __name__ == "__main__":
    masks()
    render()
