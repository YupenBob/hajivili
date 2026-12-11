#!/usr/bin/env python3
"""生成哈基维利 V1 元件模型库：STEP / 六类包络 / 预览 / manifest。

用法（在本文件所在目录运行）：
    ../../../.venv/bin/python build_all.py                 # 生成全部
    python build_all.py --only M01                   # 只生成 M01
    python build_all.py --out /tmp/models-repro     # 复现到临时目录（不污染仓库）

所有 STEP 导出后立即重新导入，校验实体有效性、闭合性与包围盒；任一失败则非零退出。
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from pathlib import Path

import cadquery as cq

from common import (
    ASSUMPTIONS_PATH,
    COMPONENTS,
    COMPONENTS_PATH,
    GENERATOR_VERSION,
    MODELS_DIR,
    REPO_ROOT,
    SCHEMA_VERSION,
    VALIDATION_STATUS,
    Component,
    bbox_dict,
    bbox_of,
    compound,
    export_step,
    export_stl,
    file_sha256,
    git_source_commit,
    import_step,
    shape_stats,
)

MODULES = ["m01", "m02", "m01_m02", "j", "k", "l01", "a01", "d01", "e01", "p01"]
SIMPLE_ENVELOPES = ["Body", "Connector", "Cable", "Motion", "Mount"]


def checked_export(shape: cq.Shape, path: Path) -> tuple[dict, dict]:
    export_step(shape, path)
    reread = import_step(path)
    stats = shape_stats(reread)
    expected = len(shape.Solids())
    if (not stats["all_valid"] or not stats["all_closed"] or not expected
            or stats["solid_count"] != expected or stats["min_solid_volume_mm3"] <= 0):
        raise SystemExit(f"[FATAL] {path.name}: STEP 回读无效 {stats}")
    if any(abs(a-b) > .01 for old, new in zip(bbox_of(shape), bbox_of(reread))
           for a, b in zip(old, new)):
        raise SystemExit(f"[FATAL] {path.name}: STEP 回读边界偏差 > 0.01 mm")
    return bbox_dict(reread), stats


def export_envelope(solids, path: Path, out: Path, label: str, reason: str | None) -> dict:
    if not solids:
        if not reason:
            raise SystemExit(f"[FATAL] {path.name}: 缺少包络及原因")
        return {"not_applicable": reason}
    bounds, stats = checked_export(compound(solids), path)
    return {"path": path.relative_to(out).as_posix(), "label": label,
            "bbox_mm": bounds, **stats}


def build_component(modname: str, out: Path, preview: bool) -> dict:
    module = importlib.import_module(modname)
    comp: Component = module.build()

    body_step_path = out / "step" / f"{comp.id}_body.step"
    body_bb, body_stats = checked_export(compound(comp.body), body_step_path)

    material = compound(comp.material())
    material_step_path = out / "step" / f"{comp.id}_{comp.slug}.step"
    material_bb, material_stats = checked_export(material, material_step_path)

    env_dir = out / "envelopes"
    solids_by_kind = {
        "Body": comp.body, "Connector": comp.connector, "Cable": comp.cable,
        "Motion": comp.motion, "Mount": comp.mount,
    }
    envelopes = {
        kind: export_envelope(solids, env_dir / f"{comp.id}_{kind.lower()}.step",
                              out, kind, comp.na_reasons.get(kind))
        for kind, solids in solids_by_kind.items()
    }
    envelopes["Service"] = {
        condition: export_envelope(solids, env_dir / f"{comp.id}_service_{condition}.step",
                                   out, f"Service/{condition}", comp.na_reasons.get(f"Service/{condition}"))
        for condition, solids in (("normal", comp.service_normal), ("maintenance", comp.service_maintenance))
    }

    if comp.instance_placements:
        inst_solids = []
        for pl in comp.instance_placements:
            for solid in comp.material():
                shp = solid
                rot = float(pl["rotation_z_deg"])
                if rot:
                    shp = shp.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot)
                shp = shp.translate(cq.Vector(*[float(v) for v in pl["translation_mm"]]))
                inst_solids.append(shp)
        inst_path = out / "step" / f"instances_{comp.id}_examples.step"
        bounds, inst_stats = checked_export(compound(inst_solids), inst_path)
        comp.instances = {
            "count": len(comp.instance_placements),
            "step": inst_path.relative_to(out).as_posix(),
            "bbox_mm": bounds,
            "placements": comp.instance_placements,
            "solid_count": inst_stats["solid_count"],
            "note": comp.instances_note,
        }

    preview_path = None
    if preview:
        preview_path = out / "preview" / f"{comp.id}.stl"
        export_stl(material, preview_path)

    if any(check["status"] != "pass" for check in comp.checks + comp.interface_checks):
        failed = [check for check in comp.checks + comp.interface_checks if check["status"] != "pass"]
        raise SystemExit(f"[FATAL] {comp.id}: {failed}")
    validation_status = VALIDATION_STATUS

    entry = {
        "id": comp.id,
        "name": comp.name,
        "kind": comp.kind,
        "candidate": comp.candidate,
        "qty": comp.qty,
        "status": comp.status,
        "source_paths": [os.path.relpath(REPO_ROOT / source, out) for source in comp.source_paths],
        "source_dims": COMPONENTS.get(comp.id, {}).get("dims"),
        "source_pins": COMPONENTS.get(comp.id, {}).get("pins"),
        "assembly_sensitivity": comp.assembly_sensitivity,
        "local_frame": comp.local_frame,
        "body_step": body_step_path.relative_to(out).as_posix(),
        "material_step": material_step_path.relative_to(out).as_posix(),
        "envelopes": envelopes,
        "bbox_mm": {
            **body_bb,
            "scope": "Body envelope only (matches body_step; excludes Connector/Cable/Motion/Service/Mount)",
        },
        "material_bbox_mm": {
            **material_bb,
            "scope": "Body + Connector material (excludes Cable/Motion/Service/Mount)",
        },
        "interface_checks": comp.interface_checks,
        "pcb_bbox_mm": comp.pcb_bbox_mm,
        "mounting_interfaces": comp.mounting_interfaces,
        "connector_frames": comp.connector_frames,
        "motion_parameters": comp.motion_parameters,
        "active_area": comp.active_area,
        "assumption_ids": comp.assumption_ids,
        "validation_status": validation_status,
        "geometry_stats": {
            "solid_count": body_stats["solid_count"],
            "all_valid": body_stats["all_valid"],
            "all_closed": body_stats["all_closed"],
            "total_solid_volume_mm3": body_stats["total_solid_volume_mm3"],
        },
        "material_geometry_stats": {
            "solid_count": material_stats["solid_count"],
            "all_valid": material_stats["all_valid"],
            "all_closed": material_stats["all_closed"],
            "total_solid_volume_mm3": material_stats["total_solid_volume_mm3"],
        },
        "checks": comp.checks,
        "instances": comp.instances,
        "preview": preview_path.relative_to(out).as_posix() if preview_path else None,
        "notes": comp.notes,
        "disclaimer": "provisional / NOT FOR FABRICATION；模型级检查通过不等于实物验证或可制造",
    }
    print(
        f"  {comp.id:<10} body_solids={body_stats['solid_count']:<3} "
        f"body_bbox={body_bb['size']} material_bbox={material_bb['size']} status={validation_status}"
    )
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成元件模型库")
    parser.add_argument("--only", nargs="*", default=None, help="只生成指定元件 id")
    parser.add_argument("--out", default=None, help="输出根目录，默认 hardware/models")
    parser.add_argument("--no-preview", action="store_true")
    args = parser.parse_args(argv)

    out = Path(args.out).resolve() if args.out else MODELS_DIR
    (out / "step").mkdir(parents=True, exist_ok=True)
    (out / "envelopes").mkdir(parents=True, exist_ok=True)
    (out / "preview").mkdir(parents=True, exist_ok=True)

    selected = MODULES
    if args.only:
        wanted = {x.upper() for x in args.only}
        selected = [m for m in MODULES if m.upper() in wanted]
        if not selected:
            print(f"没有匹配的模块: {args.only}", file=sys.stderr)
            return 2

    print(f"生成器 v{GENERATOR_VERSION} → {out}")
    entries = []
    for modname in selected:
        try:
            entries.append(build_component(modname, out, not args.no_preview))
        except ModuleNotFoundError as exc:
            print(f"[FATAL] 模块 {modname} 未实现: {exc}", file=sys.stderr)
            return 3

    # --only 也写 manifest，但标记 partial；完整交付必须跑全量
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "units": "mm",
        "generator_version": GENERATOR_VERSION,
        "source_commit": git_source_commit(),
        "data_fingerprint": {
            "components_json_sha256": file_sha256(COMPONENTS_PATH),
            "assumptions_json_sha256": file_sha256(ASSUMPTIONS_PATH),
        },
        "frame_convention": {
            "machine_frame": "整机正面观察：X 向右、Y 向下、Z 向内（由正面外侧指向内部）；原点由 Astra 定义，本库不锁定",
            "local_frame_rule": "PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝元件面；无 PCB 零件取底部外廓中心、底面 z=0",
            "front_facing_to_machine_rotation": {
                "rotation_matrix": [[1, 0, 0], [0, -1, 0], [0, 0, -1]],
                "determinant": 1.0,
                "note": "绕局部 X 轴旋转 180°：元件面（+Z）朝整机 -Z（正面外侧）。只用旋转，不用镜像",
            },
            "instance_rule": "每个实例独立使用刚体平移和旋转；J/K 同一源实例化，颜色不改变几何",
        },
        "conventions": {
            "bbox_tolerance_mm": 0.01,
            "tolerance_note": "仅导出/复算数值容差，不代表制造公差",
            "envelope_policy": (
                "Body/Connector 为实体材料包络；Cable 为假设的线束占位；Motion 为假设参数范围内连续运动的保守禁占空间；"
                "Service 分 normal/maintenance 两工况；Mount 为孔/接触面/胶粘区接口。"
                "同一元件不同包络允许按功能有意重叠（如 Connector 与 Body 在焊盘处、Mount 接触面与 Body 底面），"
                "整机检测不得把所有包络互碰一概判为故障。"
            ),
            "contact_policy": {
                "same_module": "针与座、焊接、胶面参考、活动件 Motion 与自身、插入段及服务路径起点可重叠。不得把 Mount 参考面作为自动碰撞豁免。",
                "between_modules": "仅当配对接口已经声明时允许相应插入段重叠。Cable、Motion、运行 Service 按禁占空间处理，维修 Service 在对应拆装工况独立检查。",
                "assembly": "M01/M02 如采用组合占位，只使用组合条目。名义配合仅允许对应针尾与母座块的插入段重叠。",
            },
            "unknown_policy": "权威未知值保持 null；临时几何只来自 assumptions.json，不得写回 components.json",
        },
        "components": entries,
        "partial": bool(args.only),
        "expected_modules": MODULES,
        "missing_modules": [m for m in MODULES if m not in selected],
        "summary": {
            "component_count": len(entries),
            "ids": [e["id"] for e in entries],
            "installed_geometry_qty": 16,
            "candidate_qty": 1,
            "note": "P01 为候选几何占位（0 装机 + 1 候选），不计入安装数量",
        },
        "disclaimer": "provisional / NOT FOR FABRICATION；本 manifest 仅证明模型级生成与回读一致，不是实物验证、不是加工放行",
    }
    manifest_path = out / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    print(f"manifest → {manifest_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
