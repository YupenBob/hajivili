"""R3.1.1 只读 R3 原图。先独立生成 QUICK，正式版由同一组基准导出。"""
import argparse
from collections import Counter
from pathlib import Path
import ezdxf
from ezdxf import zoom

from guides import ART, ASM, CUT, HERE, H, R3, STATUS, W, guides

BASE = {"FRONT": "MASTER", "BACK": "MASTER-I"}
COLORS = {ASM: 6, ART[0]: 5, ART[1]: 30, CUT[0]: 1, CUT[1]: 3}


def save(doc, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    zoom.extents(doc.modelspace(), factor=1.08)
    # ezdxf 的自动同步会跳过零向量原点。两面显式共用局部框和插入基准。
    doc.header["$EXTMIN"] = doc.modelspace().dxf.extmin = (0, 0, 0)
    doc.header["$EXTMAX"] = doc.modelspace().dxf.extmax = (W, H, 0)
    doc.modelspace().dxf.limmin = (0, 0)
    doc.modelspace().dxf.limmax = (W, H)
    doc.saveas(path)
    header = f"999\nHajiVILI-H1 | {path.stem} | 1:1 mm | {STATUS}\n"
    path.write_bytes(header.encode("ascii") + path.read_bytes())


def machine(path, entities, layers):
    d = ezdxf.new("R2010", units=ezdxf.units.MM)
    d.header["$MEASUREMENT"] = 1
    for layer in layers:
        d.layers.add(layer, color=COLORS[layer], linetype="CONTINUOUS")
    for e in entities:
        if e.dxf.layer in layers:
            d.modelspace().add_entity(e.copy())
    save(d, path)
    check = ezdxf.readfile(path)
    counts = Counter(e.dxf.layer for e in check.modelspace())
    if set(counts) != set(layers) or check.dxfversion != "AC1024" or check.units != 4:
        raise ValueError((path, counts))
    print(path.name, dict(counts), check.dxfversion, "mm", STATUS)


def generate(root):
    for side, base in BASE.items():
        doc = ezdxf.readfile(R3 / "design" / (base + ".dxf"))
        ms = doc.modelspace()
        for e in list(ms.query('*[layer=="MARK_POSITION"]')):
            ms.delete_entity(e)
        doc.layers.remove("MARK_POSITION")
        doc.layers.add(ASM, color=COLORS[ASM], linetype="CONTINUOUS")
        for q in guides():
            if q["side"] == side:
                ms.add_lwpolyline(q["dxf_mm"], dxfattribs={"layer": ASM})
        engrave = (*ART, ASM) if side == "FRONT" else (ASM,)
        machine(root / "quick" / f"R3.1.1-ENGRAVE-{side}-QUICK.dxf", ms, engrave)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    ezdxf.options.write_fixed_meta_data_for_testing = True
    generate(args.out)
