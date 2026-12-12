"""T44 • 评审图册、基线差值和轴截面。NOT FOR FABRICATION。"""

from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
V = HERE.parent / "round2" / "results"
MARK = "NOT FOR FABRICATION"


def load(f):
    return json.loads(f.read_text())


def diagram():
    j = load(OUT / "sections.json")
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="850" viewBox="0 0 1600 850">',
        '<rect width="1600" height="850" fill="#f6f5f0"/>',
        '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#243c45">',
    ]

    def txt(x, y, s, size=21, c="#243c45", b=450):
        items.append(
            f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{b}">{s}</text>'
        )

    def line(x, y, X, Y, c="#cfcec6", d=1):
        items.append(f'<path d="M{x} {y}L{X} {Y}" stroke="{c}" stroke-width="{d}"/>')

    def block(r, R, z, Z, c):
        items.append(
            f'<rect x="{X(r)}" y="{Y(z)}" width="{X(R) - X(r)}" height="{Y(Z) - Y(z)}" fill="{c}"/>'
        )

    def X(r):
        return 84 + 50 * r

    def Y(z):
        return 280 + 81 * z

    txt(70, 54, "T44    /    C14      +      J-L    ·    J-R", 21, "#ad4c27", 700)
    txt(70, 113, "摇杆窗口   /   全方位偏转叠加下压", 39, b=700)
    txt(1235, 92, MARK, 22, "#ad4c27", 700)
    txt(
        70,
        169,
        "右半截面     ·     横轴 R 为距轴心半径，纵轴 Z 由正面向内。单位 mm，纵向放大。",
        22,
    )
    for z in [-0.5, 0, 1, 2, 3.3, 4]:
        line(X(0), Y(z), X(18), Y(z))
        txt(28, Y(z) + 7, str(z), 17)
    for r in range(0, 19, 2):
        line(X(r), Y(-0.5), X(r), Y(4))
        txt(X(r) - 8, Y(4) + 31, str(r), 17)
    txt(1000, 635, "R", 19)
    txt(30, 213, "Z", 19)
    block(14.25, 18, 0, 2, "#e5b97b")
    block(13.4, 14.1, 1, 2, "#463b36")
    block(13.6, 16.6, 2, 3.3, "#463b36")
    txt(831, 352, "面板", 22, b=600)
    txt(797, 499, "可换圈", 19, "#ffffff")
    for kind, i, color in [
        ("still", 0, "#826e57"),
        ("full", 0, "#147774"),
        ("full", 1, "#3769b3"),
        ("full", 2, "#bd4623"),
    ]:
        pts = []
        for sample in j["sections"]:
            z = sample["z"]
            r = sample[kind][i]
            if z >= -0.5 and r is not None:
                pts.append(f"{X(r):.2f},{Y(z):.2f}")
        items.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="4"/>'
        )
    for i, (name, c) in enumerate(
        [
            ("回中裙锥", "#826e57"),
            ("裙边扫掠", "#147774"),
            ("杆体扫掠", "#3769b3"),
            ("帽体扫掠", "#bd4623"),
        ]
    ):
        x = 85 + i * 222
        line(x, 697, x + 35, 697, c, 5)
        txt(x + 46, 705, name)
    txt(1065, 238, "连续带最小径向余量", 26, b=700)
    for i, h in enumerate(("位置", "名义", "轴偏 ±0.5")):
        txt(1065 + i * 150, 296, h, 20, "#647579")
    for i, title in enumerate(["面板", "窄口", "背肩"]):
        y = 360 + i * 63
        line(1065, y - 38, 1530, y - 38)
        txt(1065, y, title, 23)
        for k, key in enumerate(["nominal", "axial_guard"]):
            txt(
                1215 + k * 150,
                y,
                f"{j['design'][key][i]['clearance']:.3f}",
                25,
                "#147774",
                700,
            )
    txt(1065, 557, "正视单边未遮宽度上界", 25, b=700)
    for i, row in enumerate((j["radial_view"][0], j["radial_view"][-1])):
        txt(
            1065,
            611 + i * 52,
            f"{row['deg']}°      {row['V']:.2f}  →  {row['lip']:.2f} mm",
            24,
        )
    line(70, 746, 1530, 746)
    txt(
        70,
        799,
        "J 板底 Z = 17.3，枢轴按板前 13，偏转 0–35°，下压 0–1.5。曲线按 0.05 取样，判定用连续区间极值。实物待核。",
        21,
    )
    items.append("</g></svg>")
    (OUT / "section.svg").write_text("\n".join(items) + "\n")


def summary():
    records = []
    for code in ["V", "C14", "C15", "C12", "S14"]:
        base = V if code == "V" else OUT
        data = load(base / (code + "-audit.json"))
        p = data["assembly"]["plan"]
        s = data["stats"]
        gap = min(
            data["minimum_mm"][k][0] for k in ("module", "mounts", "skin", "routes")
        )
        records.append(
            dict(
                code=code,
                size=[p[k] for k in ("w", "h", "t")],
                volume_cm3=s["volume_cm3"],
                active_pct=s["active_pct"],
                radius=p["radius"],
                pitch=p["radius"] * 2**0.5,
                edge_gap=p["radius"] * 2**0.5 - 11.3,
                neutral_gap=5.1 if code == "V" else p["lip"] - 12.9,
                gap=gap,
                meets_nominal_screen=gap >= 2,
                withdrawal_booleans=sum(
                    step["withdrawal"]["booleans"] for step in data["maintenance"]
                ),
                in_place_hits=sum(
                    len(r["hits"])
                    for step in data["maintenance"]
                    for r in step["in_place"].values()
                ),
                sha256=data["step_sha256"],
            )
        )
    for x in records:
        x["volume_reduction_pct"] = 100 * (
            1 - x["volume_cm3"] / records[0]["volume_cm3"]
        )
        x["gain_pp"] = x["active_pct"] - records[0]["active_pct"]
        x["pareto_3"] = not any(
            y["volume_cm3"] <= x["volume_cm3"]
            and y["radius"] <= x["radius"]
            and y["gap"] >= x["gap"]
            and y != x
            for y in records
        )
    (OUT / "comparison.json").write_text(
        json.dumps(
            dict(disclaimer=MARK, units="mm", candidates=records),
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    return records


def review():
    svg = {s: (OUT / f"C14-{s}.svg").read_text() for s in "ABC"}
    rows = []
    for d in summary():
        code = d["code"]
        root = "../../round2/results/" if code == "V" else ""
        size = " × ".join(map(str, d["size"]))
        cells = [
            f'<a href="{root}{code}.step">{code} ↗</a>',
            size,
            f"{d['volume_cm3']:.1f}",
            f"{d['active_pct']:.2f}%",
            d["radius"],
            f"{d['edge_gap']:.2f}",
            f'<a href="{root}{code}-audit.json">{d["gap"]:.3f}</a>',
        ]
        rows.append("<tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr>")
    page = (
        (HERE / "index.template.html")
        .read_text()
        .replace("@@ART@@", json.dumps(svg, ensure_ascii=False))
    )
    (OUT / "index.html").write_text(page.replace("@@TABLE@@", "\n".join(rows)))
    print("review", MARK)


if __name__ == "__main__":
    diagram()
    review()
