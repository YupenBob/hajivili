"""D60–62 • 由同一 Markdown 和 CAD 生成 A4 工序卡及剖面、装配批注。"""

from core import ROOT, OUT, read, dump, sha, t
from assembly61 import Project
from interfaces61 import evaluate
from sheets61 import Book, GREEN, INK, MUTE, RED, PALE, COPPER, runs
from poster61 import render
from reportlab.pdfbase import pdfmetrics
from PIL import Image
from collections import Counter
from shapely.geometry import box, Point
from pathlib import Path
import re, csv
import pypdfium2 as pdfium

SOURCE = ROOT / "docs/r3-construction-plan.md"
preview = OUT / "preview"


def detail(m):
    atlas = pdfium.PdfDocument(OUT / "atlas.pdf")
    render(atlas[3], preview / "section61.png", 2.5)
    b = Book("frame61", 420, 240)
    b.start("合框与背钉    /    按正面投影核位", "D60", "mm   /   示意图，坐标见清单")
    s = 1.30
    x, y = 27, 48
    b.shape(m.boards["F01"].region, x, y, s, fill="#F6F0E7", color=MUTE)
    for name in ["CA01", "CB01", "CC01", "CD01"]:
        q = m.boards[name]
        b.shape(q.region, x, y, s, fill="#B1DCD1", color=GREEN)
    for name in ["S01", "S02", "S03", "S04"]:
        q = m.boards[name]
        sh = (
            box(q.u, q.z, q.u + q.w, q.z + t)
            if q.plane == "XZ"
            else box(q.z, q.u, q.z + t, q.u + q.w)
        )
        b.shape(sh, x, y, s, fill=COPPER, color=None)
    b.txt(x + 110 * s, y - 6, "01    S01    顶", 4, GREEN, True, "c")
    b.txt(x + 110 * s, y + 118 * s + 10, "02    S02    底侧阶梯窗", 4, GREEN, True, "c")
    for X, name in [(x - 7, "S03"), (x + 220 * s + 7, "S04")]:
        b.txt(X, y + 59 * s, name, 3.2, GREEN, True, "c")
    for step, id in enumerate(["HBA", "HBC", "HBB", "HBD"], 1):
        h = next(a for a in m.hardware if a["id"] == id)
        u, v = h["xy"]
        v0 = 1 if v < 59 else -1
        b.shape(Point(u, v).buffer(h["head_d"] / 2), x, y, s, fill=RED, color=None)
        px, py = x + u * s, y + v * s
        b.line(px, py, px, py - 17 * v0, RED)
        b.txt(px, py - 19 * v0 + 1.3, f"{step}  {id}", 3.8, RED, True, "c")
        b.txt(
            px + (13 if u < 110 else -13),
            py + 6 * v0 + 1.3,
            "C" + id[-1],
            3.6,
            GREEN,
            True,
            "c",
        )
    b.txt(x + 110 * s, y + 57 * s, "F01   /   屏幕基准窗", 5.0, INK, True, "c")
    b.txt(x + 110 * s, y + 65 * s, "F02 背视左右相反", 3.7, MUTE, False, "c")
    b.notes(
        333,
        48,
        72,
        [
            ("01   干装", ["CA–CD 先与顶底板对位。", "按图核角序和接合面。"]),
            ("02   闭合", ["S03 左、S04 右。", "核对角线和四角共面。"]),
            ("03   固定", ["木靠模、木压板与配重。", "木接合优先乳胶 / PVA。"]),
            (
                "04   试盖",
                ["红点为背钉轴线。", "按 1、2、3、4 对角复核。", "F02 全面禁胶。"],
            ),
        ],
    )
    b.end()
    b.save()
    path = OUT / "frame61.pdf"
    pdf = pdfium.PdfDocument(path)
    render(pdf[0], preview / "frame61.png", 2.5)


def width(s, sz=1, bold=False):
    return sum(pdfmetrics.stringWidth(p, f, sz) for f, p in runs(s, bold))


def wrap(text, sz, maxw):
    rows = []
    line = ""
    for token in re.findall(r"[a-zA-Z0-9_.+%/-]+|.", text):
        if width(line + token, sz) > maxw and line:
            if token in "。），、。！：；。》" and len(line) > 1:
                rows.append(line[:-1])
                line = line[-1:] + token
            else:
                rows.append(line)
                line = token.lstrip()
        else:
            line += token
    if line:
        rows.append(line)
    return rows


def blocks(text):
    result = []
    for raw in text.strip().split("\n\n"):
        if raw.startswith("!["):
            name, path = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", raw).groups()
            result.append(("fig", (name, preview / Path(path).name)))
        elif raw.startswith("|"):
            table = [
                [q.strip() for q in line.strip("|").split("|")]
                for line in raw.splitlines()
            ]
            result.append(("table", [table[0], *table[2:]]))
        elif raw.startswith("### "):
            result.append(("h", raw[4:]))
        elif raw.startswith("- [ ] "):
            result.extend(("test", line[6:]) for line in raw.splitlines())
        else:
            result.append(("p", raw.replace("\n", " ")))
    return result


def card(b, seq, idx, z, paint):
    Y = 31
    for mode, val in seq:
        if mode == "h":
            if paint:
                b.rect(14, Y, 1.3, 6, GREEN)
                b.txt(18, Y + 4.8, val, 4.65 * z, GREEN, True, limit=174)
            Y += 10 * z
        elif mode in ["p", "test"]:
            tick = mode == "test"
            size = 3.62 * z
            if paint and tick:
                b.pdf.setLineWidth(0.27)
                from reportlab.lib.colors import HexColor

                b.pdf.setStrokeColor(HexColor(GREEN))
                b.pdf.rect(14, 297 - Y - 4, 3.3, 3.3, fill=0, stroke=1)
            for line in wrap(val, size, 174 if tick else 181):
                if paint:
                    b.txt(21 if tick else 14, Y + 3.6 * z, line, size, INK)
                Y += 5.75 * z
            Y += 3.15 * z
        elif mode == "fig":
            label, file = val
            with Image.open(file) as img:
                w, h = img.size
            k = min(181 / w, (98 if idx in [3, 5] else 88) / h) * min(1, z)
            u, v = k * w, k * h
            if paint:
                b.pdf.drawImage(str(file), (210 - u) / 2, 297 - Y - v, u, v)
                b.txt(105, Y + v + 5, label, 3.15, MUTE, False, "c", limit=181)
            Y += v + 10
        elif mode == "table":
            count = len(val[0])
            widths = {2: [91, 91], 3: [36, 56, 90], 4: [48, 43, 50, 41]}[count]
            if idx in (7, 10):
                widths = [30, 66, 86]
            if idx == 9:
                widths = [32, 89, 61]
            if idx == 11:
                widths = [50, 93, 39]
            size = 3.25 * z
            for j, row in enumerate(val):
                assert len(row) == count
                cells = [wrap(cell, size, w - 5) for w, cell in zip(widths, row)]
                dy = max(len(lines) for lines in cells) * 5.0 * z + 4.2 * z
                if paint:
                    b.rect(
                        14, Y, 182, dy, (INK if not j else PALE if j % 2 else "#F4F6F6")
                    )
                    X = 14
                    for w, lines in zip(widths, cells):
                        for l, p in enumerate(lines):
                            b.txt(
                                X + 2.3,
                                Y + 5.7 * z + 5.0 * l * z,
                                p,
                                size,
                                "#FFFFFF" if not j else INK,
                                not j,
                                limit=w - 4.4,
                            )
                        X += w
                Y += dy + 0.35
            Y += 4 * z
    return Y


def plan():
    doc = SOURCE.read_text()
    chapters = re.split("^## ", doc, flags=re.M)[1:]
    assert len(chapters) == 12
    b = Book("r3-construction-plan", 210, 297)
    for n, ch in enumerate(chapters, 1):
        title, body = ch.split("\n", 1)
        assert title.startswith("%02d" % n)
        b.start(title, "施工方案", "T61    /    mm")
        seq = blocks(body)
        z = 1.07
        while card(b, seq, n, z, False) > 266:
            z -= 0.01
        assert z > 0.80, (n, z)
        y = card(b, seq, n, z, True)
        print("page", n, round(z, 3), round(y, 2), flush=True)
        b.line(14, 269, 196, 269, MUTE, 0.15)
        b.txt(
            14,
            276,
            "创作者复核    /    HajiVILI   ·   HajiVILI_official   ·   Yulsoh & Jutzly",
            2.9,
            GREEN,
            True,
        )
        b.txt(196, 276, "记录号  ______________________", 3, MUTE, False, "r")
        b.end()
    b.save()


def records(m):
    bom = read(ROOT / "hardware/bom.json")
    expected = {a["id"]: a["installed"] for a in bom["items"]}
    assert expected == dict(M01=1, M02=1, J=2, K=8, L01=1, A01=1, D01=1, E01=1, P01=0)
    assert sum(expected.values()) == bom["installed_component_count"] == 16
    assert {q["id"]: q["spare"] for q in bom["items"] if q["spare"]} == {"E01": 1}
    a = read(OUT / "assembly.json")
    ps = a["poses"]["poses"]
    actual = Counter(q["model"] for q in ps.values())
    assert actual.pop("M01_M02") == 1
    actual.update(["M01", "M02"])
    assert actual == Counter(expected)
    groups = Counter(q["id"][:1] for q in a["wood"])
    assert groups == Counter(F=2, S=4, C=72, K=22, J=20, M=5, E=2, D=2, A=4, L=3)
    with (OUT / "parts.csv").open(encoding="utf-8-sig") as fp:
        parts = list(csv.reader(fp))[1:]
    assert {q[0] for q in parts} == set(m.boards)
    for row in parts:
        b = m.boards[row[0]]
        assert (b.name, b.group, b.plane, b.flip) == (row[1], row[2], row[9], row[13])
        assert abs(b.area - float(row[8])) < 0.000001 and row[4] == "1"
    assert len(a["fasteners"]) == 14 and len(a["pads"]) == 41 and len(a["paths"]) == 21
    assert a["fasteners"] == m.hardware
    assert all(q["target"] != "F02" for q in a["pads"])
    assert Counter(q["length"] for q in m.hardware) == Counter({9: 4, 7: 2, 5: 8})
    handout = SOURCE.read_text()
    mm = read(OUT / "master.json")
    assert " × ".join(map(str, mm["size"])) in handout
    for metric in ["baseline", "area", "reduction", "unused"]:
        assert f"{mm[metric] / 1e6:.6f}" in handout
    dump(
        "construction.json",
        plan_sha256=sha(SOURCE),
        bom_sha256=sha(ROOT / "hardware/bom.json"),
        installed=expected,
        spare={"E01": 1},
        wood_families=groups,
        fasteners=m.hardware,
        groups=list(ps),
        pads=41,
        paths=21,
        approval=None,
        approved_torque=None,
        adhesive_open_time=None,
        cure_time=None,
        actual_stock=None,
    )


if __name__ == "__main__":
    m = Project()
    records(m)
    evaluate(m)
    detail(m)
    plan()
