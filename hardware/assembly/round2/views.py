"""用实际装配三角面生成评审图。木纹、丝印、屏幕是视觉示意。NOT FOR FABRICATION。"""

import ctypes as ct
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from artwork import svg
from assembly import BIRCH, END, WOOD, assembly
from design import HERE, KEYS, MARK, OUT, PLANS

CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
DARK = "#223a46"
MUTE = "#526870"
PAPER = "#f6f5f0"
ACCENT = "#b14d27"


def text(draw, at, string, size=24, color=DARK, bold=False, anchor="lm"):
    if any(ord(c) > 9000 for c in string):
        font = ImageFont.truetype(
            CJK + ("Bold" if bold else "Regular") + ".ttc", size, index=2
        )
    else:
        font = ImageFont.truetype(SANS + ("-Bold" if bold else "") + ".ttf", size)
    draw.text(at, string, font=font, fill=color, anchor=anchor)


def art(p):
    # 使用系统 librsvg 和 cairo 只栅格化装饰图层。
    lib = ct.CDLL("librsvg-2.so.2")
    cairo = ct.CDLL("libcairo.so.2")
    ptr = ct.c_void_p

    def fn(lib, name, restype, *args):
        f = getattr(lib, name)
        f.argtypes = args
        f.restype = restype
        return f

    raw = svg(p, True).encode()
    handle = fn(lib, "rsvg_handle_new_from_data", ptr, ct.c_char_p, ct.c_size_t, ptr)(
        raw, len(raw), None
    )
    assert handle
    w, h = int(p.w * 10), int(p.h * 10)
    data = np.zeros((h, w, 4), np.uint8)
    surf = fn(
        cairo,
        "cairo_image_surface_create_for_data",
        ptr,
        ptr,
        ct.c_int,
        ct.c_int,
        ct.c_int,
        ct.c_int,
    )(data.ctypes.data, 0, w, h, w * 4)
    context = fn(cairo, "cairo_create", ptr, ptr)(surf)
    assert fn(lib, "rsvg_handle_render_cairo", ct.c_int, ptr, ptr)(handle, context)
    fn(cairo, "cairo_destroy", None, ptr)(context)
    fn(cairo, "cairo_surface_destroy", None, ptr)(surf)
    fn(lib, "g_object_unref", None, ptr)(handle)
    return data[:, :, 3]


def texture(p):
    mask = art(p)
    h, w = mask.shape
    rng = np.random.default_rng(82)
    y, x = np.mgrid[:h, :w].astype(np.float32) / 10
    s = (
        y
        + 1.1 * np.sin(x * 0.06 + y * 0.12)
        + 0.22 * np.sin(x * 0.29 - y * 0.6)
        + 2 * np.sin(x * 0.022 + y * 0.08)
    )
    grain = (
        0.012 * np.cos(s * 6.45)
        + 0.014 * np.sin(s * 11)
        + 0.017 * np.cos(0.75 * s)
        - 0.047 * np.cos(2.3 * s) ** 18
        + 0.025 * rng.standard_normal(s.shape)
    )
    wood = np.array([247, 207, 151]) * (1 + grain[:, :, None])
    alpha = mask[:, :, None] / 255.0
    board = Image.fromarray(
        np.clip(wood * (1 - alpha) + [125, 65, 32] * alpha, 0, 255).astype("uint8")
    )
    label = Image.new("L", board.size)
    d = ImageDraw.Draw(label)
    for name, (u, v) in p.targets().items():
        u, v = u * 10, v * 10
        if name in KEYS[1]:
            text(d, (u, v - 1), name, 52, 255, True, "mm")
        else:
            i = KEYS[0].index(name)
            pts = [
                (
                    u + a * math.cos(i * math.pi / 2) - b * math.sin(i * math.pi / 2),
                    v + a * math.sin(i * math.pi / 2) + b * math.cos(i * math.pi / 2),
                )
                for a, b in [(0, -20), (19, 14), (-19, 14)]
            ]
            d.polygon(pts, fill=255)
    screen = Image.new("RGB", board.size, "#0b1822")
    d = ImageDraw.Draw(screen)
    c, k = w / 2, h / 2
    for j in range(-278, 279):
        f = (j + 278) / 556
        color = tuple(int(t) for t in (26 + 18 * f, 52 + 46 * f, 73 + 43 * f))
        d.line((c - 417, k + j, c + 417, k + j), fill=color)
    for i in range(-410, 415, 12):
        for q, col in ((0, "#234963"), (1, "#1b374e")):
            dy = 185 + 32 * q + 28 * np.sin(i / 70 + q * 2) + 16 * np.sin(i / 28)
            d.rectangle((c + i, k + 12 * round(dy / 12), c + i + 12, k + 278), fill=col)
    for dx, dy in [
        (-310, -161),
        (-202, 123),
        (284, 76),
        (365, -130),
        (156, -185),
        (-340, -76),
    ]:
        for i, j in [(0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)]:
            d.rectangle(
                (
                    c + dx + i * 6,
                    k + dy + j * 6,
                    c + dx + i * 6 + 5,
                    k + dy + j * 6 + 5,
                ),
                fill="#a0dce0",
            )
    text(d, (c, k - 42), "4.0″ IPS", 92, "#e1f4f4", True, "mm")
    text(d, (c, k + 59), "480 × 320", 55, "#b1d9de", False, "mm")
    return (
        np.asarray(board),
        np.asarray(label),
        np.asarray(screen),
        np.clip(wood, 0, 255).astype("uint8"),
    )


def engine():
    with tempfile.TemporaryDirectory() as folder:
        lib = Path(folder) / "raster.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-shared",
                "-fPIC",
                str(HERE / "raster.cpp"),
                "-o",
                str(lib),
            ],
            check=True,
        )
        f = ct.CDLL(str(lib)).raster
        f.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * 2 + [ct.c_int] + [ct.c_void_p] * 4
        f.restype = None
        return f


class Scene:
    def __init__(self, p):
        self.p = p
        self.raster = engine()
        self.texture = texture(p)
        self.mesh = []
        for q in assembly(p):
            if q.role in ("Motion", "Normal", "Service", "Mount"):
                continue
            xyz, tri = q.solid.tessellate(0.04, 0.14)
            poly = np.array([v.toTuple() for v in xyz], np.float32)[tri]
            self.mesh.append((q, poly))

    def render(self, mode, view, span, up=(0, -1, 0), split=0, ss=1.6):
        depth = np.array(view, dtype=float)
        depth /= np.linalg.norm(depth)
        right = np.cross(-np.array(up), depth)
        right /= np.linalg.norm(right)
        rot = np.array([right, np.cross(depth, right), depth]).T
        meshes = []
        palette = [[255] * 3]
        category = [0]
        for q, xyz in self.mesh:
            if mode in ("open", "inside") and q.owner in ("Back", "Hatch"):
                continue
            if mode == "inside" and q.role == "Route":
                continue
            if mode == "explode" and q.role == "Route":
                continue
            dz = 0
            if split:
                if q.owner == "Face":
                    dz = -split * 1.4
                elif q.owner == "Frame":
                    dz = split * 1.5
                elif q.owner in ("M", "E01", "P01", "Switch"):
                    dz = split * 3
                elif q.owner in ("Back", "Hatch"):
                    dz = split * 4.5
            uv = np.ascontiguousarray(xyz[:, :, :2], np.float32)
            mesh = (xyz + [0, 0, dz]) @ rot
            meshes.append((mesh, uv))
            kind = 0
            if q.color in (WOOD, BIRCH, END):
                kind = (
                    1
                    if q.owner == "Face" and view[2] > 0
                    else (6 if q.owner in ("Face", "Back", "Hatch") else 2)
                )
            elif q.owner in KEYS[0] + KEYS[1] and q.role == "Body" and q.index == 4:
                kind = 3
            elif q.owner == "D01" and q.role == "Body" and q.index == 2 and view[2] > 0:
                kind = 4
            elif q.owner == "L01" and q.role == "Body" and q.index > 1:
                kind = 5
            category.append(kind)
            palette.append(list(bytes.fromhex(q.color[1:])))
        pts = np.concatenate([m.reshape(-1, 3) for m, _ in meshes])
        lo = pts.min(axis=0)
        extent = pts.max(axis=0) - lo
        sc = span * ss / extent[0]
        w, h = (np.ceil(extent[:2] * sc) + 6).astype(int)
        z = np.full((h, w), 1e6, np.float32)
        ids = np.zeros((h, w), np.int32)
        uv = np.zeros((h, w, 2), np.float32)
        shade = np.ones((h, w), np.float32)
        for j, (mesh, coords) in enumerate(meshes, 1):
            tri = np.ascontiguousarray((mesh - lo) * sc + 3, np.float32)
            self.raster(
                w,
                h,
                len(mesh),
                tri.ctypes.data,
                coords.ctypes.data,
                j,
                z.ctypes.data,
                ids.ctypes.data,
                uv.ctypes.data,
                shade.ctypes.data,
            )
        kinds = np.asarray(category, np.uint8)[ids]
        rgb = np.asarray(palette, np.float32)[ids]
        face, marks, screen, plain = self.texture
        u, v = np.rollaxis((uv * 10).astype(np.int32), 2)
        np.clip(u, 0, face.shape[1] - 1, out=u)
        np.clip(v, 0, face.shape[0] - 1, out=v)
        for kind in range(1, 7):
            mask = kinds == kind
            if not mask.any():
                continue
            y, x = v[mask], u[mask]
            if kind == 1:
                rgb[mask] = face[y, x]
            if kind == 2:
                grain = 0.025 * np.sin(z[mask] / sc * 3.14) + 0.03 * np.sin(
                    y * 0.4 + x * 0.01
                )
                rgb[mask] *= 1 + grain[:, None]
            if kind == 3:
                a = marks[y, x, None] / 255.0
                rgb[mask] = rgb[mask] * (1 - a) + [255, 255, 248] * a
            if kind == 4:
                rgb[mask] = screen[y, x]
            if kind == 6:
                rgb[mask] = plain[y, x]
            if kind == 5:
                rgb[mask] += 80 * np.clip((shade[mask, None] - 0.98) * 10, 0, 1)
        # 在同一正交深度图上采样局部遮挡，深孔及投影缝隙加深。
        ao = np.zeros_like(z)
        for r in (0.35, 1.2, 3.5):
            for i in range(8):
                a = i * math.pi / 4
                d = np.roll(
                    z,
                    (int(math.sin(a) * r * sc), int(math.cos(a) * r * sc)),
                    axis=(0, 1),
                )
                ao += np.clip((z - d) / sc / (r + 0.3) - 0.35, 0, 1)
        shade *= 1 - 0.035 * ao
        if mode in ("hero", "front"):
            for key in ("J-L", "J-R"):
                j = self.p.poses()[key]
                near = (u - 10 * j.x) ** 2 + (v - 10 * j.y) ** 2 < 245**2
                shade[near & (kinds == 2)] *= 0.26
        rgb *= shade[:, :, None]
        rgba = np.empty((h, w, 4), np.uint8)
        rgba[:, :, :3] = np.clip(rgb, 0, 255).astype("uint8")
        rgba[:, :, 3] = (ids != 0) * 255
        return Image.fromarray(rgba).resize(
            (span, round(h / ss)), Image.Resampling.LANCZOS
        )


def paste(board, pic, xy):
    shadow = Image.new("L", board.size)
    shadow.paste(pic.getchannel("A"), (xy[0] + 4, xy[1] + 12))
    shadow = shadow.filter(ImageFilter.GaussianBlur(13)).point(lambda a: int(0.22 * a))
    board.paste("#39210e", (0, 0, *board.size), shadow)
    board.paste(pic, xy, pic)


def page(code, name, title, caption, pic):
    w = pic.width + 200
    h = pic.height + 284
    board = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(board)
    text(
        d,
        (84, 46),
        f"HAJIVILI     /     T37     /     R2       +       {code}",
        19,
        ACCENT,
        True,
    )
    text(d, (84, 103), title, 40, DARK, True)
    text(d, (w - 85, 104), MARK, 20, ACCENT, True, "rm")
    paste(board, pic, (100, 164))
    d.line((84, h - 84, w - 84, h - 84), fill="#bfc6bf", width=2)
    text(d, (84, h - 46), caption, 23, MUTE)
    (OUT / "preview").mkdir(exist_ok=True)
    board.save(OUT / "preview" / f"{code}-{name}.png")


def generate(code):
    p = PLANS[code]
    s = Scene(p)
    size = f"{p.w} × {p.h} × {p.t} mm"
    page(
        code,
        "front",
        "正面  /  十字与菱形",
        size + "    ·    屏幕内容、键帽标识与木纹为示意，产品名留白。",
        s.render("front", (0, 0, 1), 1500),
    )
    page(
        code,
        "hero",
        "哈基维利   /   " + ("供电附件占位" if p.battery else "外接供电候选"),
        size + "    ·    标称显示区居中，外露操控另计。G2 待测，未冻结。",
        s.render("hero", (-0.24, -0.55, 1), 1560),
    )
    page(
        code,
        "explode",
        "爆炸视图  /  沿厚度分解",
        "从上到下依次为面板、前层模块与托件、侧框、后层组件、背板。跨层线道见开背图。",
        s.render("explode", (-0.24, -1, 0.52), 1400, split=42, ss=1.25),
    )
    page(
        code,
        "inside",
        "内部  /  托架与局部插线",
        "从背面看，左右反向。移除共用线道以显示纵轨、组合主板与 PCF 的相对位置。",
        s.render("inside", (0, 0, -1), 1550),
    )
    side = s.render("side", (0, -1, 0), 1480, up=(0, 0, -1))
    end = s.render("side", (-1, 0, 0), round(1480 * p.h / p.w), up=(0, 0, -1))
    fig = Image.new("RGBA", (1500, side.height + end.height + 100))
    fig.paste(side, (10, 0))
    fig.paste(end, (10, side.height + 92))
    d = ImageDraw.Draw(fig)
    text(d, (920, side.height + 180), "右端  /  静态外露", 27, DARK, True)
    text(d, (920, side.height + 234), "摇杆 11.5 mm    ·    按键 2.5 mm", 22)
    page(
        code,
        "side",
        "侧面  /  下缘及右端",
        "上图为下缘接口方向。端口窗口按 Sol 服务包络演示，供电方式与插深待创作者核验。",
        fig,
    )
    page(
        code,
        "back",
        "背面  /  " + ("独立仓盖占位" if p.battery else "可拆背板"),
        size
        + "    ·    四角紧固件示意。"
        + ("P01 只作机械占位。" if p.battery else "无电池仓，接口朝下缘。"),
        s.render("back", (0, 0, -1), 1450),
    )
    page(
        code,
        "open",
        "开背  /  线束与支承",
        "后视，左右反向。琥珀色为八键通道，青色为信号通道。"
        + ("图右为电池盒占位。" if p.battery else "线束仅为空间预算。"),
        s.render("open", (0, 0, -1), 1500),
    )
    (OUT / (code + "-art.svg")).write_text(svg(p))


if __name__ == "__main__":
    for code in sys.argv[1] if len(sys.argv) > 1 else PLANS:
        generate(code)
