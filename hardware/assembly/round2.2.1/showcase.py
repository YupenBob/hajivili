"""T54 · 转台只切换两代 C 的正背图层，网格和相机共用。NOT FOR FABRICATION。"""

import struct, base64, gzip
import numpy as np
from lineage import HOME, OUT, WORK, PRODUCT, MARK, read, sha256

PLATES = {
    "light-front": "正面光照",
    "light-back": "背面光照",
    "front": "正视",
    "back": "背视",
    "sides": "顶面、底面与左右侧面",
}
DETAILS = {
    "compare": "R2.2 C 和 R2.2.1 同尺度正背对照",
    "clover": "三叶草曲线与四种顶带处理",
}
SOURCES = [
    "front-C.svg",
    "back.svg",
    "top.svg",
    "bottom.svg",
    "left.svg",
    "right.svg",
    "caps.svg",
    "clover-front.svg",
    "clover-back.svg",
    "wordmark.svg",
    "engraving.step",
    "layers.json",
]


def mesh_stream(tab):
    return (
        np.column_stack(
            (
                tab[:, :9].reshape(-1, 3),
                tab[:, 9:18].reshape(-1, 3),
                np.repeat(tab[:, 18:], 3, axis=0),
            )
        )
        .astype("<f")
        .tobytes()
    )


def pack():
    tab = np.load(WORK / (PRODUCT + ".npy"))
    data = mesh_stream(tab)
    assert (
        sha256(data).hexdigest() == read(OUT / "structure.json")["vertex_stream_sha256"]
    )
    payload = bytearray(struct.pack("<i", len(tab) * 3)) + data
    for variant, k in [("new", 7), ("old", 2)]:
        raw = (WORK / (PRODUCT + variant + ".raw")).read_bytes()
        i = 0
        for _ in range(k):
            w, h = struct.unpack_from("<ii", raw, i)
            i += 8 + w * h
        payload.extend(raw[:i])

    def cards(lst):
        return "".join(
            f'<a class="{"wide" if key == "sides" else "tile"}" href="preview/{key}.jpg"><img loading="lazy" alt="{name}" src="preview/{key}.jpg">{name}</a>'
            for key, name in lst.items()
        )

    links = " ".join(f'<a href="{name}">{name}</a>' for name in SOURCES)
    links += '<a href="../../round2.2/results/HajiVILI-H1.step">原装配 STEP</a>'
    html = (
        (HOME / "review.html")
        .read_text()
        .replace(
            "@@DATA@@",
            base64.b64encode(gzip.compress(payload, compresslevel=6, mtime=0)).decode(),
        )
        .replace("@@LOGO@@", (OUT / "clover-front.svg").read_text())
        .replace("@@FILES@@", links)
        .replace("@@VIEWS@@", cards(PLATES))
        .replace("@@DETAILS@@", cards(DETAILS))
    )
    assert "@@" not in html and MARK in html
    (OUT / "index.html").write_text(html)
    print(
        MARK,
        "offline HTML",
        len(tab),
        "triangles; 7 new masks + 2 original C masks",
        len(html),
    )


if __name__ == "__main__":
    pack()
