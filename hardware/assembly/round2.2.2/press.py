"""T60 · R2.2.2 场景与相机。仅读取本轮装配和实际面板纹理。NOT FOR FABRICATION。"""

from hashlib import sha256
import json, sys
from unittest.mock import patch
from PIL import ImageDraw
import numpy as np
from original import CACHE, HERE, OUT, old
from views57 import studio, shot, text, mesh_stream

FOLDER = HERE / "press"
FOLDER.mkdir(exist_ok=True)
# T47 的光照、相机及装配保持原样。额外三种环境只改变承影平面和入射光。
STAGE = {
    "dusk": """base=V{.14f,.225f,.23f}*(1.50f-.72f*vignette+.22f*tanhf((120-P.x-P.y*.6f)/60));""",
    "clay": """base=V{.53f,.225f,.138f}*(1.16f-.44f*vignette+.16f*tanhf((P.x-P.y*.6f)/64));""",
    "desk": """
      float fibre=.007f*cosf(11*P.x)+.007f*cosf(11*P.y)+.011f*rng.cube().x;
      base=V{.56f,.62f,.55f}*(.98f-.12f*vignette+fibre);""",
}
WINDOW = """
    float lane=P.x+.51f*P.y-.52f*P.z;
    float window=.5f+.5f*tanhf((lane-22.f)/6.f);
    window*=.5f+.5f*tanhf((250.f-lane)/5.f);
    window*=.75f+.25f*tanhf((abs(lane-65.f)-7.f)/2.8f);
    window*=.76f+.24f*tanhf((abs(lane-211.f)-6.f)/3.f);
    float sun=.53f+.47f*window;
    diffuse*=sun;
    gloss*=sun;
    base=base*V{.74f+.31f*window,.84f+.16f*window,.96f-.04f*window};
"""


def environment(key):
    source = (old.V22 / "light.cpp").read_text()
    if key != "studio":
        p = "N = {0, 0, ray.d.z > 0 ? -1.f : 1.f};"
        assert source.count(p) == 1
        source = source.replace(p, p + STAGE[key])
        if key == "desk":
            pos = "gloss /= samples;"
            assert source.count(pos) == 1
            source = source.replace(pos, pos + WINDOW)
    digest = sha256(source.encode()).hexdigest()
    if key == "studio":
        return studio.render, digest
    tmp = CACHE / digest
    tmp.mkdir(exist_ok=True)
    cpp = tmp / "light.cpp"
    if not cpp.exists() or cpp.read_text() != source:
        cpp.write_text(source)
    with patch.multiple(studio, HERE=tmp, TEMP=tmp):
        return studio.load(), digest


def job(size, span, view, env="studio", ss=2, samples=5, **kw):
    return dict(
        env=env,
        size=size,
        span=span,
        view=view,
        scheme="T57",
        ss=ss,
        samples=samples,
        **kw,
    )


JOBS = {
    "front": job((2420, 1320), 242, "front"),
    "back": job((2420, 1320), 242, "back"),
    "hero": job(
        (2560, 1440),
        322,
        (-0.35, -0.74, 1),
        "dusk",
        lens=570,
        floor=40.60,
        spread=0.78,
        samples=6,
    ),
    "desk": job(
        (2400, 1600),
        347,
        (0.28, -0.48, 1),
        "desk",
        down=(0.13, 1, 0),
        lens=520,
        floor=40.60,
        spread=0.39,
        samples=5,
    ),
    "square": job(
        (2048, 2048),
        280,
        (0.51, -0.62, 1),
        "clay",
        down=(-0.38, 1, 0),
        lens=515,
        floor=40.60,
        spread=0.9,
    ),
    "mark": job(
        (2000, 1100),
        128,
        (-0.19, -0.36, 1),
        "dusk",
        center=(110, 15, 0),
        lens=225,
        floor=40.60,
        samples=4,
    ),
    "plaque": job(
        (2000, 1100),
        106,
        (0.13, -0.42, 1),
        "dusk",
        center=(125, 100, 0),
        lens=250,
        floor=40.60,
        samples=4,
    ),
    "block": job(
        (2000, 1100),
        54,
        (-0.32, -0.48, 1),
        "dusk",
        center=(161, 101, 0),
        lens=205,
        floor=40.60,
        samples=4,
    ),
}


def make(name, probe=False):
    config = JOBS[name].copy()
    env = config.pop("env")
    fn, digest = environment(env)
    if probe:
        config.update(size=tuple(i // 4 for i in config["size"]), ss=1, samples=2)
    with patch.object(studio, "render", fn):
        img = shot(name + "-" + digest[:12], **config)
    if probe:
        img.save(CACHE / (name + "-test.png"))
        return
    # 图外小字只用于版本和状态。
    w, h = img.size
    draw = ImageDraw.Draw(img)
    fg = "#f9eee3" if env != "studio" else "#773819"
    if name in ("mark", "plaque", "block", "desk"):
        draw.rounded_rectangle(
            (w - 340, h - 65, w - 24, h - 22), radius=6, fill="#32271f"
        )
    text(draw, (w - 44, h - 43), old.MARK, 20, fg, True, "rm")
    fp = FOLDER / (name + ".jpg")
    img.save(fp, quality=96, subsampling=0, optimize=True)
    print("done", name, img.size, old.sha(fp), flush=True)
    return dict(camera=JOBS[name], renderer_sha256=digest, sha256=old.sha(fp))


def main():
    ref = old.read(OUT / "render.json")
    assert old.sha(CACHE / (old.PRODUCT + "T57.raw")) == ref["texture_sha256"]
    assert (
        sha256(mesh_stream(np.load(CACHE / (old.PRODUCT + ".npy")))).hexdigest()
        == ref["vertex_stream_sha256"]
    )
    if len(sys.argv) > 1:
        for name in sys.argv[1:]:
            make(name.removeprefix("test-"), name.startswith("test-"))
        return
    rows = {name: make(name) for name in JOBS}
    (FOLDER / "manifest.json").write_text(
        json.dumps(
            dict(
                status=old.MARK,
                revision="R2.2.2",
                unit="mm",
                source_sha256=old.sha(OUT / "render.json"),
                model_sha256=old.read(OUT / "structure.json")["sha256"],
                texture_sha256=ref["texture_sha256"],
                views=rows,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
