"""T54 · 按原三层 SVG 变换保留三次曲线，浅色部分留木色。NOT FOR FABRICATION。"""

from functools import lru_cache
import re
from xml.etree import ElementTree as ET
from lineage import REF, art, sha


@lru_cache(None)
def paths(x, y, width):
    source = REF / "clover-logo.svg"
    assert (
        sha(source)
        == "13f4b661527b886b055c6bd3e89ed9b4f0a890a97bb0fe46ca8fb79037395102"
    )

    def values(s):
        return [float(f) for f in re.findall(r"-?\d+(?:\.\d+)?", s)]

    root = ET.parse(source).getroot().find("{*}g")
    ox, oy, k = values(root.get("transform"))
    curves = []
    for group in root.findall("{*}g"):
        sx, b, c, sy, tx, ty = values(group.get("transform"))
        assert b == c == 0 and sx == sy
        path = group.find("{*}path")
        dx, dy = values(path.get("transform"))
        pts = []
        for cmd, raw in re.findall("([MLC])([^MLCz]+)", path.get("d")):
            v = values(raw)
            assert len(v) == (6 if cmd == "C" else 2)
            output = []
            for u, t in zip(v[::2], v[1::2]):
                output.extend(
                    (
                        x + width / 512 * (ox - 256 + k * (sx * (u + dx) + tx)),
                        y + width / 512 * (oy - 256 + k * (sy * (t + dy) + ty)),
                    )
                )
            pts.append(tuple(output))
        curves.append(pts)
    assert [curves[0], curves[2]] == art.logo(x, y, width)
    return curves


def add(g, x, y, w, stem="open"):
    """第 2、3 路径末六段为同一叶柄。只画一次，避免共边处重叠和细缝。"""
    outer, leaf, vein = paths(x, y, w)
    assert len(leaf) == 50 and len(vein) == 40
    # 两个局部变换有小数截断，叶脉在叶柄颈口的两端吸附到叶片边界。
    neck = vein[:-6]
    for i, j in [(0, 0), (-1, -7)]:
        target = leaf[j][-2:]
        assert max(abs(a - b) for a, b in zip(target, neck[i][-2:])) < 0.001
        neck[i] = neck[i][:-2] + target
    if stem == "open":
        g.put("clover-outline", [outer, leaf], "clover-logo.svg · outline")
        g.put("clover-veins", [neck], "clover-logo.svg · veins")
    else:
        assert stem == "ink"
        # 对照稿保留深色叶柄，叶内留木色。反向遍历叶脉后与原叶片内轮廓闭合。
        chain = leaf[:-6]
        for i in range(len(neck) - 1, 0, -1):
            seg = neck[i]
            chain.append(
                seg[2:4] + seg[:2] + neck[i - 1][-2:]
                if len(seg) == 6
                else neck[i - 1][-2:]
            )
        g.put("clover-outline", [outer, chain], "clover-logo.svg · dark stem")
