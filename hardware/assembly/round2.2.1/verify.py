"""T54 · 从交付目录独立解包比对，不依赖临时渲染缓存。NOT FOR FABRICATION。"""

import re, struct, base64, gzip, sys
from hashlib import sha256
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image
from lineage import HOME, BASE, OUT, PRE, REF, MARK, sha, read, pin, dump, geometry
from palette import assets, panels, OLD
from showcase import SOURCES, PLATES, DETAILS


def unpack(html):
    return gzip.decompress(
        base64.b64decode(re.search('octet-stream">([^<]+)', html)[1])
    )


def verify(record=False):
    pin()
    html = (OUT / "index.html").read_text()
    assert MARK in html and all(
        (OUT / name).is_file() and f'href="{name}"' in html for name in SOURCES
    )
    bundle = unpack(html)
    ref = unpack((BASE / "index.html").read_text())
    model = read(OUT / "structure.json")
    assert sha(OUT / model["step"]) == model["sha256"]
    n = struct.unpack_from("<i", bundle)[0]
    ptr = 4 + 48 * n
    assert n == 3 * model["triangles"] and bundle[:ptr] == ref[:ptr]
    assert sha256(bundle[4:ptr]).hexdigest() == model["vertex_stream_sha256"]
    print(MARK, n, "identical vertices, normals, materials and indices")
    graphics = read(OUT / "graphics.json")
    assert graphics["logo"] == sha(REF / "clover-logo.svg")
    for g in assets():
        fp = OUT / (g.name + ".svg")
        assert (
            fp.read_text() == g.svg()
            and sha(fp) == graphics["drawings"][g.name]["sha256"]
        )
        assert MARK in ET.parse(fp).find("{*}title").text
    for i, g in enumerate([*panels().values(), *OLD]):
        fp = (OUT if i < 7 else BASE) / (g.name + ".svg")
        w, h = struct.unpack_from("<ii", bundle, ptr)
        ptr += 8
        alpha = np.frombuffer(bundle, offset=ptr, count=w * h, dtype=np.uint8).reshape(
            h, w
        )
        assert np.array_equal(alpha, geometry.alpha(fp, g)), g.name
        ptr += w * h
        print(fp.parent.parent.name, fp.name, "matching alpha", w, h, flush=True)
    assert ptr == len(bundle)
    plates = PLATES | DETAILS
    assert len(list(PRE.glob("*.jpg"))) == len(plates) == 7
    for key in plates:
        path = PRE / (key + ".jpg")
        with Image.open(path) as im:
            assert im.width > 2000 and im.height > 1300 and path.name in html
            im.verify()
    cad = OUT / "engraving.step"
    layers = read(OUT / "layers.json")
    validation = read(OUT / "validation.json")
    assert sha(cad) == layers["sha256"] and MARK in cad.read_text()
    assert layers["mechanical_sha256"] == model["sha256"]
    assert layers["reimport"]["edges"] == validation["engraving"]["edges"]
    assert validation["engraving"]["solid_count"] == layers["reimport"]["solids"] == 0
    assert list(OUT.rglob("*.step")) == [cad]
    assert all(
        f.suffix.lower()
        not in {".dxf", ".dwg", ".stl", ".gcode", ".nc", ".tap", ".lbrn2"}
        for f in HOME.rglob("*")
    )
    files = {
        str(f.relative_to(OUT)): sha(f)
        for f in sorted(OUT.rglob("*"))
        if f.is_file() and f.name != "archive.json"
    }
    if record:
        dump("archive.json", sha256=files)
    assert files == read(OUT / "archive.json")["sha256"]
    print("OK", len(files), "files, 7 plates, 9 masks, 12 SVGs, 1 curve-only STEP")


if __name__ == "__main__":
    verify("--record" in sys.argv)
