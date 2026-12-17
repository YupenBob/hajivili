"""F02 署名几何差量。沿用 T47 正文字库和 T54 署名基线。"""

from runpy import run_path
import re

import shapely as sh
from shapely import affinity as aff

from guides import HERE

T47 = run_path(str(HERE.parent / "round2.2" / "pixels.py"))
# 仅在本轮扩展 3 个缺字。与同库 U、Z、g 的笔宽、x 高和下伸部一致。
T47["FONT"].update(
    {
        "J": (5, [7, 2, 2, 2, 2, 18, 12]),
        "z": (5, [0, 0, 31, 2, 4, 8, 31]),
        "y": (5, [0, 0, 17, 17, 17, 15, 1, 17, 14]),
    }
)
OLD = "LYP & ZTY"
NAME = "Yulsoh & Jutzly"
PITCH = 0.43
CENTER = (110, 76.8)


def credit(text):
    rows = T47["bitmap"](text)
    squares = [
        sh.box(m.start(), j, m.end(), j + 1)
        for j, row in enumerate(rows)
        for m in re.finditer("#+", row)
    ]
    shape = sh.union_all(squares).simplify(1e-8)
    # F02 正读坐标，原点在正读左上，Y 向下。字面 7 行，另留 2 行下伸。
    return aff.affine_transform(
        shape, [PITCH, 0, 0, PITCH, CENTER[0] - len(rows[0]) * PITCH / 2, CENTER[1] - 3.5 * PITCH]
    )


def rings(geom):
    for poly in sh.get_parts(geom):
        for ring in (poly.exterior, *poly.interiors):
            yield list(ring.coords)[:-1]


def change(ms, left, top):
    """只删除旧署名完整闭环。与字库渲染不一致则拒绝替换。"""
    old = credit(OLD)
    area = sh.Polygon()
    for e in list(ms.query('LWPOLYLINE[layer=="ENGRAVE_LOGO"]')):
        poly = sh.Polygon([(x - left, top - y) for x, y in e.get_points("xy")])
        if old.envelope.buffer(1e-6).covers(poly):
            area = area.symmetric_difference(poly)
            ms.delete_entity(e)
    if area.symmetric_difference(old).area > 1e-7:
        raise ValueError("F02 旧署名图形与 T47/T54 不一致")
    for path in rings(credit(NAME)):
        ms.add_lwpolyline(
            [(left + x, top - y) for x, y in path], close=True, dxfattribs={"layer": "ENGRAVE_LOGO"}
        )
