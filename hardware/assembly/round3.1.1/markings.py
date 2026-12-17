"""R3.1.1 正式版。所有标记为实面闭环，面向读图者，坐标单位 mm。"""

import math
from functools import lru_cache

import shapely as sh
from flip import FIDUCIALS, FRAME
from guides import COVERS, H, W, guides, local, master_xy, screws, wood
from shapely import affinity as aff

if (W, H) != FRAME:
    raise ValueError("翻面基准与 R3 局部框不符")

REG = "ENGRAVE_REGISTER"
# 独立的装配小字 3×5，M 使用五列。按行左高位。不开系统字体。
FONT = {
    "0": [7, 5, 5, 5, 7],
    "1": [2, 6, 2, 2, 7],
    "2": [7, 1, 7, 4, 7],
    "3": [7, 1, 7, 1, 7],
    "4": [5, 5, 7, 1, 1],
    "5": [7, 4, 7, 1, 7],
    "6": [7, 4, 7, 5, 7],
    "7": [7, 1, 2, 2, 2],
    "8": [7, 5, 7, 5, 7],
    "9": [7, 5, 7, 1, 7],
    "A": [2, 5, 7, 5, 5],
    "B": [6, 5, 6, 5, 6],
    "C": [7, 4, 4, 4, 7],
    "D": [6, 5, 5, 5, 6],
    "E": [7, 4, 6, 4, 7],
    "F": [7, 4, 6, 4, 4],
    "G": [7, 4, 5, 5, 7],
    "J": [7, 1, 1, 5, 7],
    "K": [5, 5, 6, 5, 5],
    "L": [4, 4, 4, 4, 7],
    "M": [17, 27, 21, 17, 17],
    "P": [7, 5, 7, 4, 4],
    "R": [6, 5, 6, 5, 5],
    "S": [7, 4, 7, 1, 7],
    "T": [7, 2, 2, 2, 2],
}


@lru_cache(None)
def label(name, pitch=0.26, width=None):
    cells, pos = [], 0
    for char in name:
        n = 5 if char == "M" else 3
        for y, row in enumerate(FONT[char]):
            for x in range(n):
                if row & (1 << (n - x - 1)):
                    cells.append(sh.box(pos + x, y, pos + x + 1, y + 1))
        pos += n + 1
    pixels = sh.union_all(cells).simplify(1e-9)
    sx = width or pitch
    return aff.affine_transform(pixels, [sx, 0, 0, pitch, -(pos - 1) * sx / 2, -2.5 * pitch])


def cross(size, stroke):
    a, b = size / 2, stroke / 2
    return sh.box(-a, -b, a, b).union(sh.box(-b, -a, b, a))


# 直箭头表示该层读图面朝 F01，折返箭头表示朝 F02。两者绝不充当切线。
STRAIGHT = sh.Polygon(
    [
        (-0.5, -0.13),
        (0.04, -0.13),
        (0.04, -0.44),
        (0.59, 0),
        (0.04, 0.44),
        (0.04, 0.13),
        (-0.5, 0.13),
    ]
)
FLIP = sh.Polygon(
    [
        (-0.44, -0.57),
        (0.5, -0.57),
        (0.5, 0.34),
        (-0.04, 0.34),
        (-0.04, 0.58),
        (-0.58, 0.2),
        (-0.04, -0.19),
        (-0.04, 0.07),
        (0.23, 0.07),
        (0.23, -0.3),
        (-0.44, -0.3),
    ]
)
PRESS = cross(1.10, 0.28)


def glue_brackets(length, height=1.16):
    # 两端开口短框指示实贴带范围，保留中间木面。
    x, y = length / 2, height / 2
    end = sh.box(x - 0.21, -y, x, y).union(sh.box(x - 0.57, -y, x, -y + 0.21))
    return end.union(aff.scale(end, -1, -1, origin=(0, 0)))


def features():
    """组装标记各自绑定承件、配合实体、装配平面、方向与完整多边形。"""
    out = []
    anchors = list(guides())

    def put(q, kind, ink, center, angle=0, text="", refers=None, datum=False):
        k = q["id"]
        u, v = local(wood[k], center)
        back = k in COVERS
        x, y = master_xy(k, (u, v), back)
        # 先将安装点投到观察面，再写正读字形。不可整字镜写。
        rotated = aff.rotate(ink, angle, origin=(0, 0))
        geom = aff.affine_transform(rotated, [1, 0, 0, -1, x, y])
        if not geom.is_valid:
            raise ValueError((k, kind, text))
        out.append(
            {
                "id": k,
                "side": "BACK" if back else "FRONT",
                "normal": q["normal"],
                "mate": q["mate"],
                "kind": kind,
                "text": text,
                "refers": refers,
                "datum": datum,
                "center_mm": center,
                "geom": geom,
            }
        )

    def name(q, s, xy, angle=0, pitch=0.26, width=None, kind="part", datum=False):
        put(q, kind, label(s, pitch, width), xy, angle, s, s, datum)

    seen = set()
    for q in anchors:
        k, xy = q["id"], q["tip_plane_mm"]
        x, y = xy
        mate = q["mate"][0].split("/")[0]
        if k.startswith("S"):
            # 每块直板各端 18 排代替零散的第 5 片和斜视风险层基准。
            if mate.endswith("05"):
                for i in range(1, 19):
                    peer = mate[:2] + f"{i:02}"
                    z = wood[peer]["origin"][2] + wood[peer]["size"][2] / 2
                    row = dict(q, mate=[peer + "/Ply.1", q["mate"][1]])
                    if k in ("S01", "S02"):
                        # S01 右端向搭舌内收，避开从开孔到层缝的掠射线。
                        recess = peer.startswith("CB")
                        name(
                            row,
                            peer,
                            (x + 0.16 * recess, z),
                            pitch=0.25,
                            width=0.20 if recess else 0.25,
                            kind="pair_layer",
                            datum=True,
                        )
                    elif i in (1, 18):
                        target = k if i == 1 else ("S01" if peer[1] in "AB" else "S02")
                        name(row, target, (x, z), pitch=0.25, kind="rail", datum=True)
                    else:
                        name(row, peer[-2:], (x, z), pitch=0.215, kind="layer", datum=True)
                        flip = wood[peer]["flip"] == "u"
                        put(
                            row,
                            "flip" if flip else "direction",
                            FLIP if flip else STRAIGHT,
                            (x - 1.36, z),
                            refers=peer,
                        )
                        if i in (4, 9, 14):
                            put(row, "weight", PRESS, (x + 1.36, z), refers=peer)
                        else:
                            put(
                                row,
                                "glue_line",
                                sh.box(-0.12, -0.58, 0.12, 0.58),
                                (x + 1.55, z),
                                refers=peer,
                            )
            continue
        if k == "F01" and mate.startswith(("J", "LR", "AR")):
            # 狭长脚位以字号中心为基准，避免尖标穿字。窄脚、短承边压缩列宽。
            part = mate.removesuffix("G")
            m = wood[part]
            size = m["size"][0]
            name(
                q,
                part,
                xy,
                90 if m["plane"] == "YZ" else 0,
                0.25,
                min(0.25, (size - 0.8) / 15),
                kind="seat",
                datum=True,
            )
            continue
        # 原对位点成为实心三角的尖端，方向来自实际装配轴线。
        put(
            q,
            "datum",
            sh.Polygon([(u - q["dxf_mm"][1][0], q["dxf_mm"][1][1] - v) for u, v in q["dxf_mm"]]),
            xy,
            refers=q["target"],
            datum=True,
        )
        if k.startswith("C") and k not in seen and k != "CB05":
            sx = 1 if k[1] in "AD" else -1
            sy = 1 if k[1] in "AB" else -1

            def corner(u, v, sx=sx, sy=sy):
                return (u if sx == 1 else 220 - u, v if sy == 1 else 118 - v)

            name(q, k, corner(13.65, 3.15), pitch=0.32)
            put(q, "glue_boundary", glue_brackets(6.55, 1.6), corner(13.65, 3.15), refers=mate)
            put(q, "weight", PRESS, corner(13.6, 5.55), refers=mate)
            flip = q["normal"] == "Z+"
            if k != "CA14":  # 该片方向已在 S03 的 14 行标出，避免 S02 斜视。
                put(
                    q,
                    "flip" if flip else "direction",
                    FLIP if flip else STRAIGHT,
                    corner(17.95, 3.15),
                    refers=mate,
                )
        elif k in ("F01", "F02") and mate.startswith("C"):
            sx = 1 if mate[1] in "AD" else -1
            sy = 1 if mate[1] in "AB" else -1
            name(
                q, mate, (14 if sx > 0 else 206, 3.6 if sy > 0 else 114.4), pitch=0.32, kind="pair"
            )
            if mate[1] == "A":
                name(q, k, (14, 6.2), pitch=0.32)
        elif k == "F01" and mate.startswith("S"):
            angle = 0 if mate in ("S01", "S02") else 90
            u, v = (1, 0) if angle == 0 else (0, 1)
            name(q, mate, (x + u * 4, y + v * 4), angle, kind="pair")
            put(q, "weight", PRESS, (x - u * 4, y - v * 4), refers=mate)
            put(q, "glue_boundary", glue_brackets(18), (x, y), angle, refers=mate)
            for t in (-1, 1):
                put(
                    q,
                    "glue_line",
                    sh.box(-4, -0.12, 4, 0.12),
                    (x + u * 16 * t, y + v * 16 * t),
                    angle,
                    refers=mate,
                )
        elif k == "F01" and mate.startswith("K"):
            name(q, mate, (x, y + 1.9), pitch=0.29, kind="pair")
        elif k == "F01" and mate.startswith(("DR", "MF")) and "rail_fraction" not in q:
            vertical = wood[mate]["plane"] == "YZ"
            offset = 3.3 if vertical else 2.42
            name(
                q,
                mate,
                (x, y + offset) if vertical else (x + offset, y),
                90 if vertical else 0,
                pitch=0.25,
                kind="seat",
            )
            if mate.startswith("DR"):
                for sign in (-1, 1):
                    put(q, "glue_line", sh.box(-0.12, -4, 0.12, 4), (x, y + sign * 12), refers=mate)
                    put(q, "weight", PRESS, (x, y + sign * 22.5), refers=mate)
        elif k.startswith("K") and k not in seen:
            if "T" in k:
                angle = 15.07 + (90 if int(k[-1]) % 2 else 0)
                rad = math.radians(angle)
                name(q, k, (x - math.sin(rad) * 1.05, y + math.cos(rad) * 1.05), angle, pitch=0.25)
            else:
                a = math.radians(15.07)
                cx, cy = screws["H" + k[:2]]
                name(
                    q,
                    k,
                    (cx + 3.26 * math.sin(a), cy - 3.26 * math.cos(a)),
                    -15.07 if wood[k]["flip"] else 15.07,
                    pitch=0.22,
                )
        elif k.startswith("J") and k not in seen:
            if k.endswith("C"):
                name(q, k, (x, y + 30.6), pitch=0.26)
            elif k[2] == "B":
                name(q, k, (x - 4, y), pitch=0.25)
            elif k.endswith("M"):
                name(q, k, (x - 3.4, y), pitch=0.25)
                name(q, mate, (x - 14.5, y), pitch=0.25, kind="pair")
            else:
                name(q, k, (x + 9, y), pitch=0.32)
        elif k == "MR":
            code = (
                q["target"] if q["target"].startswith("ER") else ("MR" if mate == "MP13" else mate)
            )
            name(q, code, (x + 1.05, y), 90, pitch=0.235, kind="seat" if code != "MR" else "part")
        seen.add(k)
    return out


def registration(back):
    for i, (x, y) in enumerate(FIDUCIALS, 1):
        sx, sy = (1 if x < W / 2 else -1), (1 if y < H / 2 else -1)
        target = cross(3.1, 0.32)
        corner = sh.box(-2.55, -2.55, -2.23, 0.6).union(sh.box(-2.55, -2.55, 0.6, -2.23))
        dots = [
            sh.box(1.78, j * 0.78 - 1.24, 2.25, j * 0.78 - 0.77) for j in range(3) if i & (1 << j)
        ]
        geom = sh.union_all([target, corner, *dots])
        yield aff.affine_transform(geom, [-sx if back else sx, 0, 0, sy, W - x if back else x, y])
