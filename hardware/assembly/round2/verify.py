"""对已归档结果独立验收，标准库即可。T37 · NOT FOR FABRICATION。"""

import hashlib
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from review import CODES, MARK, OUT, summary


def read(name):
    result = json.loads((OUT / name).read_text())
    assert result["disclaimer"] == MARK
    return result


def verify(code):
    data = read(f"{code}-audit.json")
    plan = data["assembly"]["plan"]
    poses = data["assembly"]["poses"]
    targets = data["assembly"]["targets"]
    colors = data["assembly"]["colors"]
    assert Counter(k["model"] for k in poses.values()) == Counter(
        J=2, K=8, D01=1, E01=1, L01=1, A01=1, M01_M02=1, P01=int(code == "P")
    )
    assert plan["battery"] == (code == "P")
    # 独立从装配变换反算帽心。偏心仅适用于 G1 当前版本，更新模型时必须重新核对。
    for group in (["Up", "Right", "Down", "Left"], list("XABY")):
        up, right, down, left = [targets[name] for name in group]
        x, y = up[0], right[1]
        assert down[0] == x and left[1] == y
        assert all(
            math.isclose(r, plan["radius"])
            for r in (y - up[1], right[0] - x, down[1] - y, x - left[0])
        )
        j = poses["J-L" if group[0] == "Up" else "J-R"]
        assert j["x"] == x
        assert j["y"] < up[1] if group[0] == "Up" else j["y"] > down[1]
        for k in group:
            q = poses[k]
            rad = math.radians(q["angle"])
            assert (
                math.dist(
                    [q["x"] - 1.5 * math.cos(rad), q["y"] - 1.5 * math.sin(rad)],
                    targets[k],
                )
                < 1e-6
            )
    assert [colors[k] for k in "XABY"] == ["#ffbe19", "#ea4335", "#2473df", "#22ac68"]
    assert all(colors[k] == "#252839" for k in ["Up", "Right", "Down", "Left"])
    assert poses["D01"]["x"] == plan["w"] / 2 and poses["D01"]["y"] == plan["h"] / 2
    assert poses["L01"]["x"] < plan["w"] / 2 < poses["A01"]["x"]
    counts = data["counts"]
    assert not counts.get("clash") and not data["external_below_2"]
    assert counts["common"] == counts["false_positive"] + len(data["intersections"])
    assert len(data["reachability"]) == 14 + int(plan["battery"])
    assert all(
        not q.get("opening", q.get("withdrawal"))["hits"] for q in data["maintenance"]
    )
    assert len(data["AA_scan"]) >= 9
    assert (
        data["stats"]["measured_mass"] is None and data["stats"]["measured_cg"] is None
    )
    step = (OUT / f"{code}.step").read_bytes()
    assert hashlib.sha256(step).hexdigest() == data["step_sha256"]
    assert MARK.encode() in step[:256] and step.strip().endswith(b"END-ISO-10303-21;")
    assert data["step_solids"] == sum(
        n
        for role, n in data["parts"].items()
        if role not in ("Service", "Normal", "Mount", "Motion")
    )
    art = ET.parse(OUT / f"{code}-art.svg").getroot()
    assert MARK in art[0].text
    groups = {g.attrib.get("id") for g in art if g.tag.endswith("}g")}
    assert groups == {
        "strip",
        "bezel",
        "spark",
        "horizon",
        "reserved",
        "corners",
        "inside",
        "legend",
    }
    for mode in ("hero", "front", "back", "side", "inside", "open", "explode"):
        pic = (OUT / "preview" / f"{code}-{mode}.png").read_bytes()
        assert pic.startswith(b"\x89PNG") and len(pic) > 60000
    print(
        code,
        data["step_solids"],
        "STEP solids,",
        counts["common"],
        "Common, 7 views, SVG, topology OK",
    )


if __name__ == "__main__":
    print(MARK)
    for code in CODES:
        verify(code)
    s = summary()
    assert read("comparison.json")["metrics"] == s
    assert json.dumps(s, ensure_ascii=False) in (OUT / "index.html").read_text()
    assert [k for k, r in s.items() if r["feasible"] and not r["dominated_by"]] == list(
        "UVW"
    )
    search = read("search.json")
    for name, row in search["samples"].items():
        p = read(name + "-audit.json")["assembly"]["plan"]
        assert [90, False, p["mx"], p["tail"], p["mz"]] in row["board"]["retained"]
        assert any(
            t["radius"] == p["radius"] and p["rot"] in t["retained"]
            for t in row["keys"]
        )
    assert all(v["volume_mm3"] > 0 for v in search["witnesses"].values())
    root = Path(__file__).parent
    assert not any(
        p.suffix.lower() in {".dxf", ".dwg", ".gcode", ".nc"} for p in root.rglob("*")
    )
    print("T37 archive OK")
