"""R3.1.1 离线验收。按落盘文件反算面向、几何、接合及视线。NOT FOR FABRICATION。"""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

import ezdxf
import numpy as np
import shapely as sh

from guides import (ART, ASM, COVERS, CUT, H, HERE, ON_LAPS, R3, REF, STATUS, W,
                    guides, placements, read, wood)
from visibility import inspect

if not __debug__:
    raise RuntimeError("请在未禁用断言的 Python 环境下复核")

BASE_SHA = "292e3c7f192f8d214224e34553e54bad06f7ca3bd44976fa0f68b78b3356929c"
COLORS = {**{k: v["aci"] for k, v in read("nest.json")["layers"].items()
             if k != "MARK_POSITION"}, ASM: 6}
ENG = (*ART, ASM)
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
    assert data.startswith(f"999\nHajiVILI-H1 | {name.removesuffix('.dxf')} | 1:1 mm | {STATUS}\n".encode()), name
    assert b"MARK_POSITION" not in data, name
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
        assert any("R3.1.1" in e.dxf.text for e in d.modelspace().query('TEXT[layer=="REF_PART_NO"]'))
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
    layer = e.dxf.layer
    assert e.dxf.color == 256 and not e.dxf.invisible
    assert tuple(e.dxf.extrusion) == (0, 0, 1) and not e.dxf.thickness
    if e.dxftype() == "CIRCLE":
        assert layer == "CUT_INNER" and e.dxf.radius > 0 and e.dxf.center.z == 0
        return layer, "CIRCLE", tuple(e.dxf.center), e.dxf.radius
    assert e.dxftype() == "LWPOLYLINE" and e.closed == (layer != ASM)
    assert not (e.has_arc or e.has_width or e.dxf.elevation)
    pts = tuple(points(e))
    assert len(pts) == len(set(pts)) and len(pts) >= 3
    if layer == ASM:
        assert len(pts) == 3 and sh.LineString(pts).is_simple
    else:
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
        outer, = ms.query('*[layer=="CUT_OUTER"]')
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


def recover(rows, actual, regions):
    expected = {(q["side"], mark_key(q["dxf_mm"])): q for q in rows}
    assert len(expected) == len(rows) == 237
    for side, pts in actual:
        q = expected.pop((side, mark_key(pts)))
        k = q["id"]
        b, p = wood[k], placements[k]
        back = side == "BACK"
        assert back == (k in COVERS)
        assert q["normal"] == COVERS.get(k, "Z+" if b["flip"] == "u" else "Z-")
        assert b["plane"] == "".join(s for s in "XYZ" if s != q["normal"][0])
        part = [( (W-x if back else x) - p["x"], y - (H-p["y"]-p["h"]) ) for x, y in pts]
        assert regions[k].contains(sh.LineString(part)), (side, k, pts)
        path = plane_path(k, pts, back)
        assert math.dist(path[1], q["tip_plane_mm"]) < EPS
        direction = path[1] - (path[0]+path[2])/2
        target = q["target_plane_mm"] - path[1]
        assert np.dot(direction, target) > 0 and abs(np.linalg.det([direction, target])) < EPS
        q.update(plane_path_mm=path.tolist(), dxf_mm=pts)
    assert not expected
    assert Counter(r["lap_for"] for r in rows if "lap_for" in r) == {k: 2 for k in ON_LAPS}
    assert {r["id"] for r in rows} == set(wood) - set(ON_LAPS) - set(read("registration.json")["edges_on_mate"])


def edge_check(cut, engravings):
    # 将反面映回物理板面，只在内存中比对切边，不生成合面图。
    circles = [(sh.Point(e.dxf.center.xy), e.dxf.radius) for e in cut if e.dxftype() == "CIRCLE"]
    loops = [outline(e).exterior for e in cut if e.dxftype() == "LWPOLYLINE"]
    tree = sh.STRtree(loops)
    for i, line in enumerate(loops):
        assert set(tree.query(line, predicate="intersects")) == {i}
    for i, (center, radius) in enumerate(circles):
        assert center.distance(loops[tree.nearest(center)]) > radius
        assert all(center.distance(c) > radius+r for c, r in circles[:i])
    gaps = defaultdict(list)
    for side, entities in engravings.items():
        lines = []
        for e in entities:
            pts = [(W-x if side == "BACK" else x, y) for x, y in points(e)]
            line = sh.LineString(pts if e.dxf.layer == ASM else pts + pts[:1])
            lines.append(line)
            gap = min(line.distance(loops[tree.nearest(line)]),
                      min(line.distance(c)-r for c, r in circles))
            assert gap > EPS, (side, e, gap)
            gaps[side + "/" + e.dxf.layer].append(gap)
        assert len(set(sh.to_wkb(sh.normalize(lines)))) == len(lines)
        index = sh.STRtree(lines)
        for i, line in enumerate(lines):
            for j in index.query(line, predicate="intersects"):
                if j < i:
                    assert line.intersection(lines[j]).length < EPS, (side, i, j)
    return {k: round(min(v), 6) for k, v in gaps.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visibility", action="store_true", help="运行 STEP 穿窗/端口斜视检查（较慢）")
    args = parser.parse_args()

    baseline()
    rows = list(guides())
    assert len(rows) == 237, len(rows)
    print("marks", Counter(r["side"] for r in rows), flush=True)
    regions = part_regions()
    print("parts", len(regions), "OK", flush=True)

    formal = HERE / "results" / "formal"
    machine = formal / "machine"
    cut = parse((machine / "R3.1.1-CUT-FRONT.dxf").read_bytes(), "R3.1.1-CUT-FRONT")
    front = parse((machine / "R3.1.1-ENGRAVE-FRONT.dxf").read_bytes(), "R3.1.1-ENGRAVE-FRONT")
    back = parse((machine / "R3.1.1-ENGRAVE-BACK.dxf").read_bytes(), "R3.1.1-ENGRAVE-BACK")
    print("cut", cut[1], "front", front[1], "back", back[1], flush=True)

    actual = []
    for side, doc in (("FRONT", front[0]), ("BACK", back[0])):
        for e in doc.modelspace():
            if e.dxf.layer == ASM:
                actual.append((side, points(e)))
    assert len(actual) == 237, len(actual)
    recover(rows, actual, regions)
    print("recover 237 OK", flush=True)

    gaps = edge_check(list(cut[0].modelspace()), {"FRONT": list(front[0].modelspace()), "BACK": list(back[0].modelspace())})
    print("edge gaps", gaps, flush=True)

    for name in ("R3.1.1-DESIGN-FRONT.dxf", "R3.1.1-DESIGN-BACK.dxf"):
        parse((formal / "design" / name).read_bytes(), name, design=True)
        print("design", name, "OK", flush=True)

    quick = HERE / "results" / "quick"
    for side in ("FRONT", "BACK"):
        name = f"R3.1.1-ENGRAVE-{side}-QUICK.dxf"
        q = parse((quick / name).read_bytes(), name)
        marks = Counter(e.dxf.layer for e in q[0].modelspace())
        assert marks.get(ASM, 0) == (178 if side == "FRONT" else 59), (side, marks)
        print("quick", side, marks, flush=True)

    if args.visibility:
        report = inspect(rows)
        print("visibility", report, flush=True)
    else:
        print("visibility SKIPPED (use --visibility for full acceptance)", flush=True)
    print("R3.1.1 VERIFY PASS", flush=True)


if __name__ == "__main__":
    main()
