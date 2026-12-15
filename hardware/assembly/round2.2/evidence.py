"""T47 · C14 不变量、STEP、曲线、图形和装配交叉校验。NOT FOR FABRICATION。"""

import json
from xml.etree import ElementTree as ET
import numpy as np
import shapely as sh
from unit import (
    FINAL as p,
    BASE,
    CASES,
    BX,
    BY,
    MARK,
    OUT,
    OLD,
    PRODUCT,
    c,
    a,
    dump,
    sha,
)
from graphics import front, back, side, caps, contour, PITCH


def read(file):
    return json.loads((OUT / file).read_text())


def disk(x, y, r):
    return sh.Point(x, y).buffer(r, quad_segs=128)


def approx(ps):
    # 自由曲线只出现在原标志。仅量距时每段用 64 小段，CAD 中仍是三次曲线。
    points = []
    for pt in ps:
        if len(pt) == 2:
            points.append(pt)
        else:
            a, b, c, d = np.array([points[-1], pt[:2], pt[2:4], pt[4:6]])
            for t in np.arange(1, 65) / 64:
                points.append(
                    (1 - t) ** 3 * a
                    + 3 * t * (1 - t) ** 2 * b
                    + 3 * t * t * (1 - t) * c
                    + t**3 * d
                )
    return sh.Polygon(points)


def layer(group):
    result = []
    for paths, _ in group:
        geom = sh.GeometryCollection()
        for pts in paths:
            geom = sh.symmetric_difference(geom, approx(pts))
        result.append(geom)
    return sh.union_all(result)


def artcheck():
    screens = sh.box(p.mid - 42.36, p.h / 2 - 28.44, p.mid + 42.36, p.h / 2 + 28.44)
    bores = dict(
        display=screens,
        buttons=sh.union_all([disk(x, y, 6.55) for x, y in p.targets().values()]),
        sticks=sh.union_all(
            [disk(p.poses()[k].x, p.poses()[k].y, p.hole) for k in ("J-L", "J-R")]
        ),
        lights=sh.union_all([disk(x, y, 4.45) for x, y in a.led_xy(p)]),
        sound=sh.union_all([disk(x, y, 0.82) for x, y in a.sound_xy(p)]),
    )
    screw = sh.union_all(
        [disk(x, y, 1.5) for x in (BX, p.w - BX) for y in (BY, p.h - BY)]
    )
    skin = sh.Polygon(contour(0, 0, p.w, p.h, p.corner, p.n, 256))
    ports = c.d.group(p.chassis())["M"]["Normal"][:3]
    windows = sh.union_all(
        [sh.box(lo[0] - 1, lo[2] - 1, hi[0] + 1, hi[2] + 1) for lo, hi in ports]
    )
    assert len(sh.get_parts(windows)) == 2
    checks = {}
    for g in [
        *(front(s) for s in "ABC"),
        back(),
        *(side(n) for n in ("top", "bottom", "left", "right")),
        caps(),
    ]:
        assert (OUT / (g.name + ".svg")).read_text() == g.svg()
        shapes = {key: layer(group) for key, group in g.layers.items()}
        union = sh.union_all(list(shapes.values()))
        gaps = {}
        fullname = g.name
        if fullname.startswith("front") or fullname == "back":
            assert skin.contains(union)
            gaps["outside"] = union.distance(skin.boundary)
            for k, b in (
                bores if fullname.startswith("front") else dict(screw=screw)
            ).items():
                gaps[k] = union.distance(b)
            for key in (
                "inlay",
                "perimeter",
                *(["screen", "screen-keyline"] if fullname != "back" else []),
            ):
                assert (
                    shapes[key].geom_type == "Polygon"
                    and len(shapes[key].interiors) == 1
                )
            gaps["rim_lines"] = shapes["inlay"].distance(shapes["perimeter"])
            gaps["text_to_frame"] = shapes["wordmark"].distance(
                shapes["nameplate" if fullname != "back" else "rules"]
            )
            if fullname.startswith("front"):
                gaps["screen_lines"] = shapes["screen-keyline"].distance(
                    shapes["screen"]
                )
                gaps["logo_header"] = shapes["clover"].distance(shapes["header"])
                gaps["name_to_ground"] = shapes["nameplate"].distance(shapes["ground"])
        elif fullname == "caps":
            tops = sh.union_all([disk(x, y, 5.65) for x, y in p.targets().values()])
            assert tops.contains(union)
            gaps["cap_edge"] = union.distance(tops.boundary)
        else:
            assert sh.box(0, 2, g.w, p.t - 2).covers(union)
            gaps["seam"] = min(union.bounds[1] - 2, p.t - 2 - union.bounds[3])
            if fullname == "bottom":
                gaps["ports"] = union.distance(windows)
                assert [label for _, label in g.layers["ports"]] == [
                    "DC",
                    "MICRO",
                    "USB-C",
                ]
        assert min(gaps.values()) > 0.1, (fullname, gaps)
        row = dict(
            marks_mm2=union.area, area_pct=union.area * 100 / (g.w * g.h), gap_mm=gaps
        )
        if "clover" in shapes:
            ink = shapes["clover"]
            row["logo_bounds"] = ink.bounds
            row["outline_mm2"] = ink.convex_hull.area
            row["vein_void_mm2"] = [
                sum(
                    sh.Polygon(loop).area
                    for face in sh.get_parts(ink.buffer(t))
                    for loop in face.interiors
                )
                for t in (0, 0.08, 0.16)
            ]
        checks[fullname] = row
        print(
            fullname,
            round(row["area_pct"], 3),
            {k: round(v, 4) for k, v in gaps.items()},
            flush=True,
        )
    for path in OUT.glob("*.svg"):
        root = ET.parse(path).getroot()
        assert MARK in root.find("{*}title").text and not root.findall(".//{*}text")
        assert not set(el.tag.split("}")[-1] for el in root.iter()) - {
            "svg",
            "title",
            "desc",
            "g",
            "path",
        }

    def labels(path):
        return [
            el.get("aria-label")
            for el in ET.parse(OUT / path).getroot().findall(".//{*}path")
        ]

    names = [
        PRODUCT,
        "HajiVILI_official",
        "Yolsoh & Jutzly",
        "https://github.com/YupenBob/hajivili",
    ]
    assert all(labels("back.svg").count(n) == 1 for n in names)
    assert all(labels("front-" + s + ".svg").count(PRODUCT) == 1 for s in "ABC")
    for s in "ABC":
        g = front(s)
        assert (
            set(g.layers) - set(front("A").layers)
            == dict(A=set(), B={"flank"}, C={"flank", "controls"})[s]
        )
        assert all(g.layers[k] == v for k, v in front("A").layers.items())
    # 一格正负形同样缩窄。仅作图形敏感性预算。
    checks["scenarios"] = [
        dict(
            one_side=q,
            pixel=PITCH - 2 * q,
            block_dot_gap=2 * PITCH - 2 * q,
            wordmark=0.815 - 2 * q,
            repo=0.412 - 2 * q,
            edge_secondary=0.32 - 2 * q,
            ports=0.35 - 2 * q,
        )
        for q in [0, 0.08, 0.12, 0.16]
    ]
    return checks


def mechanical():
    original = json.loads((OLD / "results/C14-audit.json").read_text())
    assert (
        sha(OLD / "results/C14.step")
        == original["step_sha256"]
        == "c707d8fcd4dde8cef1a83553b443cac158d51da10545a7d75e30c516f5376003"
    )
    m = read("mesh.json")["models"]
    rows = []
    for key in [BASE, *CASES.values(), p]:
        root = OLD / "results" if key is BASE else OUT
        file = root / (key.code + ".step")
        check = json.loads((root / (key.code + "-audit.json")).read_text())
        assert (
            check["step_sha256"] == sha(file) == m[key.code]["step"]
            and MARK in file.read_text()[:300]
        )
        assert (
            check["assembly"]["poses"] == original["assembly"]["poses"]
            and check["paths"] == original["paths"]
        )
        assert (
            check["reachability"] == original["reachability"]
            and check["parts"] == original["parts"]
        )
        assert (
            check["J_face"] == original["J_face"]
            and check["section_proof"] == original["section_proof"]
        )
        assert (
            check["counts"]["clash"] == 0
            and check["raw_counts"]["clash"] == check["counts"]["refined"] == 6
        )
        assert (
            len(check["assembly"]["poses"]) == 15
            and not check["assembly"]["plan"]["battery"]
        )
        for rec in check["maintenance"]:
            assert not rec["withdrawal"]["hits"]
        for f, v in m[key.code]["projection"].items():
            assert sha(OUT / f) == v
        solids = a.cq.importers.importStep(str(file)).solids().vals()
        assert len(solids) == check["step_solids"] == 481 and all(
            s.isValid() for s in solids
        )
        # 从回读 STEP 独立比较体积与重心多重集，检查外廓相关以外是否还有改动。
        from collections import Counter

        stats = Counter(
            tuple(round(a, 3) for a in [s.Volume(), *s.Center().toTuple()])
            for s in solids
        )
        if key is BASE:
            ref = stats
        changed = sum((stats - ref).values())
        assert changed == (0 if key is BASE else 11), changed
        s = check["minimum_mm"]
        margin = min(
            s[tag][0]
            for tag in ("module", "motion", "skin", "mounts", "routes", "antenna")
        )
        rows.append(
            dict(
                name=key.code,
                changed_count=changed,
                outer_min=margin,
                skin=s["skin"],
                passes_nominal_2=margin >= 2,
                maintenance=[
                    dict(
                        group=q["group"],
                        withdrawal=len(q["withdrawal"]["hits"]),
                        in_place=sum(len(k["hits"]) for k in q["in_place"].values()),
                    )
                    for q in check["maintenance"]
                ],
            )
        )
        print(key.code, "STEP OK", changed, margin, flush=True)
    assert (
        len(read("corners.json")["local"]) == 273
        and len(read("pillar.json")["fine"]) == 25
    )
    for fn, data in [("engraving.step", "base"), ("option-C.step", "add_to_B")]:
        obj = read("layers.json")[data]
        assert sha(OUT / fn) == obj["sha256"]
        shape = a.cq.importers.importStep(str(OUT / fn)).val()
        assert not shape.Solids() and len(shape.Edges()) == obj["reimport"]["edges"]
    return rows


if __name__ == "__main__":
    art = artcheck()
    data = mechanical()
    dump(
        "validation.json",
        art=art,
        mechanical=data,
        measured_strength=None,
        measured_engraving=None,
    )
