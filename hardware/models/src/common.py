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

GENERATOR_VERSION = "1.0.0"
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

    def raw(self, label_substr: str) -> dict:
        for item in self.data.get("raw_annotations") or []:
            if label_substr in str(item.get("label", "")):
                return item
        raise ParamError(f"{self.cid}.raw_annotations 中找不到 {label_substr!r}")

    def _entry(self, aid: str) -> dict:
        if aid not in ASSUMPTIONS:
            raise ParamError(f"assumptions.json 中不存在 {aid}")
        entry = ASSUMPTIONS[aid]
        if entry.get("component") not in (self.cid, "GLOBAL"):
            raise ParamError(f"{aid} 属于 {entry.get('component')}，不能用于 {self.cid}")
        return entry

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
    head = REPO_ROOT / ".git"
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


def cyl_span(x: float, y: float, z0: float, z1: float, diameter: float, axis: str = "Z") -> cq.Solid:
    if z0 <= z1:
        return cyl(x, y, z0, diameter, z1 - z0, axis)
    return cyl(x, y, z0, diameter, z0 - z1, axis)


def rect_prism_xz(x0, x1, z0, z1, y0, y1) -> cq.Solid:
    return box(x0, x1, y0, y1, z0, z1)


def compound(solids: list[cq.Solid]) -> cq.Compound:
    if not solids:
        raise ParamError("空 compound：不能生成空文件")
    return cq.Compound.makeCompound(solids)


def pin_row(
    x_start: float,
    y: float,
    z: float,
    count: int,
    pitch: float = 2.54,
    diameter: float = 0.64,
    axis: str = "Z",
    length: float = 11.5,
    housing: bool = False,
    housing_size: tuple[float, float, float] = (0.0, 2.54, 2.5),
) -> list[cq.Solid]:
    """一排等距针。housing=True 时附加一个塑料针座条。"""
    solids = []
    for i in range(count):
        x = x_start + i * pitch
        solids.append(cyl(x, y, z, diameter, length, axis))
    if housing:
        span = (count - 1) * pitch
        hx, hy, hz = housing_size
        if axis == "Z":
            solids.append(
                box(x_start - pitch / 2, x_start + span + pitch / 2,
                    y - hy / 2, y + hy / 2, z, z + hz)
            )
        elif axis in ("X", "-X"):
            sign = 1 if axis == "X" else -1
            xa = x_start if sign > 0 else x_start - hx
            solids.append(
                box(xa, xa + hx, y - hy / 2, y + hy / 2, z - hz / 2, z + hz / 2)
            )
        elif axis in ("Y", "-Y"):
            sign = 1 if axis == "Y" else -1
            ya = y if sign > 0 else y - hy
            solids.append(
                box(x_start - pitch / 2, x_start + span + pitch / 2,
                    ya, ya + hy, z - hz / 2, z + hz / 2)
            )
        else:
            raise ParamError(f"未支持的 housing 轴向 {axis}")
    return solids


def l_bracket_solids(
    x0: float,
    length_out: float,
    width: float,
    height: float,
    leg: float,
    y0: float,
    z0: float,
    direction: str = "+Y",
    down: float = 0.0,
) -> list[cq.Solid]:
    """线束直角占位（保守立方拐角，不代表真实弯曲半径）。

    从 x0..x0+length_out 沿 +X 的直段，再接一段沿 direction 的横向段；
    width/height 为线束截面，down>0 时横段同时向下延伸（弯折后走线）。
    """
    solids = [box(x0, x0 + length_out, y0 - width / 2, y0 + width / 2, z0, z0 + height)]
    if direction == "+Y":
        solids.append(box(x0 + length_out - leg, x0 + length_out,
                          y0 + width / 2, y0 + width / 2 + leg + width,
                          z0, z0 + height))
    elif direction == "-Y":
        solids.append(box(x0 + length_out - leg, x0 + length_out,
                          y0 - width / 2 - leg - width, y0 - width / 2,
                          z0, z0 + height))
    elif direction == "-Z":
        z1 = z0 + height
        solids.append(box(x0, x0 + width, y0 - width / 2, y0 + width / 2,
                          z1 - down, z1 + leg))
    else:
        raise ParamError(f"未支持的线束方向 {direction}")
    return solids




# ---------------------------------------------------------------------------
# 运动包络：绕 Z 轴回转的保守径向轮廓
# ---------------------------------------------------------------------------


def _rotate_xz(pts: list[tuple[float, float]], theta_deg: float,
               pivot_z: float) -> list[tuple[float, float]]:
    th = math.radians(theta_deg)
    c, s_ = math.cos(th), math.sin(th)
    out = []
    for x, z in pts:
        dz = z - pivot_z
        out.append((x * c + dz * s_, pivot_z - x * s_ + dz * c))
    return out


def _clip_x_ge_zero(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sutherland–Hodgman：把 XZ 多边形裁到 x>=0，供绕 Z 回转。"""
    out: list[tuple[float, float]] = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        a_in = a[0] >= 0.0
        b_in = b[0] >= 0.0
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (0.0 - a[0]) / (b[0] - a[0])
            out.append((0.0, a[1] + t * (b[1] - a[1])))
    return out


def revolve_radial_profile(
    x0: float, x1: float, z0: float, z1: float,
    theta_deg: float, pivot_z: float,
) -> list[cq.Solid]:
    """把 (x0..x1)×(z0..z1) 的截面按 theta 倾斜后，取径向轮廓并绕 Z 轴 360° 回转。

    倾斜后截面与其关于 x=0 的镜像都裁到 x>=0 再分别回转：这样得到的是
    “该倾角下任意方位角”的扫掠体，包含翘起的一侧（若只取原截面会漏掉）。
    """
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
    from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt

    rect = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    rotated = _rotate_xz(rect, theta_deg, pivot_z)
    mirrored = [(-x, z) for x, z in rotated]
    solids: list[cq.Solid] = []
    for poly_pts in (rotated, mirrored):
        clipped = _clip_x_ge_zero(poly_pts)
        clean: list[tuple[float, float]] = []
        for pt in clipped:
            if not clean or abs(pt[0] - clean[-1][0]) > 1e-9 or abs(pt[1] - clean[-1][1]) > 1e-9:
                clean.append(pt)
        if len(clean) > 2 and abs(clean[0][0] - clean[-1][0]) < 1e-9 and abs(clean[0][1] - clean[-1][1]) < 1e-9:
            clean.pop()
        if len(clean) < 3:
            continue
        poly = BRepBuilderAPI_MakePolygon()
        for x, z in clean:
            poly.Add(gp_Pnt(x, 0.0, z))
        poly.Close()
        face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
        axis = gp_Ax1(gp_Pnt(0, 0, pivot_z), gp_Dir(0, 0, 1))
        shape = BRepPrimAPI_MakeRevol(face, axis, 2.0 * math.pi, True).Shape()
        solid = cq.Shape.cast(shape)
        if not solid.Solids() or not solid.isValid():
            raise ParamError("回转运动包络生成失败")
        solids.append(solid.Solids()[0])
    if not solids:
        raise ParamError("回转运动包络为空（截面退化）")
    return solids


def motion_sweep_axisymmetric(
    sections: list[tuple[float, float, float, float]],
    angles_deg: list[float],
    pivot_z: float,
) -> list[cq.Solid]:
    """对若干 (x0,x1,z0,z1) 截面在若干倾角下回转，返回包络实体列表。"""
    solids: list[cq.Solid] = []
    for x0, x1, z0, z1 in sections:
        for ang in angles_deg:
            solids.extend(revolve_radial_profile(x0, x1, z0, z1, ang, pivot_z))
    if not solids:
        raise ParamError("运动包络为空")
    return solids


# ---------------------------------------------------------------------------
# 导出、回读与统计
# ---------------------------------------------------------------------------


def export_step(shape: cq.Shape | cq.Compound, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(shape, str(path))


def export_stl(shape: cq.Shape | cq.Compound, path: Path, tolerance: float = 0.2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(shape, str(path), tolerance=tolerance, angularTolerance=0.35)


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
            closed = closed and all(bool(sh.Closed()) for sh in s.Shells())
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

    def material(self) -> list[cq.Solid]:
        return list(self.body) + list(self.connector)


def make_component(**kwargs) -> Component:
    return Component(**kwargs)


def envelope_map(comp: Component) -> dict:
    """六类包络的名称 → 实体列表；None/空表示 not_applicable。"""
    return {
        "Body": comp.body,
        "Connector": comp.connector,
        "Cable": comp.cable,
        "Motion": comp.motion,
        "Service": None,  # 由 normal/maintenance 两个文件表达
        "Mount": comp.mount,
    }
