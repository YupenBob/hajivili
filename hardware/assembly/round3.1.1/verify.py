"""R3.1.1 离线验收。按落盘文件反算面向、几何、接合及视线。NOT FOR FABRICATION。"""

import argparse
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

import ezdxf
import numpy as np
import shapely as sh
from credit import CENTER, NAME, OLD, PITCH, T47, credit, rings
from evidence import records
from flip import blank, check
from guides import (
    ART,
    ASM,
    COVERS,
    CUT,
    HERE,
    ON_LAPS,
    R3,
    REF,
    STATUS,
    H,
    W,
    placements,
    read,
    wood,
)
from header_guard import check_dependency, check_header
from markings import REG, features, registration
from shapely import affinity as aff
from visibility import inspect

if not __debug__:
    raise RuntimeError("请在未禁用断言的 Python 环境下复核")

BASE_SHA = "292e3c7f192f8d214224e34553e54bad06f7ca3bd44976fa0f68b78b3356929c"
COLORS = {
    **{k: v["aci"] for k, v in read("nest.json")["layers"].items() if k != "MARK_POSITION"},
    ASM: 6,
    REG: 2,
}
ENG = (*ART, ASM, REG)
EPS = 1e-7


def sha(data):
    return hashlib.sha256(data).hexdigest()


def baseline():
    assert sha((R3 / "sha256.json").read_bytes()) == BASE_SHA
    sources = read("sha256.json")["sha256"]
    for name, digest in sources.items():
        assert sha((R3 / name).read_bytes()) == digest, name
    assert len(wood) == len(placements) == 136 and (W, H) == (423, 422)
    print("R3 SHA-256", len(sources), "OK", flush=True)


def parse(data, name, design=False):
    assert data.startswith(
        f"999\nHajiVILI-H1 | {Path(name).stem} | 1:1 mm | {STATUS}\n".encode()
    ), name
    assert b"MARK_POSITION" not in data, name
    check_header(data, name)
    d = ezdxf.read(io.StringIO(data.decode("utf8")))
    audit = d.audit()
    assert not audit.errors and not audit.fixes, name
    assert d.dxfversion == "AC1024" and d.units == 4 and d.header["$MEASUREMENT"] == 1, name
    assert tuple(d.header["$INSBASE"]) == (0, 0, 0)
    counts = Counter(e.dxf.layer for e in d.modelspace())
    assert counts and {l.dxf.name for l in d.layers} == set(counts) | {"0", "Defpoints"}, name
    for layer in counts:
        l = d.layers.get(layer)
        assert l.dxf.color == COLORS[layer] and l.dxf.linetype.upper() == "CONTINUOUS", name
        assert not l.is_off() and not l.is_frozen(), name
    if design:
        assert all(counts[k] for k in REF), name
        assert len(d.modelspace().query('DIMENSION[layer=="REF_DIM"]')) == 2
        assert any(STATUS in e.dxf.text for e in d.modelspace().query('TEXT[layer=="REF_NOTES"]'))
        assert any(
            "R3.1.1" in e.dxf.text for e in d.modelspace().query('TEXT[layer=="REF_PART_NO"]')
        )
    else:
        assert b"REF_" not in data and not (set(REF) & counts.keys()), name
        assert all(not len(b) for b in d.blocks if b.name != "*Model_Space"), name
        assert set(counts) <= (set(CUT) if "-CUT-" in name else set(ENG)), name
        assert all(e.dxftype() in ("CIRCLE", "LWPOLYLINE") for e in d.modelspace()), name
        assert tuple(d.header["$EXTMIN"]) == (0, 0, 0)
    return d, counts


def points(e):
    return [tuple(pt) for pt in e.get_points("xy")]


def signature(e):
    assert e.dxftype() in ("CIRCLE", "LWPOLYLINE"), e.dxftype()
    layer = e.dxf.layer
    assert e.dxf.color == 256 and not e.dxf.invisible
    assert tuple(e.dxf.extrusion) == (0, 0, 1) and not e.dxf.thickness
    if e.dxftype() == "CIRCLE":
        assert layer == "CUT_INNER" and e.dxf.radius > 0 and e.dxf.center.z == 0
        return layer, "CIRCLE", tuple(e.dxf.center), e.dxf.radius
    assert e.dxftype() == "LWPOLYLINE" and e.closed
    assert not (e.has_arc or e.has_width or e.dxf.elevation)
    pts = tuple(points(e))
    assert len(pts) == len(set(pts)) and len(pts) >= 3
    shape = sh.Polygon(pts)
    assert shape.is_valid and shape.area > 0
    return layer, "LWPOLYLINE", pts


def paths(doc, allowed):
    return Counter(signature(e) for e in doc.modelspace() if e.dxf.layer in allowed)


def outline(entity):
    if entity.dxftype() == "CIRCLE":
        return sh.Point(entity.dxf.center.xy).buffer(entity.dxf.radius, quad_segs=256)
    return sh.Polygon(points(entity))


def part_regions():
    # 逐件原始轮廓扣孔，避免把屏窗内的独立角片误判为面板表面。
    regions = {}
    for k, b in wood.items():
        ms = ezdxf.readfile(R3 / "machine" / (k + ".dxf")).modelspace()
        (outer,) = ms.query('*[layer=="CUT_OUTER"]')
        body = outline(outer)
        assert np.allclose(body.bounds, [0, 0, *b["size"][:2]], rtol=0, atol=EPS)
        holes = [outline(e) for e in ms if e.dxf.layer == "CUT_INNER"]
        assert len(holes) == b["holes"]
        region = body.difference(sh.union_all(holes))
        assert region.is_valid and abs(region.area - b["area"]) < 0.1, k
        regions[k] = region
    return regions


def mark_key(pts):
    return tuple(tuple(round(float(v), 7) for v in pt) for pt in pts)


def plane_path(k, vertices, back):
    b, p = wood[k], placements[k]
    # 从机器 DXF 沿局部框、排版、单件翻轴，逆推实际装配平面。
    x, y = np.asarray(vertices).T
    u = (W - x if back else x) - p["x"]
    v = H - y - p["y"]
    if "u" in b["flip"]:
        u = b["size"][0] - u
    if "v" in b["flip"]:
        v = b["size"][1] - v
    return np.column_stack((u, v)) + b["origin"][:2]


def edge_check(cut, engravings):
    # 将反面映回物理板面，只在内存中比对切边，不生成合面图。
    circles = [(sh.Point(e.dxf.center.xy), e.dxf.radius) for e in cut if e.dxftype() == "CIRCLE"]
    loops = [outline(e).exterior for e in cut if e.dxftype() == "LWPOLYLINE"]
    tree = sh.STRtree(loops)
    for i, line in enumerate(loops):
        assert set(tree.query(line, predicate="intersects")) == {i}
    for i, (center, radius) in enumerate(circles):
        assert center.distance(loops[tree.nearest(center)]) > radius
        assert all(center.distance(c) > radius + r for c, r in circles[:i])
    gaps = defaultdict(list)
    for side, entities in engravings.items():
        lines = []
        for e in entities:
            pts = [(W - x if side == "BACK" else x, y) for x, y in points(e)]
            line = sh.LineString(pts + pts[:1])
            lines.append(line)
            gap = min(
                line.distance(loops[tree.nearest(line)]),
                min(line.distance(c) - r for c, r in circles),
            )
            assert gap >= 0.30 - EPS, (side, e, gap)
            gaps[side + "/" + e.dxf.layer].append(gap)
        assert len(set(sh.to_wkb(sh.normalize(lines)))) == len(lines)
        index = sh.STRtree(lines)
        for i, line in enumerate(lines):
            for j in index.query(line, predicate="intersects"):
                if j < i:
                    assert line.intersection(lines[j]).length < EPS, (side, i, j)
    return {k: round(min(v), 6) for k, v in gaps.items()}


def parity(polygons):
    return sh.build_area(sh.MultiLineString([p.exterior.coords for p in polygons]))


def audit_credit(front, source):
    """坐标直接比对未修改字标和装饰。分别重建两版署名，在每个像素中心解码。"""
    p = placements["F02"]
    left, top = p["x"], H - p["y"]

    def divide(doc):
        unchanged, polys = Counter(), []
        for e in doc.modelspace():
            if e.dxf.layer not in ART:
                continue
            poly = sh.Polygon([(x - left, top - y) for x, y in points(e)])
            if e.dxf.layer == "ENGRAVE_LOGO" and sh.box(90, 74, 130, 80).covers(poly):
                polys.append(poly)
            else:
                unchanged[signature(e)] += 1
        return unchanged, polys

    before, old = divide(source)
    after, new = divide(front)
    assert before == after and len(old) == 30 and len(new) == 48
    for text, polys in [(OLD, old), (NAME, new)]:
        ink = parity(polys)
        assert ink.symmetric_difference(credit(text)).area < EPS
        bitmap = T47["bitmap"](text)
        xx, yy = np.meshgrid(np.arange(len(bitmap[0])), np.arange(len(bitmap)))
        filled = sh.contains_xy(
            ink, 110 + (xx + 0.5 - len(bitmap[0]) / 2) * 0.43, 76.8 + (yy - 3) * 0.43
        )
        assert ["".join("#" if x else "." for x in row) for row in filled] == bitmap
    return {
        "panel": "F02",
        "designer": NAME,
        "unchanged_curves": sum(after.values()),
        "removed_loops": len(old),
        "added_loops": len(new),
        "pixel_mm": PITCH,
        "baseline_center_mm": CENTER,
        "local_bounds_mm": credit(NAME).bounds,
        "decoded_cells": int(filled.size),
        "changed_elsewhere": 0,
    }


def recover(rows, actual, regions):
    # 按读回闭环索引重建各组实面。每一环仅能匹配一次。
    index = {}
    for side, entities in actual.items():
        for e in entities:
            if e.dxf.layer == ASM:
                key = (side, mark_key(points(e)))
                assert key not in index
                index[key] = e
    for q in rows:
        k = q["id"]
        side = q["side"]
        back = side == "BACK"
        assert back == (k in COVERS)
        b, p = wood[k], placements[k]
        assert q["normal"] == COVERS.get(k, "Z+" if b["flip"] == "u" else "Z-")
        assert b["plane"] == "".join(s for s in "XYZ" if s != q["normal"][0])
        entities = [index.pop((side, mark_key(ring))) for ring in rings(q["geom"])]
        ink = parity([outline(e) for e in entities])
        assert ink.symmetric_difference(q["geom"]).area < EPS, (k, q["text"])
        q["handles"] = [e.dxf.handle for e in entities]
        q["plane_ink"] = sh.transform(ink, lambda xy, k=k, back=back: plane_path(k, xy, back))
        q["bounds_mm"] = ink.bounds
        local = aff.translate(ink, -(p["inside_x"] if back else p["x"]), p["y"] + p["h"] - H)
        if back:
            local = aff.scale(local, -1, 1, origin=(p["w"] / 2, 0))
        assert regions[k].contains(local), k
        if q["kind"] in ("weight", "glue_boundary", "glue_line"):
            assert k != "F02" and "/Ply." in q["mate"][0] and q["mate"][1] > 0
        if q["kind"] == "pair_layer":
            assert q["text"] == q["mate"][0].split("/")[0]
    assert not index
    assert set(wood) <= {r["text"] for r in rows}
    assert Counter(q["text"] for q in rows if q["kind"] == "pair_layer") == Counter(
        {k: 1 for k in wood if k.startswith("C")}
    )
    assert all(
        any(r["id"] == k and r["kind"] == "part" and r["text"] == k for r in rows)
        for k in wood
        if k.startswith("C") and k not in (*ON_LAPS, "CB05")
    )
    assert not any(r["id"] in ON_LAPS for r in rows)


def filled_check(actual):
    fid = {}
    for side, entities in actual.items():
        layers = {
            k: parity([outline(e) for e in entities if e.dxf.layer == k])
            for k in {e.dxf.layer for e in entities}
        }
        for k, shape in layers.items():
            assert shape.is_valid and not shape.is_empty and sh.box(0, 0, W, H).covers(shape)
            for other, second in layers.items():
                if other != k:
                    assert shape.intersection(second).area < EPS
        fid[side] = layers[REG]
        assert not sh.box(8, 8, W - 8, H - 8).intersects(fid[side])
        assert (
            fid[side].symmetric_difference(sh.union_all(list(registration(side == "BACK")))).area
            < EPS
        )
    assert (
        fid["FRONT"].symmetric_difference(aff.scale(fid["BACK"], -1, 1, origin=(W / 2, 0))).area
        < EPS
    )


def drawings(root):
    formal = root / "formal"
    spec = {"ENGRAVE-BACK": {ASM, REG}, "ENGRAVE-FRONT": set(ENG), "CUT-FRONT": set(CUT)}
    expected = {f"R3.1.1-{op}.dxf" for op in spec}
    assert {f.name for f in (formal / "machine").iterdir()} == expected
    assert {f.name for f in (formal / "design").iterdir()} == {
        f"R3.1.1-DESIGN-{s}.dxf" for s in ("FRONT", "BACK")
    }
    assert not any(p.suffix.lower() == ".dwg" for p in root.rglob("*"))
    docs, stats = {}, {}
    for op in (*spec, "DESIGN-FRONT", "DESIGN-BACK"):
        design = op.startswith("DESIGN")
        f = formal / ("design" if design else "machine") / f"R3.1.1-{op}.dxf"
        d, counts = parse(f.read_bytes(), f.name, design)
        docs[op] = d
        stats[op] = {
            "layers": counts,
            "types": Counter(e.dxftype() for e in d.modelspace()),
            "sha256": sha(f.read_bytes()),
        }
        if design:
            assert [e.get_measurement() for e in d.modelspace().query("DIMENSION")] == [W, H]
        else:
            assert set(counts) == spec[op]
            assert tuple(d.header["$EXTMAX"]) == (W, H, 0)
            if op.startswith("ENGRAVE"):
                assert f.read_bytes() == (root / "quick" / (f.stem + "-QUICK.dxf")).read_bytes()
        print(op, "HEADER $LIGHTGLYPHDISPLAY 280=1", dict(counts), flush=True)
    full = {}
    for side in ("FRONT", "BACK"):
        design = docs["DESIGN-" + side]
        original = ezdxf.readfile(
            R3 / "design" / ("MASTER.dxf" if side == "FRONT" else "MASTER-I.dxf")
        )
        assert Counter(e.dxf.layer for e in design.modelspace() if e.dxf.layer in REF) == Counter(
            e.dxf.layer for e in original.modelspace() if e.dxf.layer in REF
        )
        machine = docs["ENGRAVE-" + side]
        assert paths(design, ENG) == paths(machine, ENG)
        assert paths(design, CUT) == paths(original, CUT)
        if side == "FRONT":
            credit_report = audit_credit(machine, original)
            assert paths(design, CUT) == paths(docs["CUT-FRONT"], CUT)
        full[side] = list(machine.modelspace())
    cut = list(docs["CUT-FRONT"].modelspace())
    assert [e.dxf.layer for e in cut] == ["CUT_INNER"] * 68 + ["CUT_OUTER"] * 136
    assert sum(e.dxftype() == "CIRCLE" for e in cut) == 56
    rows = features()
    assert len(rows) == 836 and {q["kind"] for q in rows} == {
        "part",
        "pair",
        "pair_layer",
        "layer",
        "rail",
        "flip",
        "direction",
        "seat",
        "weight",
        "glue_line",
        "glue_boundary",
        "datum",
    }
    recover(rows, full, part_regions())
    filled_check(full)
    gaps = edge_check(cut, full)
    print("closed, separate, mapped", len(rows), "clearance", gaps, flush=True)
    return rows, {
        "files": stats,
        "credit": credit_report,
        "minimum_cut_distance_mm": gaps,
        "feature_counts": Counter(q["kind"] for q in rows),
        "covered_ids": len(wood),
        "marks_by_face": Counter(q["side"] for q in rows),
        "mixing": 0,
        "machine_ref": 0,
        "external_assembly_marks": 0,
        "open_paths": 0,
        "cut_fills": 0,
        "registration_pairs": 6,
    }


def verify(root, record):
    check_dependency()
    baseline()
    rows, report = drawings(root)
    sight = inspect(rows)
    assert min(sight["min_host_mm"], sight["min_mate_mm"]) >= 0.30
    common = {"status": STATUS, "revision": "R3.1.1", "unit": "mm"}
    review = blank()
    assert check(review)["decision"] == "STOP"
    report.update(
        **common,
        dxf="AC1024",
        scale="1:1",
        visibility=sight,
        process=[
            "ENGRAVE-BACK Fill",
            "manual flip",
            "ENGRAVE-FRONT Fill",
            "CUT-FRONT Line: CUT_INNER",
            "CUT-FRONT Line: CUT_OUTER",
        ],
        trial=None,
        machine_import=None,
        physical_visibility=None,
        release=None,
        flip=check(review),
        source_sha256_manifest=BASE_SHA,
    )
    table = [{k: v for k, v in q.items() if k not in ("geom", "plane_ink")} for q in rows]
    files = records(report, rows, COLORS)
    for name, content in [
        ("validation", report),
        ("registration", dict(**common, marks=table)),
        ("flip-record", review),
    ]:
        files[name + ".json"] = (
            json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    for name, data in files.items():
        path = root / "formal" / name
        if record:
            path.write_text(data, encoding="utf8")
        else:
            assert path.read_text(encoding="utf8") == data, path
    print("PASS", STATUS, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    verify(args.out, args.record)
