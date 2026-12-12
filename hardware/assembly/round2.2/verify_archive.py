"""T47 · 无需渲染缓存，核对归档源、装配、纹理和离线转台。NOT FOR FABRICATION。"""

import re, json, struct, base64, gzip, sys
import numpy as np
from PIL import Image
from unit import HERE, OUT, OLD, PRE, REF, PRODUCT, MARK, sha, dump
from geometry import alpha
from graphics import drawings, front
from turntable import FILES, PLATES


def read(name):
    return json.loads((OUT / name).read_text())


def verify():
    html = (OUT / "index.html").read_text()
    assert MARK in html and all((OUT / f).is_file() and f in html for f in FILES)
    bundle = gzip.decompress(
        base64.b64decode(re.search('octet-stream">([^<]+)', html)[1])
    )
    n = struct.unpack_from("<i", bundle)[0]
    geom = np.frombuffer(bundle, offset=4, count=n * 12, dtype="<f4").reshape(n, 12)
    model = read("mesh.json")["models"][PRODUCT]
    assert n == 3 * model["faces"] and np.isfinite(geom).all()
    assert set(geom[:, 10]) == set(range(8)) and set(geom[:, 11]) == set(range(1, 7))
    assert np.allclose(geom[:, :3].min(0), [0, 0, -12.2], atol=0.005) and np.allclose(
        geom[:, :3].max(0), [220, 118, 40.5], atol=0.005
    )
    graphics = read("graphics.json")
    assert graphics["logo_sha256"] == sha(REF / "clover-logo.svg")
    for name, entry in graphics["drawings"].items():
        assert sha(OUT / (name + ".svg")) == entry["sha256"]
    assert read("proofs.json")["old_front"] == sha(OLD / "results/C14-A.svg")
    assert read("proofs.json")["scene"] == sha(OUT / "scene.svg")
    ptr = 4 + n * 48
    for g in [*drawings().values(), front("A"), front("C")]:
        fp = OUT / (g.name + ".svg")
        assert g.svg() == fp.read_text()
        w, h = struct.unpack_from("<ii", bundle, ptr)
        ptr += 8
        mask = np.frombuffer(bundle, offset=ptr, count=w * h, dtype=np.uint8).reshape(
            h, w
        )
        assert np.array_equal(mask, alpha(fp, g)), g.name
        ptr += w * h
        print(g.name, "SVG and embedded alpha identical", w, h, flush=True)
    assert ptr == len(bundle)
    assert len(list(PRE.glob("*.jpg"))) == len(PLATES) == 12
    for tag in PLATES:
        path = PRE / (tag + ".jpg")
        with Image.open(path) as im:
            assert im.width > 1600 and im.height > 650 and path.name in html
            im.verify()
    for row in read("validation.json")["mechanical"]:
        assert row["passes_nominal_2"] == (row["name"] in ("C14", PRODUCT))
    for s in read("section-check.json")["nominal"]:
        assert s["nearest"][0] >= 2 and s["rim"] > 0.5 and s["radial"] > 0.14
    assert all(
        f.suffix.lower()
        not in {".dxf", ".dwg", ".stl", ".gcode", ".nc", ".tap", ".lbrn2"}
        for f in HERE.rglob("*")
    )
    files = {
        str(f.relative_to(OUT)): sha(f)
        for f in sorted(OUT.rglob("*"))
        if f.is_file() and f.name != "archive.json"
    }
    if "--record" in sys.argv:
        dump(
            "archive.json",
            product=PRODUCT,
            turntable_vertices=n,
            drawings=list(PLATES),
            sha256=files,
        )
    assert read("archive.json")["sha256"] == files
    print(MARK, len(files), "files verified + archive.json")


if __name__ == "__main__":
    verify()
