"""T57 · 无临时缓存的图层、转台、归档核验。NOT FOR FABRICATION。"""

import base64, gzip, re, sys, struct
from hashlib import sha256
from xml.etree import ElementTree as ET
from PIL import Image
import numpy as np
from original import OUT, BEFORE, old, locked, record
from star import SOURCE, D, panels, palette
from preview import PLATES, FILES


def unpack(path):
    data = re.search('octet-stream">([^<]+)', path.read_text())[1]
    return gzip.decompress(base64.b64decode(data, validate=True))


def check():
    locked()
    html = (OUT / "index.html").read_text()
    assert old.MARK in html and SOURCE.read_text() in html and "data-s=" not in html
    assert all(f'href="{s}"' in html for s in FILES)
    assert "docs/brand/favicon.svg" in html and "docs/brand/social-preview.png" in html
    for path in re.findall(r'(?:src|href|content)="([^"]+)"', html):
        if not path.startswith(("https://", "#", "width=")):
            assert (OUT / path).is_file(), path
    for name in ("favicon.svg", "social-preview.svg"):
        assert any(
            p.get("d") == D and p.get("fill-rule") == "evenodd"
            for p in ET.parse(SOURCE.parent / name).findall(".//{*}path")
        )
    current = unpack(OUT / "index.html")
    ref = unpack(BEFORE / "index.html")
    model = old.read(OUT / "structure.json")
    assert old.sha(OUT / model["step"]) == model["sha256"]
    n = struct.unpack_from("<i", current)[0]
    ptr = 4 + 48 * n
    assert n == 3 * model["triangles"] and current[:ptr] == ref[:ptr]
    assert sha256(current[4:ptr]).hexdigest() == model["vertex_stream_sha256"]
    render = old.read(OUT / "render.json")
    assert sha256(current[ptr:]).hexdigest() == render["texture_sha256"]
    assert render["vertex_stream_sha256"] == model["vertex_stream_sha256"]
    layers = old.read(OUT / "layers.json")
    assert layers["svg"] == render["sources"]
    assert old.sha(OUT / "engraving.step") == layers["sha256"]
    drawings = panels()
    for name in palette.FACE_ORDER:
        g = drawings[name]
        fp = OUT / (g.name + ".svg")
        assert old.sha(fp) == render["sources"][g.name] and fp.read_text() == g.svg()
        w, h = struct.unpack_from("<ii", current, ptr)
        ptr += 8
        data = np.frombuffer(current, dtype="u1", offset=ptr, count=w * h).reshape(h, w)
        assert np.array_equal(data, old.geometry.alpha(fp, g)), name
        print(name, w, h, "identical to released SVG", flush=True)
        ptr += w * h
    assert ptr == len(current)
    for file in OUT.glob("*.svg"):
        assert old.MARK in file.read_text()
        assert set(el.tag.split("}")[-1] for el in ET.parse(file).iter()) <= {
            "svg",
            "g",
            "path",
            "title",
            "desc",
        }
    for tag in PLATES:
        image = OUT / "preview" / (tag + ".jpg")
        with Image.open(image) as im:
            assert im.width >= 2200 and im.height >= 1400 and image.name in html
            im.verify()
    files = {}
    for f in sorted(OUT.rglob("*")):
        if not f.is_file() or f.name == "archive.json":
            continue
        assert f.suffix in {".html", ".svg", ".step", ".jpg", ".json"}
        if f.suffix != ".jpg":
            content = f.read_text()
            assert all(tag not in content for tag in palette.LOGOS)
        files[str(f.relative_to(OUT))] = old.sha(f)
    if "--record" in sys.argv:
        record("archive.json", sha256=files)
    assert files == old.read(OUT / "archive.json")["sha256"]
    print(
        "OK",
        n,
        "vertex records, 7 masks, 5 plates, favicon, social SVG, links,",
        len(files),
        "files",
        old.MARK,
    )


if __name__ == "__main__":
    check()
