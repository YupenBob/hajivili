"""T47 · 直接投射 CAD 三角网与分面 SVG。NOT FOR FABRICATION。"""

import sys, ctypes as ct, subprocess, time
import numpy as np
from PIL import Image, ImageDraw
from unit import PRE, FINAL, MARK, HERE
from geometry import TEMP
from graphics import CHOICE
from views import text

BG = "#f8f6ef"
DARK = "#372820"
ACCENT = "#9c522c"
PALE = "#73645b"
MUTED = "#a29583"
MIDDLE = (110, 59, 20)
DIRECTIONS = {
    "front": ((0, 0, 1), (0, 1, 0)),
    "back": ((0, 0, -1), (0, 1, 0)),
    "top": ((0, 1, 0), (0, 0, -1)),
    "bottom": ((0, -1, 0), (0, 0, 1)),
    "left": ((1, 0, 0), (0, 0, 1)),
    "right": ((-1, 0, 0), (0, 0, 1)),
}


def load():
    lib = TEMP / "light.so"
    if not lib.exists() or lib.stat().st_mtime < (HERE / "light.cpp").stat().st_mtime:
        subprocess.run(
            [
                "g++",
                "-shared",
                "-fPIC",
                "-O3",
                "-ffast-math",
                "-Wall",
                "-std=c++17",
                "-fopenmp",
                str(HERE / "light.cpp"),
                "-o",
                str(lib),
            ],
            check=True,
        )
    fn = ct.CDLL(str(lib)).render
    P, I = ct.c_void_p, ct.c_int
    fn.restype = None
    fn.argtypes = [P, I, ct.c_char_p, P, I, I, P, I, I]
    return fn


render = load()


def shot(
    size,
    span,
    view="front",
    center=MIDDLE,
    down=(0, 1, 0),
    lens=0,
    floor=0,
    ss=1,
    samples=4,
    p=FINAL,
    scheme=CHOICE,
    mode="closed",
    spread=0.86,
):
    w, h = size
    start = time.monotonic()
    mesh = np.load(TEMP / (p.code + ".npy"))
    offsets = [0] * 7
    if mode == "inside":
        mesh = mesh[mesh[:, 23] != 5]
    elif mode == "boards":
        mesh = mesh[mesh[:, 23] <= 3]
    elif mode == "explode":
        mesh = mesh[mesh[:, 23] != 6]
        offsets = [0, -131, 0, 137, 268, 401, 0]
        for i, dz in enumerate(offsets[1:6], 1):
            take = mesh[:, 23] == i
            mesh[take, 2:9:3] += dz
    out = np.empty((h, w, 3), "uint8")
    if isinstance(view, str):
        view, down = DIRECTIONS[view]
    conf = np.array(
        [*center, *view, *down, span, lens, floor, 1 if floor else 0, spread, *offsets],
        "f",
    )
    tex = TEMP / (p.code + scheme + ".raw")
    assert tex.exists() and mesh.flags.c_contiguous
    render(
        mesh.ctypes.data,
        len(mesh),
        bytes(tex),
        out.ctypes.data,
        w,
        h,
        conf.ctypes.data,
        ss,
        samples,
    )
    print(
        p.code,
        scheme,
        mode,
        w,
        h,
        view,
        "s",
        round(time.monotonic() - start, 2),
        flush=True,
    )
    return Image.fromarray(out)


if __name__ == "__main__" and "test" in sys.argv:
    for name, kw in [
        ("front", {}),
        ("hero", dict(view=(-0.31, -0.52, 1), lens=480, floor=40.54)),
        ("back", dict(view="back")),
    ]:
        im = shot((1200, 780), 254, samples=3, **kw)
        im.save(TEMP / (name + ".png"))


def save(im, name, title, detail):
    w, h = im.size
    plate = Image.new("RGB", (w, h + 148), BG)
    plate.paste(im, (0, 82))
    draw = ImageDraw.Draw(plate)
    text(draw, (46, 43), title, 35, DARK, True)
    text(draw, (w - 46, 43), "HajiVILI-H1    /    02.2", 25, ACCENT, True, "rm")
    text(draw, (46, h + 111), detail, 24, PALE)
    text(draw, (w - 46, h + 111), MARK, 22, ACCENT, True, "rm")
    plate.save(PRE / (name + ".jpg"), quality=95, subsampling=0, optimize=True)
    return plate


def hero():
    for name, t, v, plane in [
        ("front", "正面与端口", (-0.34, -0.54, 1), 40.6),
        ("back", "背面与顶边", (0.37, 0.47, -1), -12.3),
    ]:
        im = shot((2250, 1510), 281, v, lens=535, floor=plane, ss=2, samples=10)
        save(
            im,
            "light-" + name,
            "哈基维利    /    " + t,
            "浅木与深棕的光照模拟     ·     几何与图层来自同版装配     ·     颜色与材质待核",
        )


def orthos():
    for name, title, detail in [
        (
            "front",
            "正面    /    控制区 B",
            "三叶草与三灯、声孔共用中线     ·     显示窗未添加游戏画面",
        ),
        (
            "back",
            "背面    /    可拆背板",
            "四角紧固件随角柱定位     ·     铭牌居中，背面正读",
        ),
    ]:
        im = shot((2350, 1280), 235, name, ss=2, samples=4)
        save(im, name, title, detail)
    im = Image.new("RGB", (2350, 2220), BG)
    draw = ImageDraw.Draw(im)
    for name, title, x, y in [
        ("top", "顶面", 30, 60),
        ("bottom", "底面", 30, 790),
        ("left", "左侧", 25, 1530),
        ("right", "右侧", 1200, 1530),
    ]:
        dim = (2290, 620) if y < 1500 else (1125, 570)
        sp = 233 if y < 1500 else 127
        tile = shot(dim, sp, name, center=(110, 59, 14.15), ss=2, samples=3)
        im.paste(tile, (x, y))
        text(draw, (x + 21, y - 18), title, 28, ACCENT, True)
    save(
        im,
        "sides",
        "四侧    /    开口与接缝",
        "顶、底同尺度，左右同尺度     ·     底面 DC 与 MICRO 两窗相接     ·     左右握持区只留贯通边带",
    )


def structure():
    for tag, title, desc, mode in [
        (
            "inside",
            "内部    /    移去背板",
            "青色与橙色为预留通道包络     ·     从背向前看，左右与正视相反",
            "inside",
        ),
        (
            "boards",
            "内部    /    前组与角柱",
            "进一步隐藏 M、E01、托架和线束包络     ·     保留四角、双摇杆和两组键托",
            "boards",
        ),
    ]:
        im = shot((2060, 1140), 236, "back", ss=2, samples=6, mode=mode)
        save(im, tag, title, desc)
    im = shot(
        (2960, 1360),
        681,
        (-1.52, -0.52, 1),
        center=(110, 59, 154),
        ss=2,
        samples=6,
        mode="explode",
    )
    save(
        im,
        "explode",
        "装配分层    /    沿 Z 拉开",
        "从左到右为面板与遮蔽圈、前组、侧框和角柱、后组、可拆背板     ·     隐藏线束包络，分层不代表拆装运动路径",
    )


if __name__ == "__main__":
    for task in sys.argv[1:]:
        if task != "test":
            {"hero": hero, "orthos": orthos, "structure": structure}[task]()
