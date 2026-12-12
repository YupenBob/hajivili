"""D59 • 同面交错套排。仅读零件定义，保留板向。NOT FOR FABRICATION。"""

from core import S, OUT, MARK, read, dump
from assembly61 import Project, COVER
from drawings import frame, doc, LAYERS, label, save
from art61 import face_geometry
from shapely import affinity as aff
from shapely.geometry import box, Polygon
from itertools import combinations
import math, csv


def cells(m):
    # 相反外角互嵌。CA11 和 CC08 是内标换面例外，交换同截面的配对伙伴。
    # CB07/CD07 的面向不配对，取 F01 显示窗的余料，保留其余内孔不套件。
    units = []
    for b in m.boards.values():
        if not b.id.startswith("C"):
            units.append((b.w, b.h, [(b.id, 0.0, 0.0)]))
    gap = S["gap"]
    delta = math.ceil((gap + S["lap_gap"] + 2 * S["ply"]) * 10) / 10
    for a, c in [("CA", "CC"), ("CB", "CD")]:
        for i in range(1, 19):
            if a == "CB" and i == 7:
                continue
            j = {8: 11, 11: 8}.get(i, i) if a == "CA" else i
            l, r = m.boards[a + f"{i:02}"], m.boards[c + f"{j:02}"]
            assert l.flip == r.flip
            if (a == "CA") == (l.flip == "u"):
                l, r = r, l
            units.append((r.w + delta, r.h, [(l.id, 0.0, 0.0), (r.id, delta, 0.0)]))
    return units, delta


def pack(units, limit, swap, rank):
    # MaxRects 空闲矩形，每件仅向右和向下外扩一个间距。微米取整向外。
    gap = S["gap"]
    free = [(0, 0, limit * 1000, 1000000)]
    result = []
    for w, h, block in units:
        dw, dh = [
            math.ceil((v + gap) * 1000 - 1.0e-8) for v in ((h, w) if swap else (w, h))
        ]
        cand = [
            (x, y, r - x - dw, b - y - dh)
            for x, y, r, b in free
            if x + dw <= r and y + dh <= b
        ]
        if not cand:
            return
        if rank == 0:
            x, y, _, _ = min(cand, key=lambda p: (p[1], p[0]))
        else:
            x, y, _, _ = min(cand, key=lambda p: (min(p[2:]), p[1], p[0]))
        X, Y = x + dw, y + dh
        u, v = (y, x) if swap else (x, y)
        for k, dx, dy in block:
            result.append((k, u / 1000 + dx, v / 1000 + dy))
        rest = []
        edges = set()
        for i, j, r, b in free:
            if x >= r or y >= b or X <= i or Y <= j:
                rest.append((i, j, r, b))
                continue
            if i < x:
                edges.add((i, j, x, b))
            if X < r:
                edges.add((X, j, r, b))
            if j < y:
                edges.add((i, j, r, y))
            if Y < b:
                edges.add((i, Y, r, b))
        for f in sorted(edges):
            i, j, r, b = f
            if r - i < 7000 or b - j < 7000:
                continue
            if not any(a <= i and c <= j and R >= r and B >= b for a, c, R, B in rest):
                rest.append(f)
        free = rest
    return result


def solve(m):
    units, delta = cells(m)
    boards = m.boards
    g, e = S["gap"], S["margin"]
    trials = []
    for order, key in enumerate(
        [
            lambda v: max(v[:2]),
            lambda v: v[0] * v[1],
            lambda v: v[1],
            lambda v: sum(v[:2]),
        ]
    ):
        seq = sorted(units, key=key, reverse=True)
        for swap in [False, True]:
            for rank in [0, 1]:
                for limit in range(300, 516, 4):
                    attempt = pack(seq, limit, swap, rank)
                    if not attempt:
                        continue
                    w, h = [
                        math.ceil(
                            max(z[axis] + getattr(boards[z[0]], name) for z in attempt)
                            + e * 2
                            - 1e-7
                        )
                        for axis, name in [(1, "w"), (2, "h")]
                    ]
                    if w < h or w > 530 or h > 465:
                        continue
                    trials.append((w * h, w, h, order, swap, rank, limit, attempt))
    area, W, H, order, swap, rank, limit, attempt = min(trials)
    placed = {k: (round(x + e, 6), round(y + e, 6)) for k, x, y in attempt}
    x, y = placed["F01"]
    window = max(
        [Polygon(z) for z in face_geometry(boards["F01"]).interiors],
        key=lambda q: q.area,
    )
    cx, cy = window.centroid.coords[0]
    for s, k in [(-1, "CB07"), (1, "CD07")]:
        q = boards[k]
        placed[k] = (
            round(x + cx + s * (q.w + g) / 2 - q.w / 2, 6),
            round(y + cy - q.h / 2, 6),
        )
    assert set(placed) == set(boards)
    shapes = {
        k: aff.translate(face_geometry(boards[k]), x, y) for k, (x, y) in placed.items()
    }
    framebox = box(e - 1e-7, e - 1e-7, W - e + 1e-7, H - e + 1e-7)
    assert all(framebox.covers(b) for b in shapes.values())
    low = min((shapes[i].distance(shapes[j]), i, j) for i, j in combinations(boards, 2))
    assert low[0] >= g - 1e-6, low
    net = sum(b.area for b in boards.values())
    old = math.prod(S["sheet"]) * 4
    print("MASTER", W, H, area, round(net / area, 5), low, len(trials), flush=True)
    rows = []
    for id in sorted(boards):
        b = boards[id]
        x, y = placed[id]
        if id.startswith("C"):
            sx, sy = {"A": (1, 1), "B": (-1, 1), "C": (-1, -1), "D": (1, -1)}[id[1]]
            if b.flip == "u":
                sx = -sx
            anchor = [
                x + (10 if sx > 0 else b.w - 10),
                y + (8.75 if sy > 0 else b.h - 8.75),
            ]
        elif id == "F02":
            anchor = [x + 60, y + 26]
        elif id in ("S01", "S02"):
            anchor = [x + 22, y + 13]
        elif id == "F01":
            anchor = [x + 110, y + 22]
        else:
            anchor = [x + b.w / 2, y + b.h / 2]
        rows.append(
            dict(
                id=id,
                group=b.group,
                x=x,
                y=y,
                w=b.w,
                h=b.h,
                label=anchor,
                inside_x=W - x - b.w if id in COVER else None,
                flip=b.flip,
                qty=1,
            )
        )
    dump(
        "master.json",
        size=[W, H],
        stock_measured=None,
        kerf_measured=None,
        compensation=0,
        margin=e,
        gap=g,
        minimum=low,
        origin="局部矩形左上，向右下，MASTER-I 按局部宽左右翻",
        net=net,
        baseline=old,
        baseline_unused=old - net,
        area=area,
        unused=area - net,
        reduction=old - area,
        interlock=delta,
        search=dict(
            attempts=4 * 2 * 2 * 54,
            accepted=len(trials),
            order=order,
            swap=swap,
            rank=rank,
            limit=limit,
        ),
        items=rows,
    )
    with (OUT / "master.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.writer(fp, lineterminator="\n")
        wr.writerow(
            [
                "件号",
                "组",
                "数量",
                "U",
                "V",
                "宽",
                "高",
                "单件翻轴",
                "内面图",
                "翻面U",
                "翻面V",
                "状态",
            ]
        )
        for a in rows:
            rev = a["inside_x"] is not None
            wr.writerow(
                [
                    a["id"],
                    a["group"],
                    1,
                    a["x"],
                    a["y"],
                    round(a["w"], 6),
                    round(a["h"], 6),
                    a["flip"],
                    "MASTER-I" if rev else "",
                    round(a["inside_x"], 6) if rev else "",
                    a["y"] if rev else "",
                    MARK,
                ]
            )
    return read(OUT / "master.json")


def dxf(m, d):
    W, H = d["size"]
    for rev in (False, True):
        name = "MASTER-I" if rev else "MASTER"
        drawing = doc(LAYERS)
        bounds = frame(
            drawing,
            name,
            W,
            H,
            rev,
            "INSIDE ONLY / FLIP U / SIX MATES"
            if rev
            else "136 PCS x 1   /   SEE MASTER-I   /   LOCAL BLANK",
        )
        ms = drawing.modelspace()
        ms.add_lwpolyline(
            [(0, 0), (W, 0), (W, H), (0, H)],
            close=True,
            dxfattribs={"layer": "REF_NOTES"},
        )
        for item in d["items"]:
            k = item["id"]
            if rev and k not in COVER:
                continue
            b = m.boards[k]
            x = item["x"]
            y = H - item["y"] - b.h
            # 单件图使用同一变换。原图件号落在各自区域，机器图仅复制白名单。
            import ezdxf
            from ezdxf.enums import TextEntityAlignment

            file = OUT / "machine" / (k + ("-I" if rev else "") + ".dxf")
            X = W - x - b.w if rev else x
            if rev:
                for e in ezdxf.readfile(OUT / "machine" / (k + ".dxf")).modelspace():
                    if e.dxf.layer.startswith("CUT_"):
                        q = e.copy()
                        if q.dxftype() == "CIRCLE":
                            q.dxf.center = (
                                X + b.w - q.dxf.center.x,
                                y + q.dxf.center.y,
                            )
                        else:
                            q.set_points(
                                [(X + b.w - u, y + v) for u, v in q.get_points("xy")]
                            )
                        q.dxf.layer = "REF_NOTES"
                        ms.add_entity(q)
            for o in ezdxf.readfile(file).modelspace():
                q = o.copy()
                q.translate(X, y, 0)
                ms.add_entity(q)
            lx, ly = item["label"]
            s = min(2.2, max(0.8, b.w / (len(k) * 0.85)), b.h * 0.72)
            ms.add_text(
                k + ("-I" if rev else ""),
                dxfattribs={"layer": "REF_PART_NO", "height": s},
            ).set_placement(
                (W - lx if rev else lx, H - ly), align=TextEntityAlignment.MIDDLE_CENTER
            )
        label(
            ms,
            "REF_NOTES",
            f"LOCAL {W} x {H} / EDGE {d['margin']:g} / GAP {d['gap']:g} / KERF TBD / "
            + ("NO CUT OR ART" if rev else "CB07 + CD07 IN F01 WINDOW"),
            0,
            -6,
            2.1,
        )
        save(drawing, name, bounds)


if __name__ == "__main__":
    m = Project()
    d = solve(m)
    dxf(m, d)
