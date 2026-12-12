"""T61 独立落盘核验。无需再运行生成器，XCAF + DXF + SVG + PDF。"""

from pathlib import Path
from collections import Counter
import json, os, sys, csv
import cadquery as cq
import numpy as np
import ezdxf
from shapely.geometry import Polygon
import hashlib

HERE = Path(__file__).resolve().parent
OUT = Path(os.getenv("H1_OUT", HERE / "results")).resolve()
sys.path.insert(0, str(HERE.parent / "round2.2.2"))
from cad_reader import groups

MARK = "NOT FOR FABRICATION"


def read(name):
    return json.loads((OUT / name).read_text())


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


info = read("assembly.json")
wood = {b["id"]: b for b in info["wood"]}
nest = read("nest.json")
ext = ["F01", "F02", "S01", "S02", "S03", "S04"]
white = {"CUT_OUTER", "CUT_INNER", "ENGRAVE_ART", "ENGRAVE_LOGO", "MARK_POSITION"}


def rounded(pt):
    return tuple(round(v, 5) for v in pt)


def features(solids):
    return sorted(rounded([s.Volume(), *s.Center().toTuple()]) for s in solids)


def step():
    path = OUT / "HajiVILI-H1-R3.step"
    assert MARK.encode() in path.read_bytes()[:200]
    parts = groups(path)
    print("XCAF", len(parts), "manifest", len(info["parts"]), flush=True)
    assert (
        set(parts)
        == set(info["parts"])
        == {f.stem for f in (OUT / "step").glob("*.step")}
    )
    count = 0
    for k, shape in parts.items():
        sub = OUT / "step" / (k + ".step")
        assert MARK.encode() in sub.read_bytes()[:200]
        actual = cq.importers.importStep(str(sub)).solids().vals()
        expected = shape.Solids()
        count += len(actual)
        assert len(actual) == len(expected) == info["parts"][k]["solids"], k
        assert all(
            s.isValid() and s.Volume() > 0 and all(f.Closed() for f in s.Shells())
            for s in actual + expected
        ), k
        assert np.allclose(
            features(actual), features(expected), atol=0.0001, rtol=1e-7
        ), k
        assert (
            abs(sum(q.Volume() for q in expected) - info["parts"][k]["volume"]) < 0.001
        ), k
    print("STEP validated", len(parts), count, flush=True)
    prior = HERE.parent / "round2.2/results/HajiVILI-H1.step"
    assert sha(prior) == info["base"]
    original = cq.importers.importStep(str(prior)).solids().vals()
    assert len(original) == 481 and all(k.isValid() for k in original)
    base = Counter(features(original))
    new = Counter(
        features([q for k in info["poses"]["poses"] for q in parts[k].Solids()])
    )
    missing = new - base
    assert sum(missing.values()) == 2, missing
    for j in ["J-L", "J-R"]:
        assert sum(1 for f in features(parts[j].Solids()) if f in missing) == 1
    print(
        "baseline:",
        sum(new.values()) - 2,
        "matched, two J provisional hole patterns",
        flush=True,
    )
    return parts, dict(
        step_solids=count,
        subassemblies=len(parts),
        original=481,
        electronics_matches=sum(new.values()) - 2,
    )


def edge(u, v):
    a, b = sorted((rounded(u), rounded(v)))
    assert a != b, (u, v)
    return ("L", a, b)


def circle(pt, r):
    return ("C", rounded(pt), round(r, 5))


def profile(name, part):
    row = wood[name]
    u, v, z = row["origin"]
    w, h, t = row["size"]
    i, j, k = {"XY": (0, 1, 2), "XZ": (0, 2, 1), "YZ": (1, 2, 0)}[row["plane"]]

    def flat(p):
        x, y = p[i] - u, p[j] - v
        return (w - x if "u" in row["flip"] else x, y if "v" in row["flip"] else h - y)

    face = min(part.Faces(), key=lambda f: f.Center().toTuple()[k])
    assert (
        abs(face.Area() - row["area"]) < 1e-5
        and abs(part.Volume() - row["area"] * t) < 1e-5
    ), name
    keys = Counter()
    for e in face.Edges():
        if e.geomType() == "CIRCLE":
            key = circle(flat(e.arcCenter().toTuple()), e.radius())
        else:
            assert e.geomType() == "LINE"
            key = edge(flat(e.startPoint().toTuple()), flat(e.endPoint().toTuple()))
        keys[key] += 1
    return keys


def entities(doc, dx=0, dy=0):
    keys = Counter()

    def move(x):
        return x[0] + dx, x[1] + dy

    for e in doc.modelspace():
        name = e.dxf.layer
        if name.startswith("REF_"):
            continue
        assert name in white
        ty = e.dxftype()
        if ty == "CIRCLE":
            assert name == "CUT_INNER" and e.dxf.radius > 0
            keys[name, circle(move(e.dxf.center), e.dxf.radius)] += 1
        elif ty == "LINE":
            assert name == "MARK_POSITION"
            keys[name, edge(move(e.dxf.start), move(e.dxf.end))] += 1
        else:
            assert (
                name != "MARK_POSITION"
                and ty == "LWPOLYLINE"
                and e.closed
                and not e.has_arc
            )
            pts = [move(q) for q in e.get_points("xy")]
            assert Polygon(pts).is_valid and Polygon(pts).area > 1e-7, (name, pts[:5])
            for u, v in zip(pts, pts[1:] + pts[:1]):
                keys[name, edge(u, v)] += 1
    return keys


def drawings(parts=None):
    names = set(wood) | {k + "-I" for k in ext} | set(nest["sheets"]) | {"N01-I"}
    names.update(["MASTER", "MASTER-I"])
    for src in ["design", "machine"]:
        assert {q.stem for q in (OUT / src).glob("*.dxf")} == names
    rolled = {}
    total = Counter()
    marks = 0
    for k in sorted(names):
        docs = []
        for src in ["design", "machine"]:
            file = OUT / src / (k + ".dxf")
            assert MARK.encode() in file.read_bytes()[:140]
            d = ezdxf.readfile(file)
            assert d.units == 4 and d.dxfversion == "AC1024" and not d.audit().errors
            docs.append(d)
        a, b = docs
        orig = Counter((e.dxf.layer, e.dxftype()) for e in a.modelspace())
        assert (
            orig["REF_DIM", "DIMENSION"] == 2
            and orig["REF_PART_NO", "TEXT"]
            and orig["REF_NOTES", "LWPOLYLINE"]
            and orig["REF_NOTES", "TEXT"]
        )
        assert any(
            k in e.dxf.text
            for e in a.modelspace().query("TEXT")
            if e.dxf.layer == "REF_PART_NO"
        )
        tab = Counter(e.dxf.layer for e in b.modelspace())
        assert set(tab) <= white and tab
        assert not any(l.dxf.name.startswith("REF_") for l in b.layers)
        assert all(e.dxf.layer in white for block in b.blocks for e in block)
        for key in tab:
            assert b.layers.get(key).color == nest["layers"][key]["aci"]
        obj = entities(b)
        assert obj == entities(a), k
        assert (
            max(
                Counter(
                    q for (_, q), count in obj.items() for _ in range(count)
                ).values()
            )
            == 1
        ), ("duplicate", k)
        if k.endswith("-I"):
            assert set(tab) == {"MARK_POSITION"}
        elif k == "MASTER":
            assert tab == Counter(
                CUT_OUTER=136,
                CUT_INNER=68,
                ENGRAVE_ART=157,
                ENGRAVE_LOGO=209,
                MARK_POSITION=376,
            )
        elif k in ext + ["N01"]:
            assert tab["CUT_OUTER"] and tab["ENGRAVE_ART"] and not tab["MARK_POSITION"]
        else:
            assert tab["CUT_OUTER"] and not any(l.startswith("ENGRAVE_") for l in tab)
            if k in wood:
                assert (tab["MARK_POSITION"] > 0) == bool(wood[k]["marks"])
                assert wood[k]["marks"] or wood[k]["plane"] != "XY"
            else:
                assert tab["MARK_POSITION"]
        if k in wood:
            assert tab["CUT_OUTER"] == 1 and tab["CUT_INNER"] == wood[k]["holes"]
            if parts is not None:
                real = profile(k, parts[k])
                drawn = Counter(
                    {key: num for (l, key), num in obj.items() if l.startswith("CUT_")}
                )
                assert real == drawn, (
                    k,
                    (real - drawn).most_common(2),
                    (drawn - real).most_common(2),
                )
        if k.removesuffix("-I") in wood:
            row = wood[k.removesuffix("-I")]
            if "MARK_POSITION" in tab:
                w, h, _ = row["size"]
                planned = Counter()
                for x, y in row["marks"]:
                    if k.endswith("-I"):
                        x = w - x
                    for dx, dy in [(0.36, 0), (0, 0.36)]:
                        planned[
                            "MARK_POSITION",
                            edge((x - dx, h - y - dy), (x + dx, h - y + dy)),
                        ] += 1
                assert planned == Counter(
                    {key: v for key, v in obj.items() if key[0] == "MARK_POSITION"}
                ), k
                marks += len(row["marks"])
            total.update(tab)
        rolled[k] = b
    for sheet, items in [*nest["sheets"].items(), ("N01-I", nest["sheets"]["N01"])]:
        seq = Counter()
        for id, x, y in items:
            w, h, _ = wood[id]["size"]
            if sheet.endswith("-I"):
                id += "-I"
                x = nest["stock"][0] - x - w
            seq.update(entities(rolled[id], x, nest["stock"][1] - y - h))
        assert seq == entities(rolled[sheet]), sheet
    master = read("master.json")
    W, H = master["size"]
    items = master["items"]
    assert Counter(a["id"] for a in items) == Counter(wood.keys())
    assert (
        len(items) == 136
        and abs(sum(b["area"] for b in wood.values()) - master["net"]) < 1e-6
    )
    assert W * H == master["area"] and master["area"] < master["baseline"]
    with (OUT / "master.csv").open(encoding="utf-8-sig") as stream:
        table = list(csv.reader(stream))[1:]
    assert len(items) == len(table)
    from shapely import affinity as aff
    from shapely.geometry import Point, box
    from itertools import combinations

    shapes = []
    for row, a in zip(table, items):
        k = a["id"]
        assert row[:3] == [k, wood[k]["group"], "1"] and row[-1] == MARK
        assert np.allclose(
            list(map(float, row[3:7])), [a["x"], a["y"], *wood[k]["size"][:2]]
        )
        assert row[7] == a["flip"] == wood[k]["flip"] and (row[8] == "MASTER-I") == (
            k in ext
        )
        h = wood[k]["size"][1]
        outer = None
        for e in rolled[k].modelspace():
            if not e.dxf.layer.startswith("CUT_"):
                continue
            poly = (
                Point(e.dxf.center.x, e.dxf.center.y).buffer(e.dxf.radius, quad_segs=96)
                if e.dxftype() == "CIRCLE"
                else Polygon(e.get_points("xy"))
            )
            if e.dxf.layer == "CUT_OUTER":
                outer = poly
        assert outer is not None
        poly = outer
        for e in rolled[k].modelspace():
            if e.dxf.layer == "CUT_INNER":
                hole = (
                    Point(e.dxf.center.x, e.dxf.center.y).buffer(
                        e.dxf.radius, quad_segs=96
                    )
                    if e.dxftype() == "CIRCLE"
                    else Polygon(e.get_points("xy"))
                )
                assert poly.contains(hole)
                poly = poly.difference(hole)
        sheet_shape = aff.translate(poly, a["x"], H - a["y"] - h)
        margin = master["margin"] - 1e-6
        assert box(margin, margin, W - margin, H - margin).covers(sheet_shape)
        shapes.append((k, sheet_shape))
    closest = min((u.distance(v), i, j) for (i, u), (j, v) in combinations(shapes, 2))
    assert (
        closest[0] >= master["gap"] - 1e-6
        and abs(closest[0] - master["minimum"][0]) < 1e-6
    )
    for suffix in ["", "-I"]:
        seq = Counter()
        ids = set()
        for row, a in zip(table, items):
            k = a["id"]
            if suffix and k not in ext:
                continue
            name = k + suffix
            ids.add(name)
            x = a["x"]
            w, h, _ = wood[k]["size"]
            if suffix:
                x = W - x - w
                assert abs(a["inside_x"] - x) < 1e-6 and np.allclose(
                    [float(row[9]), float(row[10])], [x, a["y"]]
                )
            seq.update(entities(rolled[name], x, H - a["y"] - h))
        assert seq == entities(rolled["MASTER" + suffix])
        original = ezdxf.readfile(OUT / "design" / ("MASTER" + suffix + ".dxf"))
        labels = Counter(
            e.dxf.text
            for e in original.modelspace().query("TEXT")
            if e.dxf.layer == "REF_PART_NO" and e.dxf.text in ids
        )
        assert labels == Counter(ids)
    print(
        "MASTER", W, H, "gap", closest, "local mirror + 136 placements OK", flush=True
    )
    rows = list(csv.reader((OUT / "parts.csv").open(encoding="utf-8-sig")))[1:]
    assert Counter(r[0] for r in rows) == Counter(wood.keys())
    for r in rows:
        assert (
            r[4] == "1"
            and r[-1] == MARK
            and r[-2] == r[0] + ".step"
            and np.allclose(list(map(float, r[5:8])), wood[r[0]]["size"])
        )
    print("DXF", len(names), "pairs,", dict(total), "marks", marks, flush=True)
    return dict(
        dxf_pairs=len(names), entity_count=total, internal_marks=marks, wood=len(rows)
    )


def extras(stats):
    from pypdf import PdfReader
    from xml.etree import ElementTree as ET
    from PIL import Image
    from io import BytesIO
    import cairosvg

    inputs = read("inputs.json")
    for filename, digest in inputs["source_sha256"].items():
        assert sha(HERE.parents[2] / filename) == digest
    construction = read("construction.json")
    assert construction["plan_sha256"] == sha(
        HERE.parents[2] / "docs/r3-construction-plan.md"
    )
    assert construction["bom_sha256"] == sha(HERE.parents[2] / "hardware/bom.json")
    assert (
        sum(construction["installed"].values()) == 16
        and construction["installed"]["P01"] == 0
    )
    assert (
        construction["fasteners"] == info["fasteners"] and len(info["fasteners"]) == 14
    )
    assert (
        len(info["pads"]) == construction["pads"] == 41
        and len(info["paths"]) == construction["paths"] == 21
    )
    assert all(q["target"] != "F02" for q in info["pads"])
    assert construction["approval"] is None and inputs["parameters"]["release"] is None
    assert set(construction["groups"]) == set(info["poses"]["poses"])
    assert Counter(k[0] for k in wood) == construction["wood_families"]
    probes = read("interfaces.json")["pads"]
    assert {q["id"] for q in probes} == {q["id"] for q in info["pads"]}
    assert all(q["front"] and q["back"] and q["ratio"] >= 0.975 - 1e-6 for q in probes)
    for filename in ("section61.png", "frame61.png"):
        with Image.open(OUT / "preview" / filename) as img:
            assert img.info["Status"] == MARK
            img.verify()
    print(
        "BOM, construction plan, 14 service joints and 41 double-sided pad contacts OK",
        flush=True,
    )
    result = {}
    for name, (pages, w, h) in {
        "atlas": (14, 420, 297),
        "parts": (len(wood) + 6, 297, 210),
        "nest": (5, 460, 350),
        "MASTER": (2, 841, 594),
        "frame61": (1, 420, 240),
        "r3-construction-plan": (12, 210, 297),
    }.items():
        pdf = PdfReader(OUT / (name + ".pdf"))
        assert len(pdf.pages) == pages
        result[name] = pages
        labels = []
        for page in pdf.pages:
            assert np.allclose(
                [float(page.mediabox.width), float(page.mediabox.height)],
                np.array([w, h]) * 72 / 25.4,
            )
            content = page.extract_text()
            assert MARK in content
            assert not any(old in content for old in ("教师", "老师"))
            labels.append(content.split()[0])
            if name == "MASTER":
                assert set(
                    wood if len(labels) == 1 else [i + "-I" for i in ext]
                ) <= set(content.split())
            if name == "r3-construction-plan":
                assert "创作者" in content
        if name == "parts":
            assert set(labels) == set(wood) | {k + "-I" for k in ext}
    for stem in ["MASTER", "MASTER-I"]:
        with Image.open(OUT / "preview" / (stem + ".png")) as im:
            assert im.width > 5000 and im.height > 3500 and im.info["Status"] == MARK
            im.verify()
    print("PDF:", result, flush=True)
    metrics = {}
    for k in ext:
        file = OUT / "svg" / (k + ".svg")
        svg = ET.parse(file).getroot()
        assert MARK in svg.find("{*}title").text and not svg.findall(".//{*}text")
        w, h, _ = wood[k]["size"]
        assert np.allclose(
            [float(svg.attrib[tag][:-2]) for tag in ("width", "height")], [w, h]
        )
        edges = Counter()
        for group in svg.findall("{*}g"):
            name = group.get("id")
            assert (
                name in ("ENGRAVE_ART", "ENGRAVE_LOGO")
                and group.get("fill-rule") == "evenodd"
            )
            for path in group:
                assert path.tag.endswith("path")
                for ring in path.attrib["d"].split("Z")[:-1]:
                    coords = [
                        tuple(map(float, pt.split())) for pt in ring[1:].split("L")
                    ]
                    assert Polygon(coords).is_valid
                    for u, v in zip(coords, coords[1:] + coords[:1]):
                        edges[name, edge((u[0], h - u[1]), (v[0], h - v[1]))] += 1
        drawing = entities(ezdxf.readfile(OUT / "machine" / (k + ".dxf")))
        dx = Counter(
            {key: cnt for key, cnt in drawing.items() if key[0].startswith("ENGRAVE_")}
        )

        # SVG 小数舍入只影响最末位；核对重复数和每条线两端。
        def ends(obj):
            return sorted(
                (layer, *u, *v)
                for (layer, (kind, u, v)), n in obj.items()
                for _ in range(n)
            )

        lhs, rhs = ends(edges), ends(dx)
        assert len(lhs) == len(rhs)
        if lhs != rhs:
            from scipy.spatial import cKDTree

            for layer in {row[0] for row in lhs}:
                x, y = [
                    np.asarray([r[1:] for r in rows if r[0] == layer])
                    for rows in (lhs, rhs)
                ]
                d, i = cKDTree(x).query(y)
                assert max(d) < 0.00004 and len(set(i)) == len(x) == len(y)
        metrics[k] = len(lhs)
        if k in ["F01", "F02"]:
            ref = (
                HERE.parent
                / "round2.2.2/results"
                / ("front-C.svg" if k == "F01" else "back.svg")
            )

            def alpha(path):
                return np.asarray(
                    Image.open(
                        BytesIO(
                            cairosvg.svg2png(
                                bytestring=path.read_bytes(),
                                output_width=2200,
                                output_height=1180,
                            )
                        )
                    ).convert("RGBA")
                )[:, :, 3].astype(float)

            # 路径并集令抗锯齿边缘略有差异，统计等效面积。
            diff = np.abs(alpha(ref) - alpha(file)).sum() / 25500
            print(k, "equivalent opacity difference mm2", diff, flush=True)
            assert diff < 2
    assert not list(OUT.rglob("*.dwg"))
    assert set(read("render.json")["views"]) == {
        p.name for p in (OUT / "preview").glob("*.jpg")
    }
    assert read("render.json")["assembly"] == sha(OUT / "HajiVILI-H1-R3.step")
    for img in (OUT / "preview").glob("*.jpg"):
        with Image.open(img) as im:
            im.verify()
    report = read("validation.json")
    assert not report["counts"].get("clash") and len(report["connected"]) == 14
    assert all(hit[3] for hit in report["intersections"])
    assert all(
        not q["sweep_hits"] and not q["tool"] for q in read("service.json")["steps"]
    )
    assert len(read("harness.json")["segments"]) == len(info["paths"])
    assert all(q["tube"] > 0 for q in read("harness.json")["segments"])
    reg = read("registration.json")
    assert all(q["mate"] for q in reg["probes"])
    assert len(reg["probes"]) == read("sight.json")["marks"] == stats["internal_marks"]
    assert not read("sight.json")["visible"]
    assert all(
        v["edge"] >= inputs["parameters"]["scenario"]["art_edge"]
        for v in read("engraving.json")["metrics"].values()
    )
    assert all(q["gap"] > 0 for q in read("motion.json")["guard"].values())
    assert all(q["engagement"] > 0 for q in info["fasteners"])
    assert all(
        b["split_or_vanish"] is None or b["split_or_vanish"] > 0.12
        for b in read("fit.json")["web"]
    )
    print("SVG", metrics, "interfaces / visibility / assembly / layers OK", flush=True)
    return dict(pages=result, svg_edges=metrics)


def archive(record):
    path = OUT / "sha256.json"
    entries = {
        str(p.relative_to(OUT)): sha(p)
        for p in sorted(OUT.rglob("*"))
        if p.is_file() and p != path
    }
    if record:
        path.write_text(json.dumps(dict(status=MARK, sha256=entries), indent=2) + "\n")
    else:
        assert read("sha256.json")["sha256"] == entries
    print("Archive", len(entries), "verified", MARK, flush=True)


if __name__ == "__main__":
    if "--draw" in sys.argv:
        drawings()
    else:
        parts, stats = step()
        stats.update(drawings(parts))
        stats.update(extras(stats))
        record = "--record" in sys.argv
        data = dict(status=MARK, **stats)
        if record:
            (OUT / "crosscheck.json").write_text(json.dumps(data, indent=2) + "\n")
        else:
            assert read("crosscheck.json") == data
        archive(record)
