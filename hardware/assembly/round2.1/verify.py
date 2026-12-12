"""T44 • 独立回读、电气件复用、名义姿态与图册一致性 • NOT FOR FABRICATION。"""

from math import isclose, sqrt
from xml.etree import ElementTree as ET
import hashlib, json
from PIL import Image
import cadquery as cq
from gallery import MARK, OUT, V, load
from concept import PLANS
from sections import Travel, radii
import numpy as np


def verify():
    assert all(load(f)["disclaimer"] == MARK for f in OUT.glob("*.json"))
    for row in load(OUT / "comparison.json")["candidates"]:
        code = row["code"]
        root = V if code == "V" else OUT
        path = root / (code + ".step")
        data = load(root / (code + "-audit.json"))
        assert (
            row["sha256"]
            == data["step_sha256"]
            == hashlib.sha256(path.read_bytes()).hexdigest()
        )
        assert MARK.encode() in path.read_bytes()[:500]
        parts = cq.importers.importStep(str(path)).solids().vals()
        assert len(parts) == data["step_solids"] and all(
            x.isValid() and x.Volume() > 0 and all(s.Closed() for s in x.Shells())
            for x in parts
        )
        print("STEP", code, len(parts), row["sha256"], flush=True)
        if code == "V":
            assert (
                row["sha256"]
                == "cf8248e99c031a52f747154c87f5189224122a43dfbacdc238fcacb656fac10a"
            )
            continue
        p = PLANS[code]
        assert data["assembly"] == json.loads(json.dumps(p.export()))
        assert row["size"] == [p.w, p.h, p.t] and p.w < 224 and p.h < 120 and p.t < 42
        assert row["active_pct"] > 17.30 and 12 <= row["radius"] <= 15 and not p.battery
        assert isclose(row["pitch"], sqrt(2) * p.radius)
        assert (
            data["counts"]["clash"] == 0
            and data["raw_counts"]["clash"] == data["counts"]["refined"] == 6
        )
        assert len(data["section_proof"]) == 6
        for rec in data["section_proof"]:
            assert max(rec["volume_mm3"].values()) < 1e-6
        assert all(rec["withdrawal"]["hits"] == [] for rec in data["maintenance"])
        assert len(data["reachability"]) == 14
        assert (
            not data["external_below_2"] if code in ["C14", "C15"] else row["gap"] < 2
        )
        for xy, group in zip(
            p.centers, [["Up", "Right", "Down", "Left"], list("XABY")]
        ):
            arr = np.array([data["assembly"]["targets"][k] for k in group])
            assert np.allclose(
                arr - xy, np.array([[0, -1], [1, 0], [0, 1], [-1, 0]]) * p.radius
            )
        assert [data["assembly"]["colors"][k] for k in "XABY"] == [
            "#ffbe19",
            "#ea4335",
            "#2473df",
            "#22ac68",
        ]
        assert sorted(pose.model for pose in p.poses().values()) == sorted(
            ["K"] * 8 + ["J"] * 2 + ["L01", "A01", "M01_M02", "D01", "E01"]
        )
    search = load(OUT / "search.json")
    assert len(search["search"]) == 20 and all(
        len(x["trials"]) == 5 for x in search["search"]
    )
    assert (
        search["group_checks"]["V_rot_12_0"]["hits"]
        and not search["group_checks"]["C12_0"]["hits"]
    )
    bound = load(OUT / "boundary.json")
    assert isclose(
        bound["assembly"]["plan"]["radius"],
        search["fixed_angle_family"]["C14"]["pcb_gap2"],
    )
    assert not bound["external_below_2"] and bound["minimum_mm"]["module"][0] == 2
    assert not any(x["withdrawal"]["hits"] for x in bound["maintenance"])
    for key in "ABC":
        root = ET.parse(OUT / f"C14-{key}.svg").getroot()
        assert len(root.findall("{*}g")) == 12 and MARK in root.find("{*}title").text
        assert (
            min(load(OUT / "art-check.json")["styles"][key]["sampling_gap"].values())
            > 0.1
        )
    ET.parse(OUT / "section.svg")
    assert MARK in (OUT / "index.html").read_text()
    previews = list((OUT / "preview").glob("*.png"))
    assert len(previews) == 20
    for image in previews:
        with Image.open(image) as im:
            im.verify()
    assert not any(
        f.suffix.lower() in [".dxf", ".dwg", ".gcode", ".nc"] for f in OUT.rglob("*")
    )
    # 独立随机姿态回归。取圆盘内部及轮缘，连续方法本身不使用这些离散点。
    rng = np.random.default_rng(44)
    for i, (a, b, R, S) in enumerate(Travel().segments()):
        n = 50000
        t = rng.uniform(0, 1, n)
        s = a + (b - a) * t - 13
        r = (R + (S - R) * t) * np.where(np.arange(n) % 2, 1, rng.random(n))
        u = r * np.cos(rng.uniform(0, 2 * np.pi, n))
        angle = rng.uniform(0, np.radians(35), n)
        h = s * np.cos(angle) - u * np.sin(angle)
        rho = np.sqrt(np.maximum(0, s * s + r * r - h * h))
        z = 17.3 - 13 - h + rng.uniform(0, 1.5, n)
        for lo, hi in [(0, 2), (1, 2), (2, 3.3)]:
            mask = (z >= lo) & (z <= hi)
            limit = radii(17.3, lo, hi)[i]
            if mask.any():
                assert limit is not None and max(rho[mask]) <= limit + 1e-6
    print(MARK, "5 STEP / 4 candidates / 3 SVG / 20 PNG / 150000 J points OK")


if __name__ == "__main__":
    verify()
