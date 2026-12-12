"""T61 • mm 1:1，原图保留 REF，机器副本逐实体白名单重建。"""

from core import MARK, OUT, S, dump, n, t
from shapely.geometry import box
from assembly61 import COVER, Project
from art61 import generate, paths, rings
import ezdxf, csv
from ezdxf import units
from collections import Counter
from itertools import combinations

LAYERS = {
    "CUT_OUTER": (1, "零件外廓闭线"),
    "CUT_INNER": (3, "贯通内孔及槽"),
    "ENGRAVE_LOGO": (30, "矢量品牌与字标，奇偶边界"),
    "ENGRAVE_ART": (5, "边框、像素、控制区与端口标识，奇偶边界"),
    "MARK_POSITION": (6, "仅内面，装配基准短十字"),
    "REF_DIM": (4, "外接尺寸与孔径索引"),
    "REF_PART_NO": (7, "图号、件号和标题"),
    "REF_NOTES": (8, "说明、图框与内面配准参考"),
}
MACHINE = {k for k in LAYERS if not k.startswith("REF_")}


def layout(m):
    sheets = {}
    w, h = S["sheet"]
    # 每张板的原点取正读左上，排版不旋转零件。
    sheets["N01"] = [
        ("F01", 10, 12),
        ("F02", 10, 147),
        ("S01", 241, 12),
        ("S02", 241, 65),
        ("S03", 241, 118),
        ("S04", 319, 118),
    ]
    for sheet, ids in [("N02", "AB"), ("N03", "CD")]:
        sheets[sheet] = [
            (f"C{k}{i + 1:02}", 12 + (i % 9) * 44, 14 + (j * 2 + i // 9) * 68)
            for j, k in enumerate(ids)
            for i in range(n)
        ]
    taken = {name for seq in sheets.values() for name, _, _ in seq}
    placed = sheets["N04"] = []
    x, y, line = 12, 14, 0
    for b in sorted(
        (b for k, b in m.boards.items() if k not in taken), key=lambda b: -b.h
    ):
        if x + b.w > w - 10:
            x, y, line = 12, y + line + 13, 0
        placed.append((b.id, x, y))
        x += max(b.w, 13) + 8
        line = max(line, b.h)
    assert Counter(k for seq in sheets.values() for k, x, y in seq) == Counter(
        m.boards.keys()
    )
    for sheet, seq in sheets.items():
        boxes = [box(x, y, x + m.boards[k].w, y + m.boards[k].h) for k, x, y in seq]
        assert all(
            box(S["margin"], S["margin"], w - S["margin"], h - S["margin"]).covers(b)
            for b in boxes
        ), sheet
        assert min(i.distance(j) for i, j in combinations(boxes, 2)) >= S["gap"]
    return sheets


def doc(layers):
    d = ezdxf.new("R2010", units=units.MM)
    d.header["$MEASUREMENT"] = 1
    d.header["$LUNITS"] = 2
    for name in sorted(layers):
        color, description = LAYERS[name]
        layer = d.layers.add(name, color=color, linetype="CONTINUOUS")
        layer.description = description
    return d


def write(d, path, bounds):
    from ezdxf import zoom

    zoom.extents(d.modelspace(), factor=1.12)
    d.modelspace().dxf.extmin = (*bounds[:2], 0)
    d.modelspace().dxf.extmax = (*bounds[2:], 0)
    d.saveas(path, fmt="asc")
    # 标记写入 999 元数据，绝不刻入面板或导入说明文字图元。
    data = path.read_bytes()
    path.write_bytes(b"999\nHajiVILI-H1 R3 | mm | NOT FOR FABRICATION\n" + data)


def save(d, stem, bounds):
    write(d, OUT / "design" / (stem + ".dxf"), bounds)
    allowed = [e for e in d.modelspace() if e.dxf.layer in MACHINE]
    candidate = doc({e.dxf.layer for e in allowed})
    for entity in allowed:
        assert entity.dxftype() in ("LINE", "CIRCLE", "LWPOLYLINE")
        candidate.modelspace().add_entity(entity.copy())
    write(candidate, OUT / "machine" / (stem + ".dxf"), bounds)


def label(ms, layer, text, x, y, size=2.3):
    ms.add_text(text, dxfattribs={"layer": layer, "height": size}).set_placement((x, y))


def frame(d, stem, w, h, inner, desc):
    ms = d.modelspace()
    width = max(130, w)

    def line(pts):
        ms.add_lwpolyline(pts, dxfattribs={"layer": "REF_NOTES"}, close=True)

    line([(-18, -27), (width + 16, -27), (width + 16, h + 19), (-18, h + 19)])
    label(ms, "REF_PART_NO", f"HajiVILI-H1    /    R3    /    {stem}", -12, -14, 3)
    label(ms, "REF_NOTES", f"{desc}   |   PLY {t:g} mm   |   1:1", -12, -19, 1.9)
    label(ms, "REF_NOTES", MARK + "    /    T61    /    G6 OPEN", -12, -24, 2.2)
    for u, v, base, angle in [
        ((0, h), (w, h), (0, h + 9), 0),
        ((0, 0), (0, h), (-9, 0), 90),
    ]:
        dim = ms.add_linear_dim(
            base,
            p1=u,
            p2=v,
            angle=angle,
            dxfattribs={"layer": "REF_DIM"},
            override={
                "dimtxt": 2.25,
                "dimasz": 1.6,
                "dimdec": 3,
                "dimexo": 1,
                "dimexe": 1,
                "dimgap": 0.75,
                "dimtad": 1,
            },
        )
        dim.render()
        for e in dim.dimension.get_geometry_block():
            e.dxf.layer = "REF_DIM"
    return (-18, -27, width + 16, h + 19)


def place(ms, b, x, y, inner, nest):
    # y 是 DXF 左下坐标。内面从正读图绕竖轴翻转，内标副本无切割。
    def to_dxf(uv):
        u, v = uv
        return (x + (b.w - u if inner else u), y + b.h - v)

    def at(x, y):
        return to_dxf(b.uv(x, y))

    def loop(layer, pts):
        ms.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    def cut(layer):
        return {"layer": "REF_NOTES" if inner else layer}

    for idx, pts in enumerate([b.poly.exterior, *b.poly.interiors]):
        ms.add_lwpolyline(
            [at(*pt) for pt in list(pts.coords)[:-1]],
            close=True,
            dxfattribs=cut("CUT_INNER" if idx else "CUT_OUTER"),
        )
    for u, v, r in b.circles:
        ms.add_circle(at(u, v), r, dxfattribs=cut("CUT_INNER"))
    if inner or b.id not in COVER:
        for u, v in b.marks:
            cx, cy = at(u, v)
            for i, j in [(0.36, 0), (0, 0.36)]:
                ms.add_line(
                    (cx - i, cy - j),
                    (cx + i, cy + j),
                    dxfattribs={"layer": "MARK_POSITION"},
                )
    else:
        for layer, geom in paths(b).items():
            for pts in rings(geom):
                loop(layer, [to_dxf(pt) for pt in pts])
    if nest:
        label(ms, "REF_PART_NO", b.id, x, y + b.h + 1.5, 1.9)
    else:
        if b.circles:
            desc = "   ".join(
                f"{count}x D{v:g}"
                for v, count in sorted(Counter(2 * r for _, _, r in b.circles).items())
            )
            label(ms, "REF_DIM", desc, 0, -6, 1.7)
        if not inner:
            for u, v, r in b.circles:
                cx, cy = at(u, v)
                for dx, dy in [(r + 0.25, 0), (0, r + 0.25)]:
                    ms.add_line(
                        (cx - dx, cy - dy),
                        (cx + dx, cy + dy),
                        dxfattribs={"layer": "REF_DIM"},
                    )


def make(m, stem, w, h, items, inner, nest):
    d = doc(LAYERS)
    stem += "-I" if inner else ""
    desc = (
        "INNER ONLY / MIRROR U / REF OUTLINE"
        if inner
        else (
            "OUTSIDE / SEE -I FOR INSIDE"
            if stem in COVER + ["N01"]
            else "INTERNAL / DATUM FACE"
        )
    )
    if not nest:
        b = m.boards[items[0][0]]
        if not b.marks:
            desc = "UPRIGHT / MARK ON MATING PLATE"
        if b.id not in COVER and b.flip == "u":
            desc = "INTERNAL / +Z FACE / MIRROR U"
        desc += " / QTY 1"
    bounds = frame(d, stem, w, h, inner, desc)
    for name, x, y in items:
        b = m.boards[name]
        place(d.modelspace(), b, w - x - b.w if inner else x, h - y - b.h, inner, nest)
    save(d, stem, bounds)


def generate_all(m):
    for folder in ("design", "machine"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    generate(m)
    sheets = layout(m)
    for stem, items in sheets.items():
        for side in [False, True] if stem == "N01" else [False]:
            make(m, stem, *S["sheet"], items, side, True)
    with (OUT / "parts.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "件号",
                "名称",
                "组",
                "材料",
                "数量",
                "展开宽",
                "展开高",
                "厚",
                "净面积 mm2",
                "基准平面",
                "三维 U0",
                "V0",
                "厚向起点",
                "正读翻轴",
                "板号",
                "排版 X",
                "排版 Y",
                "内标图",
                "STEP",
                "状态",
            ]
        )
        for sheet, items in sheets.items():
            for id, x, y in items:
                b = m.boards[id]
                for side in [False, True] if id in COVER else [False]:
                    make(m, id, b.w, b.h, [(id, 0, 0)], side, False)
                writer.writerow(
                    [
                        id,
                        b.name,
                        b.group,
                        "胶合板",
                        1,
                        *(round(v, 6) for v in (b.w, b.h, t, b.area)),
                        b.plane,
                        b.u,
                        b.v,
                        b.z,
                        b.flip,
                        sheet,
                        x,
                        y,
                        id + "-I" if id in COVER else id if b.marks else "见承板",
                        id + ".step",
                        MARK,
                    ]
                )
    dump(
        "nest.json",
        stock=S["sheet"],
        pieces=len(m.boards),
        origin="正读左上，Y 向下；-I 整板左右镜像",
        sheets=sheets,
        layers={
            k: dict(aci=v, linetype="CONTINUOUS", use=name)
            for k, (v, name) in LAYERS.items()
        },
    )
    print("DXF", len(list((OUT / "design").glob("*.dxf"))), "pairs", flush=True)


if __name__ == "__main__":
    generate_all(Project())
