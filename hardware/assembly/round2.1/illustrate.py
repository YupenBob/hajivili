"""T44 • 直接投影装配网格与独立 SVG • NOT FOR FABRICATION。"""

from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from concept import OUT, PLANS, d, a, assembly, MARK, write
from art import SCHEMES, svg
import views as v
from views import text, paste, DARK, MUTE, PAPER, ACCENT

PRE = OUT / "preview"
SHOW = [
    ("hero", "装配", "同一观察方向，木纹与屏幕画面示意。"),
    ("front", "正面", "同一比例，保留标准十字和菱形，键心距随半径缩小。"),
    ("inside", "内部", "从背面观察，左右反转。隐去共用线道，可见键托与主板纵轨。"),
    ("open", "线束", "琥珀色为八键通道，青色为信号通道。体积表示线束预留。"),
    ("side", "侧面", "下缘接口朝向观察者。壳厚不含静态露出和外接插头。"),
    ("back", "背面", "保留四角紧固位置与可拆背板。未设置电池仓。"),
    (
        "explode",
        "爆炸",
        "沿 Z 分离面板、前层总成、侧框、主板共架与背板。略去跨层线道。",
    ),
    ("boards", "十字键组", "从正面看，显示板、插接占位与十字托，隐去帽和壳体。"),
    ("carrier", "键托背面", "从后看，四块按键 PCB 共用十字托，图示本地转向包络。"),
]


def draw(s, mode, width):
    args = {"hero": (-0.24, -0.55, 1), "side": (0, -1, 0), "explode": (-0.24, -1, 0.52)}
    view = args.get(mode, (0, 0, 1 if mode in ("front", "boards") else -1))
    pick = s.mesh
    if mode in ("boards", "carrier"):
        pick = [
            (q, xyz)
            for q, xyz in s.mesh
            if q.owner in d.KEYS[0] + ["Pad-L"]
            and (mode == "carrier" or q.role != "Body" or q.index != 4)
        ]
    with patch.object(s, "mesh", pick):
        return s.render(
            mode,
            view,
            width,
            ss=1.45,
            split=42 if mode == "explode" else 0,
            up=(0, 0, -1) if mode == "side" else (0, -1, 0),
        )


def scale(s, mode):
    if mode in ("boards", "carrier"):
        return np.ptp(
            np.concatenate(
                [
                    xyz[:, :, 0].ravel()
                    for q, xyz in s.mesh
                    if q.owner in d.KEYS[0] + ["Pad-L"]
                ]
            )
        )
    if mode in ("hero", "explode"):
        # 两种轴测图以同一方向标定投影横宽。
        return (
            (s.p.w + 0.24 * s.p.t) / (1 + 0.24**2) ** 0.5 if mode == "hero" else s.p.w
        )
    return s.p.w


def pair(s0, s, mode, title, caption):
    factor = 832 / max(scale(ss, mode) for ss in (s0, s))
    pics = [draw(ss, mode, round(scale(ss, mode) * factor)) for ss in [s0, s]]
    W, H = 1880, max(q.height for q in pics) + 350
    img = Image.new("RGB", (W, H), PAPER)
    pen = ImageDraw.Draw(img)
    text(pen, (64, 41), "T44    /    R2.1     +     V", 20, ACCENT, True)
    text(pen, (64, 101), title + "对比", 42, DARK, True)
    text(pen, (W - 64, 92), MARK, 22, ACCENT, True, "rm")
    pen.line((64, 147, W - 64, 147), fill="#c7ccc2", width=2)
    for i, (q, ss) in enumerate(zip(pics, [s0, s])):
        x = 66 + i * 914
        p = ss.p
        text(
            pen,
            (x, 191),
            ["V    /    回退基线", "C14    /    复核候选"][i],
            27,
            DARK,
            True,
        )
        meta = f"{p.w} × {p.h} × {p.t} mm     ·     r {p.radius}"
        text(pen, (x + 831, 191), meta, 21, MUTE, False, "rm")
        paste(img, q, (x + (832 - q.width) // 2, 239 + (H - 350 - q.height) // 2))
    pen.line((64, H - 75, W - 64, H - 75), fill="#c7ccc2", width=2)
    text(pen, (64, H - 40), caption, 23, MUTE)
    img.save(PRE / f"compare-{mode}.png")


def check_mask(p, key):
    # 显示层 10 px/mm 抽样。所有开口加一个像素的禁入带，独立于结构布尔。
    ink = v.art(p)
    y, x = (q / 10 + 0.05 for q in np.where(ink > 0))

    def circle_gap(centers, r):
        return round(
            min(float(np.min(np.hypot(u - x, w - y))) - r for u, w in centers), 3
        )

    gaps = dict(
        led=circle_gap(a.led_xy(p), 4.45),
        sound=circle_gap(a.sound_xy(p), 0.82),
        controls=circle_gap(p.targets().values(), 6.55),
        sticks=circle_gap(
            [(pose.x, pose.y) for pose in p.poses().values() if pose.model == "J"],
            p.hole,
        ),
        display=round(
            float(
                np.min(
                    np.maximum(np.abs(x - p.mid) - 42.36, np.abs(y - p.h / 2) - 28.44)
                )
            ),
            3,
        ),
    )
    print("art", key, gaps, flush=True)
    assert min(gaps.values()) > 0.1
    return dict(ink_pct=round(float(ink.mean() / 2.55), 3), sampling_gap=gaps)


def render():
    PRE.mkdir(exist_ok=True)
    p = PLANS["C14"]
    masks = {}
    before = v.Scene(d.PLANS["V"])
    with patch.object(v, "assembly", assembly), patch.object(v, "OUT", OUT):
        for key, title in SCHEMES.items():
            (OUT / f"C14-{key}.svg").write_text(svg(p, key))
            with patch.object(v, "svg", lambda p, preview: svg(p, key, preview)):
                masks[key] = check_mask(p, key)
                if key == "A":
                    scene = v.Scene(p)
                else:
                    scene.texture = v.texture(p)
                v.page(
                    "C14",
                    "front-" + key,
                    "正面    /    " + key + "   " + title,
                    "220 × 118 × 40.5 mm    ·    名称及标志留空，键帽图标、显示内容和材质为示意。",
                    draw(scene, "front", 1610),
                )
                if key == "A":
                    for mode, heading, caption in SHOW:
                        print(mode, flush=True)
                        if mode != "front":
                            v.page(
                                "C14",
                                mode,
                                heading + "    /    C14",
                                caption,
                                draw(
                                    scene,
                                    mode,
                                    1240
                                    if mode in ("explode", "boards", "carrier")
                                    else 1520,
                                ),
                            )
                        pair(before, scene, mode, heading, caption)
        write("art-check.json", sample_pitch=0.1, styles=masks)
    # R2 通用页眉的 T37 字段不用于新图。页眉由本轮独立生成。


def sheet(code, name, title, caption, pic):
    w, h = pic.width + 180, pic.height + 264
    page = Image.new("RGB", (w, h), PAPER)
    pen = ImageDraw.Draw(page)
    text(pen, (73, 42), "T44    /    R2.1     +     " + code, 20, ACCENT, True)
    text(pen, (73, 96), title, 37, DARK, True)
    text(pen, (w - 73, 96), MARK, 20, ACCENT, True, "rm")
    paste(page, pic, (90, 153))
    pen.line((73, h - 75, w - 73, h - 75), fill="#c7ccc2", width=2)
    text(pen, (73, h - 40), caption, 22, MUTE)
    page.save(PRE / f"{code}-{name}.png")


if __name__ == "__main__":
    with patch.object(v, "page", sheet):
        render()
