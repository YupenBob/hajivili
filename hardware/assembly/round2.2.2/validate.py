"""T57 · 实际 SVG、STEP 分组、透明留白和名义尺度。NOT FOR FABRICATION。"""

from xml.etree import ElementTree as ET
import re
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
import shapely as sh
from shapely.affinity import scale as reflect
from original import OUT, BEFORE, old, locked, record
from star import (
    D,
    SOURCE,
    TAG,
    LABEL,
    X,
    Y,
    BACK_Y,
    WIDTH,
    BACK_WIDTH,
    rings,
    panels,
    palette,
)
from inspect_layers import svg_loops, shapes
import cad_reader


def cad_delta(group, loops, side):
    """两条新徽记环与侧线均为线段，按两端点做一对一双向匹配。"""

    def point(p):
        u, v = p
        return (u, v, 0) if side == "front" else (old.p.w - u, v, old.p.t)

    ref = np.array(
        [
            [point(p), point(q)]
            for ring in loops
            for p, q in zip(ring, ring[1:] + ring[:1])
        ]
    )
    edges = group.Edges()
    assert len(edges) == len(ref) and all(e.geomType() == "LINE" for e in edges)
    got = np.array([[e.startPoint().toTuple(), e.endPoint().toTuple()] for e in edges])

    def costs(g):
        return np.abs(ref[:, None] - g[None]).max(axis=(2, 3))

    dist = np.minimum(costs(got), costs(got[:, ::-1]))
    delta = float(dist[linear_sum_assignment(dist)].max())
    assert delta < 1e-7
    return delta


def features(side, drawing, cad):
    front = side == "front"
    file = OUT / (drawing.name + ".svg")
    prev = BEFORE / file.name
    assert file.read_text() == drawing.svg()
    xml = ET.parse(file).getroot()
    assert xml.get("width") == "220mm" and xml.get("height") == "118mm"

    def layers(root):
        return {g.get("id"): g for g in root.findall("{*}g")}

    old_groups = layers(ET.parse(prev).getroot())
    groups = layers(xml)
    kept = set(old_groups) - set(palette.LOGOS)
    assert kept | {TAG} == set(groups)
    if front:
        kept.remove("header")
    for key in kept:
        assert ET.tostring(groups[key]) == ET.tostring(old_groups[key]), key
    if not front:
        for tag, value in zip(
            ("wordmark", "team", "credit", "repository"),
            (
                "HajiVILI-H1",
                "HajiVILI_official",
                "Yulsoh & Jutzly",
                "https://github.com/YupenBob/hajivili",
            ),
        ):
            assert groups[tag].find("{*}path").get("aria-label") == value
    path = groups[TAG].find("{*}path")
    alone = ET.parse(OUT / (LABEL + ("" if front else "-back") + ".svg")).getroot()
    for node in (path, alone.find("{*}path")):
        assert (
            node.get("d") == D
            and node.get("fill-rule") == "evenodd"
            and node.get("fill").upper() == "#542B19"
            and node.get("stroke") is None
        )
    x, y, k = map(
        float,
        re.fullmatch(
            r"translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+)\)", path.get("transform")
        ).groups(),
    )
    assert x == 110 and y == (Y if front else BACK_Y)
    width = WIDTH if front else BACK_WIDTH
    assert k == width / 30 and (width == 11.5 if front else 20 <= width <= 22)
    assert (
        alone.get("width") == f"{width:g}mm" and alone.get("height") == f"{24 * k:g}mm"
    )
    outline, hole = rings(path.get("d"), x, y, k)
    outer = sh.Polygon(outline)
    opening = sh.Polygon(hole)
    assert outer.contains(opening)
    mark = outer.difference(opening)
    assert mark.is_valid and len(mark.interiors) == 1
    for u, v in [(-1, 1), (1, -1)]:
        assert reflect(mark, u, v, origin=(x, y)).symmetric_difference(mark).area < 1e-9
    changed = {TAG: cad_delta(cad[side + "-" + TAG], [outline, hole], side)}
    other = shapes(drawing)
    assert other.pop(TAG).symmetric_difference(mark).area < 1e-9
    clearances = {name: outer.distance(g) for name, g in other.items()}
    nearest = min(clearances, key=clearances.get)
    # 按规范逐边扩张外接框，连同四角一起查验净空。
    l, t, r, b = outer.bounds
    pad = width / 4
    safe = sh.box(l - pad, t - pad, r + pad, b + pad)
    assert all(safe.disjoint(g) for g in other.values())
    assert math.isclose(r - l, width) and math.isclose(b - t, 0.8 * width)
    pillar = math.dist(outline[0], outline[1])
    throat = outer.boundary.distance(opening.boundary)
    notch = math.dist(outline[2], outline[3])
    diag = math.dist(hole[0], hole[2])
    across = opening.minimum_clearance
    flats = math.dist(hole[0], hole[1])
    assert np.allclose(
        [pillar, notch, diag, across, throat],
        [6 * k, 4 * k, 8 * k, flats, 6 * k / math.sqrt(2)],
    )
    extra = {}
    if front:
        rules = list(svg_loops(groups["header"]))
        changed["header"] = cad_delta(cad["front-header"], rules, side)
        strokes = [sh.Polygon(ring) for ring in rules]
        line_gap = strokes[0].distance(strokes[1])
        weights = [g.bounds[3] - g.bounds[1] for g in strokes]
        assert np.allclose(weights, [0.43, 0.30, 0.43, 0.30]) and math.isclose(
            line_gap, 1.50
        )
        assert all(math.isclose(g.bounds[2] - g.bounds[0], 10.25) for g in strokes)
        assert (
            reflect(other["header"], -1, 1, origin=(X, Y))
            .symmetric_difference(other["header"])
            .area
            < 1e-10
        )
        extra = dict(
            line_gap=line_gap,
            line_widths=weights[:2],
            line_length=strokes[0].bounds[2] - strokes[0].bounds[0],
            distance_to_led=min(
                other["header"].distance(sh.Point(i, j)) - 4.45
                for i, j in old.unit.a.led_xy(old.p)
            ),
            distance_to_sound_marks=other["header"].distance(other["sound"]),
        )
    else:
        trial = []
        for w in (20, 21, 22):
            silhouette = reflect(outer, w / width, w / width, origin=(x, y))
            trial.append(
                dict(
                    width=w,
                    ink_area=mark.area * (w / width) ** 2,
                    gap_to_word=silhouette.distance(other["wordmark"]),
                    required_clearance=w / 4,
                )
            )
        extra = dict(options=trial)
    raster = []
    for px in (4, 8, 16):
        a = old.geometry.alpha(file, drawing, scale=px)
        i, j = int(y * px), int(x * px)
        assert a[i, j] == 0 and a[i, int((x + width * 0.4) * px)] == 255
        row = a[i, int((x - width / 4) * px) : int((x + width / 4) * px)]
        raster.append(
            dict(
                pixels_per_mm=px,
                clear_pixels_center_row=int(np.sum(row == 0)),
                center_alpha=int(a[i, j]),
            )
        )
    sensitivity = [
        dict(
            offset=d,
            diamond_flats_after_spread=flats - 2 * d,
            bridge_after_erosion=throat - 2 * d,
            **(
                {
                    "fine_rule_after_erosion": min(weights) - 2 * d,
                    "gap_after_spread": line_gap - 2 * d,
                }
                if front
                else {}
            ),
        )
        for d in (0, 0.08, 0.12, 0.16)
    ]
    print(
        side,
        "width / height / ink area / hole / stem / bridge / notch / nearest",
        width,
        b - t,
        mark.area,
        diag,
        pillar,
        throat,
        notch,
        nearest,
        clearances[nearest],
        flush=True,
    )
    return dict(
        center=[x, y],
        width=width,
        height=b - t,
        ink_area=mark.area,
        diamond_area=opening.area,
        diamond_diagonal=diag,
        diamond_flats=flats,
        stem=pillar,
        bridge=throat,
        notch=notch,
        nearest=nearest,
        gap=clearances[nearest],
        required_clearance=pad,
        unchanged_svg=sorted(kept),
        cad_max_abs_delta=changed,
        alpha=raster,
        sensitivity=sensitivity,
        **extra,
    )


def verify():
    locked()
    cad = cad_reader.check()
    sources = panels()
    results = {side: features(side, sources[side], cad) for side in ("front", "back")}
    rec = old.read(OUT / "layers.json")
    assert old.sha(SOURCE) == rec["brand_sha256"]
    assert rec["mechanical_sha256"] == old.read(OUT / "structure.json")["sha256"]
    assert rec["scheme"] == "C" and rec["depth"] is None
    assert rec["layers"]["front-controls"]["closed"] == 18
    assert rec["layers"]["front-flank"]["closed"] == 6
    assert rec["layers"]["front-flank"]["labels"] == ["star", "glint"] * 2
    record(
        "validation.json",
        **results,
        unchanged_cad_groups=len(rec["unchanged_groups"]),
        unchanged_cad_edges=sum(
            len(cad[key].Edges()) for key in rec["unchanged_groups"]
        ),
        cad=rec["reimport"],
        measured=None,
    )
    print("STEP/SVG, geometry, text, symmetry, quiet zones and central transparency OK")


if __name__ == "__main__":
    verify()
