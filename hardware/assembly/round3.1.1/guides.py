"""R3.1.1 从已归档的装配接合点、承轨和紧固轴生成内侧对位符号。mm。"""

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
R3 = HERE.parent / "round3" / "results"
STATUS = "NOT FOR FABRICATION"
COVERS = {"F01": "Z+", "F02": "Z-", "S01": "Y+", "S02": "Y-", "S03": "X+", "S04": "X-"}
ASM = "ENGRAVE_ASSEMBLY"
ART = ("ENGRAVE_ART", "ENGRAVE_LOGO")
CUT = ("CUT_OUTER", "CUT_INNER")
REF = ("REF_DIM", "REF_PART_NO", "REF_NOTES")
# 图面设计值，尖点到翼根的轴向长度、横向半宽，均在 R3 的接触检查区内。
LENGTH, HALF_WIDTH = 0.30, 0.18


def read(name):
    return json.loads((R3 / name).read_text(encoding="utf8"))


assembly = read("assembly.json")
wood = {b["id"]: b for b in assembly["wood"]}
screws = {s["id"]: s["xy"] for s in assembly["fasteners"]}
master = read("master.json")
placements = {b["id"]: b for b in master["items"]}
W, H = master["size"]


def local(b, point):
    """整机平面坐标转 R3 零件正读 UV，尚未翻整板。"""
    return tuple(
        b["size"][i] - (v - b["origin"][i]) if axis in b["flip"] else v - b["origin"][i]
        for i, (v, axis) in enumerate(zip(point, "uv"))
    )


def world(b, uv):
    return tuple(
        b["origin"][i] + (b["size"][i] - v if axis in b["flip"] else v)
        for i, (v, axis) in enumerate(zip(uv, "uv"))
    )


def master_xy(k, uv, back):
    p = placements[k]
    x = p["x"] + uv[0]
    return (W - x if back else x, H - p["y"] - uv[1])


# S02 端口可斜视到这些层缝。把两枚基准移交给与该片相接的两条侧板。
ON_LAPS = ("CA09", "CA10", "CA11", "CA12", "CB07", "CB08")


def contacts():
    probes = read("registration.json")["probes"]
    for q in probes:
        k = q["id"]
        b = wood[k]
        mate = q["mate"][0].split("/")[0]
        if k in ON_LAPS or (k == "MR" and mate == "ER1"):
            continue
        if k.startswith(("CC", "CD")) and world(b, q["uv"])[1] < assembly["outer"][1] - 6:
            # 下角第二点与背钉共 X，置于靠底边的受遮区域。
            new = screws["HB" + k[1]][0], assembly["outer"][1] - 4
            q = dict(q, uv=local(b, new), old_uv=q["uv"])
        yield q
        if k.startswith("S") and mate.endswith("05"):
            # 以第 5 片舌的中心作横向基准，深度取目标片的实际中平面。
            for key in ON_LAPS:
                if key[:2] != mate[:2]:
                    continue
                layer = wood[key]
                z = layer["origin"][2] + layer["size"][2] / 2
                uv = local(b, (world(b, q["uv"])[0], z))
                yield dict(q, uv=uv, mate=[key + "/Ply.1", q["mate"][1]], lap_for=key)
        if k == "MR" and mate.startswith("MP"):
            # R3 assembly61.py / bridge() 的六垫中心。实际覆盖另从 STEP 回读。
            x = world(b, q["uv"])[0]
            for j, y in enumerate((55, 82), 1):
                yield dict(q, uv=local(b, (x, y)), mate=[mate[:3] + str(j) + "/Pad.1", 0])
    # 屏轨两端各增一枚对位点，可与原中心一起检查偏转。
    for mate in ("DR1", "DR2"):
        b, m = wood["F01"], wood[mate]
        u, z, x = m["origin"]
        length, _, thickness = m["size"]
        for fraction in (0.1, 0.9):
            xy = x + thickness / 2, u + length * fraction
            yield {
                "id": "F01",
                "uv": local(b, xy),
                "normal": "Z+",
                "mate": [mate + "/Ply.1", z - b["origin"][2] - b["size"][2]],
                "rail_fraction": fraction,
            }


def aim(k, mate, xy):
    """返回真实装配基准及其在承板平面的投影，用于确定尖点朝向。"""
    x, y = xy
    if k.startswith("S"):
        return "F01", (x, wood["F01"]["size"][2])
    if k.startswith("C") or mate.startswith("C"):
        key = "HB" + (k if k.startswith("C") else mate)[1]
        return key, screws[key]
    if k.startswith("K"):
        return "H" + k[:2], screws["H" + k[:2]]
    if mate.startswith("K"):
        # 尖点本身在键托轴心，方向指向该组第一个键垫中心。
        key = mate[:2] + "T1"
        pad = wood[key]
        return key, world(pad, pad["marks"][0])
    if (k.startswith("J") and k[2] == "R") or mate.startswith("J"):
        prefix = "H" + (k if k.startswith("J") else mate)[:2]
        key = min(
            (s for s in screws if s.startswith(prefix)), key=lambda s: math.dist(xy, screws[s])
        )
        return key, screws[key]
    if k.startswith("J"):
        key = "J-" + k[1]
        pose = assembly["poses"]["poses"][key]
        return key, (pose["x"], pose["y"])
    if mate.startswith("MP"):
        if mate in ("MP11", "MP12"):
            key = "ER" + mate[-1]
            rail = wood[key]
            u, _, y = rail["origin"]
            return key, (u + rail["size"][0] / 2, y + rail["size"][2] / 2)
        pose = assembly["poses"]["poses"]["M"]
        return "M", (pose["x"], pose["y"])
    # 立板沿其足印长轴，指向整机正坐标端。
    m = wood[mate]
    end = m["origin"][0] + m["size"][0]
    return mate + "+" + m["plane"][0], ((end, y) if m["plane"] == "XZ" else (x, end))


def guides():
    for q in contacts():
        k = q["id"]
        b = wood[k]
        mate = q["mate"][0].split("/")[0]
        normal = COVERS.get(k, "Z+" if b["flip"] == "u" else "Z-")
        if q["normal"] != normal or q["mate"][0] not in assembly["parts"][mate]["tags"]:
            raise ValueError(q)
        tip = world(b, q["uv"])
        target, end = aim(k, mate, tip)
        x, y = tip
        length = math.dist(tip, end)
        dx, dy = (end[0] - x) / length, (end[1] - y) / length
        a, c = [
            (x - dx * LENGTH - dy * w, y - dy * LENGTH + dx * w) for w in (-HALF_WIDTH, HALF_WIDTH)
        ]
        back = k in COVERS
        vertices = [master_xy(k, local(b, p), back) for p in (a, tip, c)]
        yield dict(
            **q,
            target=target,
            target_plane_mm=end,
            tip_plane_mm=tip,
            side="BACK" if back else "FRONT",
            dxf_mm=vertices,
        )
