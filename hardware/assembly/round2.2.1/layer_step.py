"""T54 · 仅导出零厚度分层曲线。与 R2.2 STEP 共用原点。NOT FOR FABRICATION。"""

from unittest.mock import patch
from lineage import OUT, BASE, PRODUCT, sha, dump, read
from palette import panels
import curves


def export():
    # 使用同一六面映射、端盖和四侧闭环，C 完整入组，无备选控制图层。
    with patch.multiple(curves, OUT=OUT, drawings=panels):
        record = curves.export()
    layers = record["layers"]
    for k in [
        "front-clover-outline",
        "front-clover-veins",
        "front-controls",
        "front-flank",
        "back-clover-outline",
        "back-clover-veins",
        "sides-edge",
    ]:
        assert k in layers
    assert layers["front-controls"]["closed"] == 18
    for k, v in read(BASE / "layers.json")["base"]["layers"].items():
        if k.split("-")[0] in [
            "sides",
            "top",
            "bottom",
            "left",
            "right",
            "caps",
        ] or k in [
            "front-perimeter",
            "front-inlay",
            "front-screen",
            "front-screen-keyline",
            "front-ground",
            "front-vegetation",
            "front-sprites",
            "front-starlight",
            "front-flank",
            "front-sound",
            "back-perimeter",
            "back-inlay",
        ]:
            assert (
                v["closed"] == layers[k]["closed"]
                and v["edges"] == layers[k]["edges"]
                and abs(v["length"] - layers[k]["length"]) < 1e-6
            ), k
    dump(
        "layers.json",
        scheme="C",
        depth=None,
        mechanical_sha256=sha(BASE / (PRODUCT + ".step")),
        svg={g.name: sha(OUT / (g.name + ".svg")) for g in panels().values()},
        **record,
    )
    print(
        len(layers),
        "named CAD groups",
        sum(v["closed"] for v in layers.values()),
        "loops",
    )


if __name__ == "__main__":
    export()
