"""T54 · 只读 R2.2 交付与原始三叶草，独立输出。NOT FOR FABRICATION。"""

from pathlib import Path
import sys, os, json
from hashlib import sha256

HOME = Path(__file__).resolve().parent
V22 = HOME.parent / "round2.2"
BASE = V22 / "results"
OLD = HOME.parent / "round2.1" / "results"
ROOT = HOME.parents[2]
REF = ROOT / "docs/references/r2"
OUT = HOME / "results"
PRE = OUT / "preview"
WORK = Path(os.getenv("T54_CACHE", "/tmp/hajivili-t54"))
for d in (PRE, WORK):
    d.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(V22))
import unit
import graphics as art
from unit import FINAL as p, MARK, PRODUCT, sha
import geometry
import numpy as np


def dump(name, **data):
    (OUT / name).write_text(
        json.dumps(
            dict(status=MARK, revision="R2.2.1", unit="mm", **data),
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def read(file):
    return json.loads(file.read_text())


def pin():
    model = read(ROOT / "docs/runs/raw/codex-astra-r2.2.1-63-xhigh-resume.model.json")
    for name, v in model["inputs"].items():
        assert sha(ROOT / name) == v, name
    for f, v in read(BASE / "archive.json")["sha256"].items():
        assert sha(BASE / f) == v, f
    assert (p.w, p.h, p.t, p.corner, p.n, p.radius, p.battery) == (
        220,
        118,
        40.5,
        28,
        3.5,
        14,
        False,
    )
    assert (BASE / "front-C.svg").read_text() == art.front("C").svg()
    assert (BASE / "back.svg").read_text() == art.back().svg()


def mesh():
    """复用与 T47 相同的参数化实体，与已验收的转台逐顶点交叉验证。"""
    import gzip, base64, re, struct

    pin()
    step = BASE / (PRODUCT + ".step")
    original = read(BASE / "HajiVILI-H1-audit.json")
    assert original["step_sha256"] == sha(step)
    kept = [
        q
        for q in unit.assembly(p)
        if q.role not in ("Normal", "Motion", "Mount", "Service")
    ]
    cq = unit.a.cq
    solids = cq.importers.importStep(str(step)).solids().vals()
    assert len(kept) == len(solids) == original["step_solids"] == 481
    assert all(
        s.isValid() and s.Volume() > 0 and all(k.Closed() for k in s.Shells())
        for s in solids
    )

    def features(shapes):
        return sorted(
            (round(s.Volume(), 4), *(round(q, 4) for q in s.Center().toTuple()))
            for s in shapes
        )

    assert np.allclose(
        features(solids), features(q.solid for q in kept), atol=0.001, rtol=1e-6
    )
    tab = np.vstack([geometry.triangles(q, p) for q in kept])
    buf = gzip.decompress(
        base64.b64decode(
            re.search('octet-stream">([^<]+)', (BASE / "index.html").read_text())[1]
        )
    )
    n = struct.unpack_from("<i", buf)[0]
    assert n == 3 * len(tab)
    xyz = np.frombuffer(buf, offset=4, count=n * 12, dtype="<f4").reshape(n, 12)
    assert np.array_equal(xyz[:, :3], tab[:, :9].reshape(-1, 3))
    assert np.array_equal(xyz[:, 3:6], tab[:, 9:18].reshape(-1, 3))
    assert np.array_equal(xyz[:, 6:], np.repeat(tab[:, 18:], 3, axis=0))
    np.save(WORK / (PRODUCT + ".npy"), tab)
    dump(
        "structure.json",
        step="../../round2.2/results/" + step.name,
        sha256=sha(step),
        solids=len(solids),
        triangles=len(tab),
        vertex_stream_sha256=sha256(xyz.tobytes()).hexdigest(),
        matches_R22_vertices_normals_materials_and_uv_ids=True,
        poses=original["assembly"]["poses"],
        baseline_audit_sha256=sha(BASE / "HajiVILI-H1-audit.json"),
        baseline_counts=original["counts"],
        geometry_delta=0,
        hardware_delta=0,
        engraving_depth=None,
        measured=None,
    )
    print(
        MARK,
        step,
        len(solids),
        "valid solids",
        len(tab),
        "triangles. R2.2 vertex data identical.",
    )


if __name__ == "__main__":
    mesh()
