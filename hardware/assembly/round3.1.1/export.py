"""R3.1.1，只读 R3 原图。先独立生成 QUICK，正式版由同一组基准导出。"""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import ezdxf
from ezdxf import zoom

from guides import ART, ASM, CUT, HERE, H, ON_LAPS, R3, STATUS, W, guides, placements, read, wood
from pack import bundle, quick

COLORS = {ASM: 6, ART[0]: 5, ART[1]: 30, CUT[0]: 1, CUT[1]: 3}
NEST = read("nest.json")


def save(doc, path, size=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    zoom.extents(doc.modelspace(), factor=1.08)
    if size:
        # ezdxf 自动同步会跳过零向量原点。两面显式共用局部框和插入基准。
        doc.header["$EXTMIN"] = doc.modelspace().dxf.extmin = (0, 0, 0)
        doc.header["$EXTMAX"] = doc.modelspace().dxf.extmax = (*size, 0)
        doc.modelspace().dxf.limmin = (0, 0)
        doc.modelspace().dxf.limmax = size
    doc.saveas(path)
    header = f"999\nHajiVILI-H1 | {path.stem} | 1:1 mm | {STATUS}\n"
    path.write_bytes(header.encode("ascii") + path.read_bytes())


def machine(path, entities, layers, size):
    d = ezdxf.new("R2010", units=ezdxf.units.MM)
    d.header["$MEASUREMENT"] = 1
    descriptions = {"ENGRAVE_ASSEMBLY": "内部安装辅助尖标（对位+方向）",
                    "ENGRAVE_ART": "外饰/装饰雕刻", "ENGRAVE_LOGO": "星核 H/品牌字标雕刻",
                    "CUT_OUTER": "零件外轮廓切割（贯通）", "CUT_INNER": "内孔/槽/接口切割"}
    for layer in layers:
        d.layers.add(layer, color=COLORS[layer], linetype="CONTINUOUS").description = descriptions.get(layer, "")
    for e in entities:
        if e.dxf.layer in layers:
            d.modelspace().add_entity(e.copy())
    save(d, path, size)


def layout(stem):
    key = stem.removesuffix("-I")
    if key == "MASTER":
        return (W, H), {k: (p["x"], p["y"]) for k, p in placements.items()}
    if key in NEST["sheets"]:
        return tuple(NEST["stock"]), {k: (x, y) for k, x, y in NEST["sheets"][key]}
    return tuple(wood[key]["size"][:2]), {key: (0, 0)}


def design(stem, marks):
    doc = ezdxf.readfile(R3 / "design" / (stem + ".dxf"))
    ms = doc.modelspace()
    size, pos = layout(stem)
    side = "BACK" if stem.endswith("-I") else "FRONT"
    for e in list(ms.query('*[layer=="MARK_POSITION"]')):
        ms.delete_entity(e)
    doc.layers.remove("MARK_POSITION")
    doc.layers.add(ASM, color=COLORS[ASM], linetype="CONTINUOUS").description = "内部接合面定向尖标"
    for q in marks:
        k = q["id"]
        if q["side"] != side or k not in pos:
            continue
        # 总图仅平移至单件或 A3 所在框。BACK 的横向平移须计入两框宽差。
        x, y = pos[k]
        dx, dy = x - placements[k]["x"], size[1] - H + placements[k]["y"] - y
        if side == "BACK":
            dx = size[0] - W - dx
        ms.add_lwpolyline([(u + dx, v + dy) for u, v in q["dxf_mm"]], dxfattribs={"layer": ASM})
    for e in ms.query("TEXT"):
        t = e.dxf.text.replace("    R3    ", "    R3.1.1    ").replace("    T61    ", "    R3.1.1    ")
        if stem in ON_LAPS and t.startswith("INTERNAL"):
            t = "DATUM ON S01 AND " + ("S03" if stem[1] == "A" else "S04") + " / QTY 1   |   PLY 2 mm   |   1:1"
        e.dxf.text = t
    used = Counter(e.dxf.layer for e in ms)
    for layer in COLORS:
        if layer not in used:
            doc.layers.remove(layer)
    return doc, size, side, used


def sheet(root, stem, marks, trial=False):
    doc, size, side, used = design(stem, marks)
    name = side if stem.startswith("MASTER") else stem
    if not trial:
        save(doc, root / "design" / f"R3.1.1-DESIGN-{name}.dxf")
    for op, allowed in (("ENGRAVE", (*ART, ASM)), ("CUT", CUT)):
        layers = [l for l in allowed if l in used]
        if not layers or (trial and op == "CUT"):
            continue
        if trial:
            path = root / "quick" / f"R3.1.1-ENGRAVE-{side}-QUICK.dxf"
        else:
            path = root / "machine" / f"R3.1.1-{op}-{name}.dxf"
        machine(path, doc.modelspace(), layers, size)
        if stem.startswith("MASTER"):
            print(path.name, {k: used[k] for k in layers}, STATUS, flush=True)


def generate(root, trial):
    marks = list(guides())
    dest = root if trial else root / "formal"
    for stem in ("MASTER", "MASTER-I"):
        sheet(dest, stem, marks, trial)
    if trial:
        quick(root)
        return
    # 逐件和备用排版与主包分开存放，不额外计件，不导出空白机器图。
    with TemporaryDirectory(dir=root) as folder:
        scratch = Path(folder)
        for src in sorted((R3 / "design").glob("*.dxf")):
            if not src.stem.startswith("MASTER"):
                group = "A3" if src.stem.startswith("N0") else "parts"
                sheet(scratch / group, src.stem, marks)
        bundle(dest / "R3.1.1-DETAILS.zip",
               [(p, p.relative_to(scratch).as_posix()) for p in scratch.rglob("*.dxf")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("quick", "formal"))
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    ezdxf.options.write_fixed_meta_data_for_testing = True
    generate(args.out, args.mode == "quick")
