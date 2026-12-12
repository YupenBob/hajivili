"""T47 · 打包离线 WebGL 2 评审预览。NOT FOR FABRICATION。"""

from base64 import b64encode
import gzip
import struct
from html import escape
import numpy as np
from unit import HERE, OUT, PRODUCT, MARK
from geometry import TEMP
from graphics import CHOICE

PLATES = {
    "light-front": "正面光照",
    "light-back": "背面光照",
    "front": "正面",
    "back": "背面",
    "sides": "四侧与接口",
    "before-after": "R2.1 与 R2.2",
    "inside": "开盖与线束包络",
    "boards": "前组与安装",
    "explode": "装配分层",
    "corners": "转角与柱形",
    "controls": "控制区 A / B / C",
    "identity": "三叶草、字标与像素",
}
FILES = [
    "HajiVILI-H1.step",
    "engraving.step",
    "option-C.step",
    "front-A.svg",
    "front-B.svg",
    "front-C.svg",
    "back.svg",
    "top.svg",
    "bottom.svg",
    "left.svg",
    "right.svg",
    "caps.svg",
    "monochrome.svg",
    "wordmark.svg",
    "scene.svg",
    "layers.json",
]


def package():
    arr = np.load(TEMP / (PRODUCT + ".npy"))
    data = np.column_stack(
        (
            arr[:, :9].reshape(-1, 3),
            arr[:, 9:18].reshape(-1, 3),
            np.repeat(arr[:, 18:], 3, axis=0),
        )
    )
    payload = bytearray(struct.pack("<i", len(data)))
    payload.extend(data.astype("<f").tobytes())
    for s in (CHOICE, "A", "C"):
        buf = (TEMP / (PRODUCT + s + ".raw")).read_bytes()
        w, h = struct.unpack_from("<ii", buf)
        payload.extend(buf if s == CHOICE else buf[: 8 + w * h])
    base = (HERE / "orbit.html").read_text()
    gallery = "".join(
        f'<a href="preview/{tag}.jpg"><img loading="lazy" src="preview/{tag}.jpg" alt="{title}">{title}</a>'
        for tag, title in PLATES.items()
    )
    files = "".join(f'<a href="{f}">{escape(f)}</a> ' for f in FILES)
    page = (
        base.replace(
            "@@DATA@@",
            b64encode(gzip.compress(payload, compresslevel=6, mtime=0)).decode(),
        )
        .replace("@@LOGO@@", (OUT / "monochrome.svg").read_text())
        .replace("@@VIEWS@@", gallery)
        .replace("@@FILES@@", files)
    )
    assert MARK in page and "@@" not in page
    (OUT / "index.html").write_text(page)
    print("WebGL 2", len(arr), "triangles,", len(page), "characters")


if __name__ == "__main__":
    package()
