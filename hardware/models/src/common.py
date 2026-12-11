"""哈基维利 V1 元件模型库 · 公共参数/几何/导出工具。

单位：mm。所有临时几何必须来自 assumptions.json，不得写回 hardware/components.json。

坐标约定（每个元件独立局部坐标系，见 manifest 的 local_frame）：
- 右手系；PCB 几何外廓中心在 XY 原点；
- PCB 底面 z=0，+Z 指向元件面（元件/针座所在面）；
- 无 PCB 的零件取底部包围盒中心为原点、底面 z=0；
- 每个元件的连接器轴向单独记录，不全局假设 +X。
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import cadquery as cq

MODELS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MODELS_DIR.parents[1]
COMPONENTS_PATH = REPO_ROOT / "hardware" / "components.json"
ASSUMPTIONS_PATH = MODELS_DIR / "assumptions.json"

GENERATOR_VERSION = "1.1.0"
SCHEMA_VERSION = "1.0"
VALIDATION_STATUS = "model_level_pass_not_physical_validation"
STATUS_PROVISIONAL = "provisional_NOT_FOR_FABRICATION"


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


COMPONENTS_RAW = _read_json(COMPONENTS_PATH)
COMPONENTS = {c["id"]: c for c in COMPONENTS_RAW["components"]}
ASSUMPTIONS_RAW = _read_json(ASSUMPTIONS_PATH)
ASSUMPTIONS = {a["id"]: a for a in ASSUMPTIONS_RAW["assumptions"]}


class ParamError(RuntimeError):
    """参数缺失或引用错误：显式失败，不用猜测值顶替。"""


class Params:
    """只读访问权威参数；临时值必须通过 assume() 并登记 assumption id。"""

    def __init__(self, cid: str) -> None:
        if cid not in COMPONENTS:
            raise ParamError(f"components.json 中没有元件 {cid}")
        self.cid = cid
        self.used_assumptions: set[str] = set()

    @property
    def data(self) -> dict:
        return COMPONENTS[self.cid]

    def dim_json(self, name: str) -> dict:
        dims = self.data.get("dims") or {}
        if name not in dims:
            raise ParamError(f"{self.cid}.dims.{name} 不存在")
        return dims[name]

    def dim(self, name: str):
        """返回权威值（可能为 None）；None 表示 unknown，禁止静默替换。"""
        return self.dim_json(name).get("value")

    def need(self, name: str) -> float:
        value = self.dim(name)
        if value is None:
            raise ParamError(f"{self.cid}.dims.{name} 为 null，必须使用显式 assumption")
        return float(value)

    def _entry(self, aid: str) -> dict:
        if aid not in ASSUMPTIONS:
            raise ParamError(f"assumptions.json 中不存在 {aid}")
        self.used_assumptions.add(aid)
        entry = ASSUMPTIONS[aid]
        if entry.get("component") not in (self.cid, "GLOBAL"):
            raise ParamError(f"{aid} 属于 {entry.get('component')}，不能用于 {self.cid}")
        return entry

    def assumption_range(self, aid: str):
        return self._entry(aid)["range"]

    def assume(self, aid: str) -> float:
        value = self._entry(aid).get("value")
        if not isinstance(value, (int, float)):
            raise ParamError(f"{aid} 不是标量，不能作为单值几何参数")
        return float(value)

    def assume_raw(self, aid: str):
        """复合假设（dict/list）原样返回，用于尺寸组。"""
        value = self._entry(aid).get("value")
        if value is None:
            raise ParamError(f"{aid} 没有数值，不能作为几何参数")
        return value


def git_source_commit() -> str:
    """记录本次生成所基于的提交；失败时返回 unknown，不伪造。"""
    try:
        import subprocess

        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:  # noqa: BLE001 - 记录失败即可
        pass
    return "unknown"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# 几何基元：全部返回 cq.Solid，便于组装成 compound 并导出 STEP。
# ---------------------------------------------------------------------------


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> cq.Solid:
    """轴对齐长方体，用两端坐标定义，避免中心/尺寸混淆。"""
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        raise ParamError(f"非法 box 尺寸: {(x0, x1, y0, y1, z0, z1)}")
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def box_center(cx: float, cy: float, z0: float, dx: float, dy: float, dz: float) -> cq.Solid:
    return box(cx - dx / 2, cx + dx / 2, cy - dy / 2, cy + dy / 2, z0, z0 + dz)


_AXIS_VECTORS = {
    "X": cq.Vector(1, 0, 0),
    "-X": cq.Vector(-1, 0, 0),
    "Y": cq.Vector(0, 1, 0),
    "-Y": cq.Vector(0, -1, 0),
    "Z": cq.Vector(0, 0, 1),
    "-Z": cq.Vector(0, 0, -1),
}


def cyl(x: float, y: float, z: float, diameter: float, length: float, axis: str = "Z") -> cq.Solid:
    """从 (x,y,z) 沿 axis 方向长 length 的圆柱。"""
    vec = _AXIS_VECTORS[axis]
    return cq.Solid.makeCylinder(diameter / 2.0, length, cq.Vector(x, y, z), vec)


def compound(solids: list[cq.Solid]) -> cq.Compound:
    if not solids:
        raise ParamError("空 compound：不能生成空文件")
    return cq.Compound.makeCompound(solids)


def reference_face(params: Params, length: float, width: float) -> cq.Solid:
    layer = params.assume("A-GLOBAL-02")
    return box_center(0, 0, -layer, length, width, layer)


def deflection_envelope(radius: float, z0: float, z1: float, pivot_z: float,
                        max_tilt_deg: float, max_travel: float) -> cq.Solid:
    """连续倾转与竖向下压的圆柱上界，适用于包含活动件的任意轴向段。"""
    sine = math.sin(math.radians(max_tilt_deg))
    cosine = math.cos(math.radians(max_tilt_deg))
    start, end = z0 - pivot_z, z1 - pivot_z
    max_r = radius + max(abs(start), abs(end)) * sine
    bottom = pivot_z + min(start, start * cosine) - radius * sine - max_travel
    top = pivot_z + max(end, end * cosine) + radius * sine
    return cyl(0, 0, bottom, 2 * max_r, top - bottom)


# ---------------------------------------------------------------------------
# 导出、回读与统计
# ---------------------------------------------------------------------------


def export_step(shape: cq.Shape | cq.Compound, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(shape, str(path))
    data = path.read_bytes()
    path.write_bytes(data.replace(
        b"FILE_DESCRIPTION(('Open CASCADE Model')",
        b"FILE_DESCRIPTION(('provisional / NOT FOR FABRICATION')", 1))


def export_stl(shape: cq.Shape | cq.Compound, path: Path, tolerance: float = 0.2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(shape, str(path), tolerance=tolerance, angularTolerance=0.35)
    with path.open("r+b") as stl:
        stl.write(b"provisional / NOT FOR FABRICATION".ljust(80, b" "))


def import_step(path: Path) -> cq.Shape:
    if not path.is_file() or path.stat().st_size == 0:
        raise ParamError(f"STEP 不存在或为空: {path}")
    return cq.importers.importStep(str(path)).val()


def bbox_of(shape: cq.Shape) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    bb = shape.BoundingBox()
    return (
        (float(bb.xmin), float(bb.ymin), float(bb.zmin)),
        (float(bb.xmax), float(bb.ymax), float(bb.zmax)),
    )


def rounded(values: tuple[float, ...], ndigits: int = 4) -> list[float]:
    return [round(float(v), ndigits) for v in values]


def bbox_dict(shape: cq.Shape, ndigits: int = 4) -> dict:
    lo, hi = bbox_of(shape)
    return {
        "min": rounded(lo, ndigits),
        "max": rounded(hi, ndigits),
        "size": rounded(tuple(h - l for l, h in zip(lo, hi)), ndigits),
    }


def shape_stats(shape: cq.Shape) -> dict:
    solids = shape.Solids()
    volumes = []
    valid = True
    closed = True
    for s in solids:
        try:
            valid = valid and bool(s.isValid())
            # Solid.Closed() 在 OCCT 中对实体恒为 False；闭合性应检查其壳
            shells = s.Shells()
            closed = closed and bool(shells) and all(sh.Closed() for sh in shells)
        except Exception:  # noqa: BLE001
            valid = False
            closed = False
        try:
            volumes.append(float(s.Volume()))
        except Exception:  # noqa: BLE001
            volumes.append(0.0)
    return {
        "solid_count": len(solids),
        "all_valid": valid,
        "all_closed": closed,
        "min_solid_volume_mm3": round(min(volumes), 4) if volumes else 0.0,
        "total_solid_volume_mm3": round(sum(volumes), 3),
    }


def check_known(name: str, expected: float, actual: float, tol: float = 0.01,
                source: str = "") -> dict:
    delta = abs(actual - expected)
    return {
        "name": name,
        "expected_mm": round(float(expected), 4),
        "actual_mm": round(float(actual), 4),
        "delta_mm": round(float(delta), 4),
        "tolerance_mm": tol,
        "source": source,
        "status": "pass" if delta <= tol else "fail",
    }


# ---------------------------------------------------------------------------
# 元件描述
# ---------------------------------------------------------------------------


@dataclass
class Component:
    id: str
    name: str
    slug: str
    qty: int
    local_frame: dict
    body: list[cq.Solid]
    connector: list[cq.Solid] = field(default_factory=list)
    cable: list[cq.Solid] = field(default_factory=list)
    motion: list[cq.Solid] | None = None
    service_normal: list[cq.Solid] = field(default_factory=list)
    service_maintenance: list[cq.Solid] = field(default_factory=list)
    mount: list[cq.Solid] = field(default_factory=list)
    motion_parameters: dict | None = None
    mounting_interfaces: list[dict] = field(default_factory=list)
    connector_frames: list[dict] = field(default_factory=list)
    assumption_ids: list[str] = field(default_factory=list)
    source_paths: list[str] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)
    pcb_bbox_mm: dict | None = None
    notes: str = ""
    status: str = STATUS_PROVISIONAL
    kind: str = "component"
    candidate: bool = False
    na_reasons: dict[str, str] = field(default_factory=dict)
    active_area: dict | None = None
    instances: dict | None = None
    instance_placements: list[dict] = field(default_factory=list)
    instances_note: str = ""
    interface_checks: list[dict] = field(default_factory=list)

    assembly_sensitivity: dict | None = None

    def material(self) -> list[cq.Solid]:
        return list(self.body) + list(self.connector)
