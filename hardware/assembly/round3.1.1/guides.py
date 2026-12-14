"""R3.1.1 从已归档的装配接合点、承轨和紧固轴生成内侧对位符号。mm。"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
R3 = HERE.parent / "round3" / "results"
STATUS = "NOT FOR FABRICATION"
COVERS = dict(F01="Z+", F02="Z-", S01="Y+", S02="Y-", S03="X+", S04="X-")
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
    return tuple(b["size"][i] - (v - b["origin"][i]) if axis in b["flip"]
                 else v - b["origin"][i] for i, (v, axis) in enumerate(zip(point, "uv")))


def world(b, uv):
    return tuple(b["origin"][i] + (b["size"][i] - v if axis in b["flip"] else v)
                 for i, (v, axis) in enumerate(zip(uv, "uv")))


def master_xy(k, uv, back):
    p = placements[k]
    x = p["x"] + uv[0]
    return (W - x if back else x, H - p["y"] - uv[1])


def contacts():
    yield from read("registration.json")["probes"]
    # 承轨端点可检查偏转。ER2 不再依靠 ER1 的平移量间接找正。
    for k, mate in (("F01", "DR1"), ("F01", "DR2"), ("MR", "ER2")):
        b, m = wood[k], wood[mate]
        u, z, t = m["origin"]
        length, _, thickness = m["size"]
        for fraction in (0.1, 0.9):
            xy = (u + length * fraction, t + thickness / 2)
            if m["plane"] == "YZ":
                xy = xy[::-1]
            yield dict(id=k, uv=local(b, xy), normal="Z+",
                       mate=[mate + "/Ply.1", z - b["origin"][2] - b["size"][2]],
                       rail_fraction=fraction)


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
    if k.startswith("J") and k[2] == "R" or mate.startswith("J"):
        prefix = "H" + (k if k.startswith("J") else mate)[:2]
        key = min((s for s in screws if s.startswith(prefix)), key=lambda s: math.dist(xy, screws[s]))
        return key, screws[key]
    if k.startswith("J"):
        key = "J-" + k[1]
        pose = assembly["poses"]["poses"][key]
        return key, (pose["x"], pose["y"])
    if mate.startswith("MP"):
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
        a, c = [(x - dx * LENGTH - dy * w, y - dy * LENGTH + dx * w)
                for w in (-HALF_WIDTH, HALF_WIDTH)]
        back = k in COVERS
        vertices = [master_xy(k, local(b, p), back) for p in (a, tip, c)]
        yield dict(**q, target=target, target_plane_mm=end, tip_plane_mm=tip,
                   side="BACK" if back else "FRONT", dxf_mm=vertices)
