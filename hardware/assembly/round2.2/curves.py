"""T47 · HajiVILI-H1 · 空间曲线分层，零厚度，NOT FOR FABRICATION。"""

from unit import FINAL as p, OUT, a, MARK, PRODUCT, dump, sha
from graphics import drawings, front, BANDS, CHOICE

cq = a.cq


def point(name, u, v):
    return cq.Vector(
        *{
            "front": (u, v, 0),
            "back": (p.w - u, v, p.t),
            "top": (u, 0, p.t - v),
            "bottom": (u, p.h, v),
            "left": (0, u, v),
            "right": (p.w, p.h - u, v),
            "caps": (u, v, -2.5),
        }[name]
    )


def loop(name, ps):
    start = at = point(name, *ps[0])
    edges = []
    for pair in ps[1:] + [ps[0]]:
        pts = [point(name, u, v) for u, v in zip(pair[0::2], pair[1::2])]
        if len(pts) > 1:
            edges.append(cq.Edge.makeBezier([at, *pts]))
        elif (pts[-1] - at).Length > 1.0e-7:
            edges.append(cq.Edge.makeLine(at, *pts))
        at = pts[-1]
    return cq.Wire.assembleEdges(edges)


def trim():
    # 四侧共用真实机壳同一条闭合外轮廓，绝不把投影图当展开图。
    for v, t in BANDS:
        for z in (v, v + t):
            s = a.contour(p, 0, z, z + 0.01)
            yield min(s.Faces(), key=lambda f: f.Center().z).outerWire()


def export(overlay=False):
    part = "option-C" if overlay else "engraving"
    ass = cq.Assembly(name=f"{PRODUCT}-{part} {MARK}")
    meta = {}

    def add(key, wires, labels=()):
        assert all(w.IsClosed() and w.isValid() for w in wires), key
        shape = cq.Compound.makeCompound(wires)
        color = (
            cq.Color(1, 0.96, 0.86)
            if key.startswith("caps")
            else cq.Color(0.33, 0.17, 0.098)
        )
        ass.add(shape, name=key, color=color)
        edges = shape.Edges()
        meta[key] = dict(
            labels=labels,
            closed=len(wires),
            edges=len(edges),
            length=sum(e.Length() for e in edges),
        )

    panels = {"front": front("C")} if overlay else drawings()
    for name, d in panels.items():
        assert (OUT / (d.name + ".svg")).read_text() == d.svg()
        for key, groups in d.layers.items():
            if key == "edge" or (overlay and key != "controls"):
                continue
            add(
                name + "-" + key,
                [loop(name, pts) for paths, _ in groups for pts in paths],
                [label for paths, label in groups if label],
            )
    if not overlay:
        add("sides-edge", list(trim()))
    path = OUT / (part + ".step")
    ass.export(str(path), write_pcurves=False)
    src = path.read_text().replace(
        "HEADER;", f"HEADER;\n/* {MARK} - display curves only - mm */"
    )
    path.write_text("\n".join(s.rstrip() for s in src.splitlines()) + "\n")
    shape = cq.importers.importStep(str(path)).val()
    count = sum(row["edges"] for row in meta.values())
    assert not shape.Solids() and len(shape.Edges()) == count, (
        len(shape.Edges()),
        count,
    )
    err = abs(
        sum(e.Length() for e in shape.Edges())
        - sum(row["length"] for row in meta.values())
    )
    assert err < 0.001 and all(key in src for key in meta), err
    print(path.name, count, "edges, total length error", err, flush=True)
    return dict(
        sha256=sha(path),
        reimport=dict(edges=count, solids=0, length_error=err),
        layers=meta,
    )


if __name__ == "__main__":
    dump("layers.json", choice=CHOICE, depth=None, base=export(), add_to_B=export(True))
