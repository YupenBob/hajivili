"""HajiVILI-H1 R3 • 顺序生成，以同一参数集供各阶段消费。"""

import time
from core import MARK, OUT, R22, ROOT, T57, cfg, dump, read, sha

from assembly61 import Project
import corner_search, step61, drawings, audit61, fit, views61


def run():
    start = time.monotonic()

    def stage(name):
        print("T61", name, round(time.monotonic() - start, 1), "s", MARK, flush=True)

    stage("BASE")
    m = Project()
    dump(
        "inputs.json",
        parameters=cfg,
        source_sha256={
            str(f.relative_to(ROOT)): sha(f)
            for f in [
                ROOT / "docs/brand/star-core-h.svg",
                ROOT / "hardware/models/manifest.json",
                ROOT / "hardware/components.json",
                ROOT / "hardware/bom.json",
                ROOT / "hardware/constraints.json",
                R22 / "results/HajiVILI-H1.step",
                T57 / "engraving.step",
                T57 / "layers.json",
                T57 / "structure.json",
            ]
        },
    )
    stage("SEARCH")
    corner_search.solve()
    stage("STEP")
    step61.export(m)
    stage("DXF")
    drawings.generate_all(m)
    stage("ASSEMBLY")
    audit61.main(m)
    stage("FIT")
    fit.tolerance(m)
    fit.witness(m)
    stage("MESH")
    arr, opaque = views61.mesh(m)
    maps = views61.texture(m)
    views61.sight(m, opaque, maps)
    assert not read(OUT / "sight.json")["visible"]
    stage("PROJECTIONS")
    views61.gallery(m, arr)
    stage("GEOMETRY OK")


if __name__ == "__main__":
    run()
