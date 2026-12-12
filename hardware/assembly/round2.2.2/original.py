"""T57 · 只读 T54 的基线、T47 原装配和本轮依据。NOT FOR FABRICATION。"""

import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "round2.2.1"
BEFORE = PREV / "results"
OUT = HERE / "results"
CACHE = Path(os.environ.get("T57_CACHE", "/tmp/hajivili-r222")).resolve()
for path in (CACHE, OUT / "preview"):
    path.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(PREV))
import lineage as old


def record(filename, **data):
    (OUT / filename).write_text(
        json.dumps(
            dict(status=old.MARK, revision="R2.2.2", unit="mm", **data),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def locked():
    inputs = old.read(
        old.ROOT / "docs/runs/raw/codex-astra-r2.2.2-63-xhigh-resume.model.json"
    )["inputs"]
    for file, digest in inputs.items():
        assert old.sha(old.ROOT / file) == digest, file
    assert old.unit.BRAND["brand_logo"] == "docs/brand/star-core-h.svg"
    assert (
        old.p.w,
        old.p.h,
        old.p.t,
        old.p.corner,
        old.p.n,
        old.p.radius,
        old.p.battery,
    ) == (220, 118, 40.5, 28, 3.5, 14, False)
    for file, digest in old.read(BEFORE / "archive.json")["sha256"].items():
        assert old.sha(BEFORE / file) == digest, file
    print("R2.2.1 C, original assembly, reference and hardware verified", flush=True)


def recover():
    locked()
    # 只重读已有装配。重定向旧版检查程序的临时网格和输出以保护回退目录。
    with patch.multiple(old, WORK=CACHE, OUT=CACHE, pin=locked):
        old.mesh()
    assert (CACHE / "structure.json").read_bytes() == (
        BEFORE / "structure.json"
    ).read_bytes()
    proof = old.read(CACHE / "structure.json")
    proof.pop("status")
    proof.pop("revision")
    proof.pop("unit")
    record(
        "structure.json",
        inherited_from="../../round2.2.1/results/structure.json",
        **proof,
    )
    print("T54 structure, poses and vertex stream identical", flush=True)


if __name__ == "__main__":
    recover()
