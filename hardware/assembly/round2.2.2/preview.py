"""T57 · 单一正式控制区，内嵌七张贴图。NOT FOR FABRICATION。"""

from hashlib import sha256
import gzip, struct, base64
import numpy as np
from original import HERE, CACHE, OUT, old
from showcase import mesh_stream
from star import SOURCE

PLATES = {
    "light-front": "正面光照",
    "light-back": "背面光照",
    "front": "正面",
    "back": "背面",
    "compare": "两代 C 同尺度对照",
}
FILES = [
    "front-C.svg",
    "back.svg",
    "E-star-core-H.svg",
    "E-star-core-H-back.svg",
    "top.svg",
    "bottom.svg",
    "left.svg",
    "right.svg",
    "caps.svg",
    "engraving.step",
    "layers.json",
    "validation.json",
]


def build():
    table = np.load(CACHE / (old.PRODUCT + ".npy"))
    mesh = mesh_stream(table)
    texture = CACHE / (old.PRODUCT + "T57.raw")
    rec = old.read(OUT / "render.json")
    assert rec["texture_sha256"] == old.sha(texture)
    assert sha256(mesh).hexdigest() == rec["vertex_stream_sha256"]
    data = struct.pack("<i", len(table) * 3) + mesh + texture.read_bytes()
    html = (HERE / "review.html").read_text()
    links = " ".join(f'<a href="{file}">{file}</a>' for file in FILES)
    links += '<a href="../../round2.2/results/HajiVILI-H1.step">原机械 STEP</a>'
    html = html.replace("@@LOGO@@", SOURCE.read_text()).replace("@@FILES@@", links)
    for section, detail in [("VIEWS", False), ("DETAILS", True)]:
        cards = "".join(
            f'<a class="{"wide" if detail else "tile"}" href="preview/{k}.jpg"><img loading="lazy" alt="{v}" src="preview/{k}.jpg">{v}</a>'
            for k, v in PLATES.items()
            if (k == "compare") == detail
        )
        html = html.replace("@@" + section + "@@", cards)
    html = html.replace(
        "@@DATA@@",
        base64.b64encode(gzip.compress(data, compresslevel=6, mtime=0)).decode(),
    )
    assert "@@" not in html and old.MARK in html
    (OUT / "index.html").write_text(html)
    print(old.MARK, len(table), "triangles and 7 current SVG masks")


if __name__ == "__main__":
    build()
