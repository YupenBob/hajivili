"""R3.1.1 正式版直接出图。只读 R3。NOT FOR FABRICATION。"""

import argparse
import shutil
from collections import Counter
from io import StringIO
from pathlib import Path

import ezdxf
from credit import change, rings
from ezdxf import zoom
from guides import ART, ASM, CUT, HERE, R3, STATUS, H, W, placements, wood
from header_guard import check_dependency, check_header
from markings import REG, features, registration
from shapely import affinity as aff

COLORS = {ASM: 6, REG: 2, ART[0]: 5, ART[1]: 30, CUT[0]: 1, CUT[1]: 3}


def save(doc, path, size=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    zoom.extents(doc.modelspace(), factor=1.08)
    if size:
        # ezdxf 自动同步跳过零向量原点。两面显式共用局部框与插入基准。
        doc.header["$EXTMIN"] = doc.modelspace().dxf.extmin = (0, 0, 0)
        doc.header["$EXTMAX"] = doc.modelspace().dxf.extmax = (*size, 0)
        doc.modelspace().dxf.limmin = (0, 0)
        doc.modelspace().dxf.limmax = size
    # 先在内存核查原始组码，避免异常写出器覆盖已有的有效图。
    stream = StringIO()
    stream.write(f"999\nHajiVILI-H1 | {path.stem} | 1:1 mm | {STATUS}\n")
    doc.write(stream)
    data = stream.getvalue().encode("utf8")
    check_header(data, path.name)
    path.write_bytes(data)


def machine(path, entities, layers, size):
    d = ezdxf.new("R2010", units=ezdxf.units.MM)
    d.header["$MEASUREMENT"] = 1
    for layer in layers:
        d.layers.add(layer, color=COLORS[layer], linetype="CONTINUOUS")
        for e in entities:
            if e.dxf.layer != layer:
                continue
            if not (
                e.dxftype() == "CIRCLE"
                and layer == "CUT_INNER"
                or e.dxftype() == "LWPOLYLINE"
                and e.closed
            ):
                raise ValueError((path, e))
            d.modelspace().add_entity(e.copy())
    # ezdxf 从无序集合补写这两类。在保存前固定次序，避免同图不同摘要。
    d.classes.add_required_classes(d.dxfversion)
    d.classes.classes.move_to_end(("LAYOUT", "AcDbLayout"))
    save(d, path, size)


def sheet(root, side, marks, part=None):
    back = side == "BACK"
    stem = (part or "MASTER") + ("-I" if back else "")
    name = stem if part else side
    doc = ezdxf.readfile(R3 / "design" / (stem + ".dxf"))
    ms = doc.modelspace()
    size = tuple(wood[part]["size"][:2]) if part else (W, H)
    for e in list(ms.query('*[layer=="MARK_POSITION"]')):
        ms.delete_entity(e)
    doc.layers.remove("MARK_POSITION")
    for layer in (ASM, REG):
        doc.layers.add(layer, color=COLORS[layer], linetype="CONTINUOUS")
    if not back and part in (None, "F02"):
        p = placements["F02"]
        change(ms, 0 if part else p["x"], size[1] if part else H - p["y"])

    def fill(geom, layer):
        for pts in rings(geom):
            ms.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    for q in marks:
        if q["side"] != side or part and q["id"] != part:
            continue
        geom = q["geom"]
        if part:
            p = placements[part]
            geom = aff.translate(geom, -(p["inside_x"] if back else p["x"]), p["y"] + p["h"] - H)
        fill(geom, ASM)
    if not part:
        for geom in registration(back):
            fill(geom, REG)
    for e in ms.query("TEXT"):
        t = e.dxf.text.replace("    R3    ", "    R3.1.1    ").replace(
            "    T61    ", "    R3.1.1    "
        )
        if "NO CUT OR ART" in t:
            t = t.replace("NO CUT OR ART", "ASSEMBLY + WASTE DATUM ONLY")
        e.dxf.text = t
    used = Counter(e.dxf.layer for e in ms)
    for layer in COLORS:
        if layer not in used:
            doc.layers.remove(layer)
    save(doc, root / "design" / f"R3.1.1-DESIGN-{name}.dxf")
    # 模型空间实体顺序也是内孔在前。输出清单不代表软件已按此排序。
    for op, allowed in (("ENGRAVE", (*ART, ASM, REG)), ("CUT", ("CUT_INNER", "CUT_OUTER"))):
        layers = [l for l in allowed if l in used]
        if layers:
            if back and op == "CUT":
                raise ValueError(stem)
            path = root / "machine" / f"R3.1.1-{op}-{name}.dxf"
            machine(path, ms, layers, size)
            print(path.name, {k: used[k] for k in layers}, STATUS, flush=True)


def generate(root, part=None):
    check_dependency()
    ezdxf.options.write_fixed_meta_data_for_testing = True
    marks = features()
    if part:
        if (R3 / "design" / (part + "-I.dxf")).exists():
            sheet(root / "part", "BACK", marks, part)
        sheet(root / "part", "FRONT", marks, part)
        return
    for side in ("BACK", "FRONT"):
        sheet(root / "formal", side, marks)
    # 仅为旧文件名保留字节相同的别名，不是新一轮试刻。
    (root / "quick").mkdir(exist_ok=True)
    for side in ("BACK", "FRONT"):
        base = f"R3.1.1-ENGRAVE-{side}"
        shutil.copyfile(
            root / "formal" / "machine" / (base + ".dxf"), root / "quick" / (base + "-QUICK.dxf")
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=sorted(wood), help="单件审查副本，另指定输出目录")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.part and not args.out:
        parser.error("单件请指定 --out")
    generate(args.out or HERE / "results", args.part)
