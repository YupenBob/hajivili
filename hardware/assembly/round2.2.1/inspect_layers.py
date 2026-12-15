"""T54 · 以原 C 为基准核对曲线、面积和开孔。近似量距采用 R2.2 同一采样密度。NOT FOR FABRICATION。"""

import re
from xml.etree import ElementTree as ET
import shapely as sh
import numpy as np
from lineage import BASE, OUT, p, MARK, PRODUCT, art, sha, unit, pin, read, dump
from palette import (
    front,
    back,
    panels,
    assets,
    OLD,
    FRONT_SCALE,
    BACK_SCALE,
    TYPE,
    TRACK,
    BACK_TYPE,
)
from unit import BRAND
from emblem import paths
import curves
from evidence import layer, approx, disk


def span(shape):
    x, y, X, Y = shape.bounds
    return X - x, Y - y


def shapes(g):
    return {name: layer(group) for name, group in g.layers.items()}


def composite(d, names):
    return sh.union_all([d[name] for name in names])


def compare(old, new):
    w0, h0 = span(old)
    w1, h1 = span(new)
    return dict(
        before=[w0, h0],
        after=[w1, h1],
        ratio=[w1 / w0, h1 / h0],
        area_mm2=[old.area, new.area],
        reduction_pct=(1 - new.area / old.area) * 100,
    )


def face(which):
    is_front = which == "front"
    prev = OLD[0 if is_front else 1]
    g = front() if is_front else back()
    old = shapes(prev)
    new = shapes(g)
    unchanged = ["perimeter", "inlay"] + (
        [
            "sound",
            "screen",
            "screen-keyline",
            "flank",
            "ground",
            "vegetation",
            "sprites",
            "starlight",
        ]
        if is_front
        else ["team", "credit", "repository"]
    )
    for key in unchanged:
        if is_front or key in ("perimeter", "inlay"):
            assert prev.layers[key] == g.layers[key], key
        else:
            # 逐字同形，只允整行平移
            from shapely.affinity import translate

            assert (
                new[key]
                .symmetric_difference(
                    translate(old[key], yoff=new[key].bounds[1] - old[key].bounds[1])
                )
                .area
                < 1e-7
            )
    logo = composite(new, ["clover-outline", "clover-veins"])
    ref = compare(old["clover"], logo)
    scale = FRONT_SCALE if is_front else BACK_SCALE
    assert max(abs(x - scale) for x in ref["ratio"]) < 1e-7 and 0.6 <= scale <= 0.7
    word = compare(old["wordmark"], new["wordmark"])
    if is_front:
        assert all(0.70 <= r <= 0.80 for r in word["ratio"])
    else:
        assert max(word["ratio"]) < 1
    outer, inner, veins = paths(
        p.mid, p.strip if is_front else 35.6, (16.2 if is_front else 34) * scale
    )
    assert g.layers["clover-outline"][0][0] == [outer, inner]
    assert g.layers["clover-veins"][0][0][0][1:-1] == veins[1:-7]
    footprint, void = approx(outer), approx(inner)
    assert footprint.contains(void)
    ink = logo.area / footprint.area
    assert 0.20 < ink < 0.45
    # 正负形偏差只用于评估清晰度，不代表材料或机具精度。
    at_risk = []
    for d in (0, 0.08, 0.12, 0.16):
        remaining = void.difference(logo.buffer(d))
        at_risk.append(
            dict(
                spread=d,
                negative_area=remaining.area,
                negative_fraction=remaining.area / footprint.area,
                outline_minus_two_sides=footprint.boundary.distance(void.boundary)
                - 2 * d,
                mark_gap_minus_two_sides=(TYPE if is_front else BACK_TYPE)
                * (1 + min(TRACK) / TYPE)
                - 2 * d,
            )
        )
    allink = sh.union_all(list(new.values()))
    original = sh.union_all(list(old.values()))
    skin = sh.Polygon(art.contour(0, 0, p.w, p.h, p.corner, p.n, steps=256))
    assert skin.contains(allink)
    limits = {"edge": allink.distance(skin.boundary)}
    if is_front:
        assert len(g.layers["controls"]) == 18
        assert (
            g.layers["controls"][12] == prev.layers["controls"][12]
            and g.layers["controls"][17] == prev.layers["controls"][17]
        )
        assert all(
            len(group) == 1 and len(group[0]) == 52
            for group, _ in g.layers["controls"][:8]
        )
        assert sum(len(group[0]) == 3 for group, _ in g.layers["controls"]) == 8
        cutouts = dict(
            screen=sh.box(
                p.mid - 42.36, p.h / 2 - 28.44, p.mid + 42.36, p.h / 2 + 28.44
            ),
            keys=sh.union_all([disk(x, y, 6.55) for x, y in p.targets().values()]),
            sticks=sh.union_all(
                [disk(p.poses()[k].x, p.poses()[k].y, p.hole) for k in ("J-L", "J-R")]
            ),
            lights=sh.union_all([disk(x, y, 4.45) for x, y in unit.a.led_xy(p)]),
            speaker=sh.union_all([disk(x, y, 0.82) for x, y in unit.a.sound_xy(p)]),
        )
        limits.update({k: allink.distance(q) for k, q in cutouts.items()})
        limits.update(
            logo_rules=logo.distance(new["header"]),
            text_frame=new["wordmark"].distance(new["nameplate"]),
            sprite_frame=new["sprites"].distance(new["nameplate"]),
            ground_frame=new["ground"].distance(new["nameplate"]),
            screen_frame=new["screen-keyline"].distance(new["nameplate"]),
        )
        brands = ["header", "nameplate", "wordmark"]
        other = dict(
            controls=dict(
                arcs=8,
                points=8,
                centres=2,
                flank_stars=len(g.layers["flank"]),
                old_key_gap=original.distance(cutouts["keys"]),
            ),
            old_plaque_gaps={
                name: old[name].distance(old["nameplate"])
                for name in ("ground", "sprites", "screen-keyline", "wordmark")
            },
            plaque=compare(old["nameplate"], new["nameplate"]),
        )
    else:
        holes = sh.union_all(
            [
                disk(x, y, 1.5)
                for x in (unit.BX, p.w - unit.BX)
                for y in (unit.BY, p.h - unit.BY)
            ]
        )
        limits.update(
            screws=allink.distance(holes),
            text_rules=new["wordmark"].distance(new["rules"]),
            logo_word=logo.distance(new["wordmark"]),
            word_team=new["wordmark"].distance(new["team"]),
            team_credit=new["team"].distance(new["credit"]),
            credit_repo=new["credit"].distance(new["repository"]),
        )
        brands = ["wordmark", "rules", "star", "team", "credit", "repository"]
        other = dict(
            accents=compare(
                composite(old, ["rules", "star"]), composite(new, ["rules", "star"])
            )
        )
    assert min(limits.values()) > 0.25
    branding = compare(
        composite(old, ["clover", *brands]),
        composite(new, ["clover-outline", "clover-veins", *brands]),
    )
    check = dict(
        unchanged_shapes=unchanged,
        logo=ref,
        wordmark=word,
        branding=branding,
        emblem_ink_fraction=ink,
        negative_tests=at_risk,
        limits=limits,
        graphic_centroid_xy=[list(s.centroid.coords[0]) for s in (original, allink)],
        graphic_coverage_pct=[100 * s.area / (p.w * p.h) for s in (original, allink)],
        **other,
    )
    print(
        which,
        "logo / word / branding / ink fraction",
        ref["ratio"],
        word["ratio"],
        branding["reduction_pct"],
        ink,
        flush=True,
    )
    print("gaps", limits, flush=True)
    return check


def svg_loops(group):
    """直接回读本工程写出的绝对 M/L/C/Z，不从内存绘图对象反取坐标。"""
    for path in group.findall("{*}path"):
        d = path.attrib["d"]
        assert d.endswith("Z") and set(re.findall("[a-zA-Z]", d)) <= set("MLCZ")
        for sub in d[:-1].split("Z"):
            assert sub.startswith("M") and sub.count("M") == 1
            loop = []
            for cmd, text in re.findall(r"([MLC])([^MLC]+)", sub):
                points = tuple(map(float, text.split()))
                assert len(points) == (6 if cmd == "C" else 2)
                loop.append(points)
            yield loop


def verify_layers():
    pin()
    rec = read(OUT / "layers.json")
    artlog = read(OUT / "graphics.json")
    assert rec["depth"] is None and rec["scheme"] == artlog["scheme"] == "C"
    for g in assets():
        file = OUT / (g.name + ".svg")
        assert file.read_text() == g.svg()
        assert sha(file) == artlog["drawings"][g.name]["sha256"]
        svg = ET.parse(file).getroot()
        assert MARK in svg.find("{*}title").text
        assert all(
            el.tag.split("}")[-1] in ("svg", "title", "desc", "g", "path")
            for el in svg.iter()
        )
        if g.name in ("top", "bottom", "left", "right", "caps"):
            assert file.read_bytes() == (BASE / file.name).read_bytes()
        if g.name == "back":
            required = [
                PRODUCT,
                "HajiVILI_official",
                "Yolsoh & Jutzly",
                "https://github.com/YupenBob/hajivili",
            ]
            assert required == [
                BRAND["product_name"],
                BRAND["team_identifier"],
                " & ".join(BRAND["designers"]),
                BRAND["repo"],
            ]
            for tag, text in zip(
                ("wordmark", "team", "credit", "repository"), required
            ):
                assert rec["layers"]["back-" + tag]["labels"] == [text]
                assert (
                    svg.find(f'.//{{*}}g[@id="{tag}"]/{{*}}path').get("aria-label")
                    == text
                )
                assert [p.get("aria-label") for p in svg.findall(".//{*}path")].count(
                    text
                ) == 1
        if g.name.startswith(("front", "back", "wordmark")):
            assert (
                svg.find('.//{*}g[@id="wordmark"]/{*}path').get("aria-label")
                == "HajiVILI-H1"
            )
    # 由每条 SVG 源曲线独立重建预期边，以两端和三个内点核对回读 STEP 空间位置，方向可逆。
    from scipy.spatial import cKDTree
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching

    def samples(edges):
        # 沿每条曲线取归一化弧长点，不受参数域、方向、边顺序和小数舍入分界的影响。
        return [
            [edge.positionAt(t).toTuple() for t in (0, 0.25, 0.5, 0.75, 1)]
            for edge in edges
        ]

    expected = []
    tags = set()
    for name, g in panels().items():
        assert sha(OUT / (g.name + ".svg")) == rec["svg"][g.name]
        svg = ET.parse(OUT / (g.name + ".svg"))
        for group in svg.findall("{*}g"):
            k = group.attrib["id"]
            if k == "edge":
                continue
            tag = name + "-" + k
            tags.add(tag)
            edges = [
                edge
                for pts in svg_loops(group)
                for edge in curves.loop(name, pts).Edges()
            ]
            assert len(edges) == rec["layers"][tag]["edges"]
            expected.extend(samples(edges))
    edges = [e for w in curves.trim() for e in w.Edges()]
    expected.extend(samples(edges))
    assert tags | {"sides-edge"} == set(rec["layers"])
    file = OUT / "engraving.step"
    src = file.read_text()
    assert all(tag in src for tag in rec["layers"])
    shape = curves.cq.importers.importStep(str(file)).val()
    assert (
        not shape.Solids()
        and len(shape.Edges()) == len(expected) == rec["reimport"]["edges"]
    )
    assert (
        sha(file) == rec["sha256"]
        and rec["mechanical_sha256"] == read(OUT / "structure.json")["sha256"]
    )
    got = np.array(samples(shape.Edges()))
    ref = np.array(expected).reshape(len(expected), -1)
    target = np.vstack([got, got[:, ::-1]]).reshape(2 * len(expected), -1)
    dist = cKDTree(ref).sparse_distance_matrix(
        cKDTree(target), 0.001, output_type="coo_matrix"
    )
    adj = csr_matrix(
        (np.ones_like(dist.data), (dist.row, dist.col % len(ref))),
        shape=(len(ref), len(ref)),
    )
    pairing = maximum_bipartite_matching(adj, perm_type="column")
    assert np.all(pairing >= 0), ("unmatched", np.sum(pairing < 0))
    err = np.minimum(
        np.max(abs(ref - target[pairing]), axis=1),
        np.max(abs(ref - target[pairing + len(ref)]), axis=1),
    )
    print(
        "CAD edge match", len(pairing), "max coordinate delta mm", err.max(), flush=True
    )
    assert err.max() < 0.0001
    return dict(
        edges=len(expected),
        groups=len(tags) + 1,
        loops=sum(q["closed"] for q in rec["layers"].values()),
        solid_count=0,
        curve_samples_per_edge=5,
        max_coord_delta=err.max(),
    )


if __name__ == "__main__":
    f = face("front")
    b = face("back")
    proof = verify_layers()
    dump("validation.json", front=f, back=b, engraving=proof, measured_detail=None)
