#!/usr/bin/env python3
"""模型级校验（仅证明几何/文件/参数引用一致，不是实物验证）。

用法（在 hardware/models 目录）：
    ../../.venv/bin/python tests/check_models.py
    ../../.venv/bin/python tests/check_models.py --manifest /tmp/x/manifest.json --base /tmp/x

校验项：
1. manifest 结构与路径真实存在；
2. 每个 STEP/包络可重新导入，实体数>0、几何有效、壳闭合、体积>0；
3. 重新导入后的包围盒与 manifest.bbox_mm 一致（≤0.01 mm，仅数值容差）；
4. 已知外廓与 hardware/components.json 一致（独立复算）；
5. 六类包络齐全，缺失必须有 not_applicable 原因；
6. assumption_ids 均在 assumptions.json 中登记且归属正确；
7. J/K 实例化示例、M01/M02 组合的接口检查记录存在且通过；
8. 数据指纹与当前 components.json/assumptions.json 一致。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
DEFAULT_BASE = HERE.parent
REPO_ROOT = DEFAULT_BASE.parents[1]
COMPONENTS_PATH = REPO_ROOT / "hardware" / "components.json"
ASSUMPTIONS_PATH = DEFAULT_BASE / "assumptions.json"
BBOX_TOL = 0.01

errors: list[str] = []
warnings: list[str] = []
passed: list[str] = []


def ok(msg: str) -> None:
    passed.append(msg)


def err(msg: str) -> None:
    errors.append(msg)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def reimport_stats(path: Path) -> dict:
    shape = cq.importers.importStep(str(path)).val()
    solids = shape.Solids()
    volumes = []
    valid = True
    closed = True
    for s in solids:
        valid = valid and bool(s.isValid()) and bool(s.Volume() > 0)
        closed = closed and all(bool(sh.Closed()) for sh in s.Shells())
        volumes.append(float(s.Volume()))
    bb = shape.BoundingBox()
    return {
        "solid_count": len(solids),
        "all_valid": valid,
        "all_closed": closed,
        "min_volume": min(volumes) if volumes else 0.0,
        "bbox": {
            "min": [round(float(bb.xmin), 4), round(float(bb.ymin), 4), round(float(bb.zmin), 4)],
            "max": [round(float(bb.xmax), 4), round(float(bb.ymax), 4), round(float(bb.zmax), 4)],
            "size": [round(float(bb.xlen), 4), round(float(bb.ylen), 4), round(float(bb.zlen), 4)],
        },
    }


def check_bbox_match(entry_id: str, label: str, actual: dict, expected: dict) -> None:
    for field in ("min", "max"):
        for i in range(3):
            delta = abs(actual[field][i] - expected[field][i])
            if delta > BBOX_TOL:
                err(
                    f"{entry_id}.{label}.bbox.{field}[{i}] 偏差 {delta:.4f} > {BBOX_TOL}"
                    f"（manifest={expected[field][i]}, 复算={actual[field][i]}）"
                )
    ok(f"{entry_id}.{label}.bbox 与 manifest 一致（≤{BBOX_TOL} mm）")


def check_step_file(path: Path) -> dict:
    if not path.is_file():
        err(f"文件不存在: {path}")
        return {}
    if path.stat().st_size == 0:
        err(f"空文件: {path}")
        return {}
    try:
        stats = reimport_stats(path)
    except Exception as exc:  # noqa: BLE001
        err(f"STEP 回读失败 {path.name}: {exc!r}")
        return {}
    if stats["solid_count"] == 0:
        err(f"无实体: {path.name}")
    if not stats["all_valid"]:
        err(f"几何无效: {path.name}")
    if not stats["all_closed"]:
        err(f"存在未闭合壳: {path.name}")
    if stats["min_volume"] <= 0:
        err(f"存在零/负体积实体: {path.name}")
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--base", default=None, help="模型库根目录（manifest 路径基准）")
    args = parser.parse_args(argv)

    base = Path(args.base).resolve() if args.base else DEFAULT_BASE
    manifest_path = Path(args.manifest).resolve() if args.manifest else base / "manifest.json"
    if not manifest_path.is_file():
        print(f"[FAIL] manifest 不存在: {manifest_path}")
        return 1
    manifest = load_json(manifest_path)
    components_raw = load_json(COMPONENTS_PATH)
    comp_by_id = {c["id"]: c for c in components_raw["components"]}
    assumptions = {a["id"]: a for a in load_json(ASSUMPTIONS_PATH)["assumptions"]}

    print(f"校验 manifest: {manifest_path}")
    print(f"模型库根目录: {base}")

    # 1. 基础字段
    for field in ("schema_version", "units", "generator_version", "source_commit", "components"):
        if field not in manifest:
            err(f"manifest 缺少字段 {field}")
    if manifest.get("units") != "mm":
        err(f"units 应为 mm，实际 {manifest.get('units')}")

    # 2. 数据指纹
    fp = manifest.get("data_fingerprint") or {}
    if fp.get("components_json_sha256") != sha256(COMPONENTS_PATH):
        err("components.json 指纹与 manifest 不一致（生成后权威数据已变）")
    else:
        ok("components.json 指纹一致")
    if fp.get("assumptions_json_sha256") != sha256(ASSUMPTIONS_PATH):
        err("assumptions.json 指纹与 manifest 不一致")
    else:
        ok("assumptions.json 指纹一致")

    entries = manifest.get("components") or []
    ids = [e.get("id") for e in entries]
    if len(ids) != len(set(ids)):
        err(f"manifest 元件 id 重复: {ids}")

    partial = bool(manifest.get("partial"))
    expected_ids = {"M01", "M02", "M01_M02", "J", "K", "L01", "A01", "D01", "E01", "P01"}
    missing = expected_ids - set(ids)
    if missing:
        if partial:
            warnings.append(f"manifest 为 partial，缺少: {sorted(missing)}")
        else:
            err(f"manifest 缺少元件: {sorted(missing)}")

    # 3. 逐元件
    for entry in entries:
        cid = entry["id"]
        if cid in comp_by_id and cid not in ("M01_M02",):
            if entry.get("kind") != "assembly":
                pass
        # 3.1 路径与 STEP
        step_rel = entry.get("body_step")
        if not step_rel:
            err(f"{cid}: 缺少 body_step")
            continue
        step_path = base / step_rel
        stats = check_step_file(step_path)
        if stats:
            check_bbox_match(cid, "body", stats["bbox"], entry["bbox_mm"])
            ok(f"{cid}: body_step 可重读，实体 {stats['solid_count']} 个，全部有效/闭合")
            body_env = (entry.get("envelopes") or {}).get("Body") or {}
            if body_env.get("path"):
                if body_env.get("solid_count") != stats["solid_count"]:
                    err(
                        f"{cid}: body_step 实体数 {stats['solid_count']} "
                        f"!= Body 包络实体数 {body_env.get('solid_count')}"
                    )
                else:
                    ok(f"{cid}: body_step 实体数与 Body 包络一致（{stats['solid_count']}）")
            else:
                err(f"{cid}: Body 包络不应为 not_applicable")

        mat_rel = entry.get("material_step")
        if not mat_rel:
            err(f"{cid}: 缺少 material_step")
        else:
            mat_stats = check_step_file(base / mat_rel)
            if mat_stats:
                check_bbox_match(cid, "material", mat_stats["bbox"], entry["material_bbox_mm"])
                conn_env = (entry.get("envelopes") or {}).get("Connector") or {}
                expected = stats["solid_count"] if stats else 0
                if conn_env.get("solid_count"):
                    expected += conn_env["solid_count"]
                if mat_stats["solid_count"] != expected:
                    err(
                        f"{cid}: material_step 实体数 {mat_stats['solid_count']} "
                        f"!= Body+Connector {expected}"
                    )
                else:
                    ok(f"{cid}: material_step 实体数 = Body+Connector（{expected}）")

        # 3.2 六类包络
        envelopes = entry.get("envelopes") or {}
        for kind in ("Body", "Connector", "Cable", "Motion", "Service", "Mount"):
            if kind not in envelopes:
                err(f"{cid}: 缺少包络 {kind}")
                continue
            value = envelopes[kind]
            if kind == "Service":
                for cond in ("normal", "maintenance"):
                    sub = value.get(cond) if isinstance(value, dict) else None
                    if not isinstance(sub, dict):
                        err(f"{cid}.Service: 缺少 {cond} 工况")
                        continue
                    if "not_applicable" in sub:
                        if not sub["not_applicable"]:
                            err(f"{cid}.Service.{cond}: not_applicable 原因为空")
                        else:
                            ok(f"{cid}.Service.{cond}: not_applicable（有原因）")
                    else:
                        check_env_path(cid, f"Service.{cond}", base, sub)
            else:
                if "not_applicable" in value:
                    if not value["not_applicable"]:
                        err(f"{cid}.{kind}: not_applicable 原因为空")
                    else:
                        ok(f"{cid}.{kind}: not_applicable（有原因）")
                else:
                    check_env_path(cid, kind, base, value)

        # 3.3 假设引用（组合件允许引用其构成件的假设）
        allowed = {cid, "GLOBAL"}
        if entry.get("kind") == "assembly":
            allowed |= set(cid.split("_"))
        for aid in entry.get("assumption_ids") or []:
            if aid not in assumptions:
                err(f"{cid}: 引用了未登记的 assumption {aid}")
            elif assumptions[aid].get("component") not in allowed:
                err(f"{cid}: assumption {aid} 属于 {assumptions[aid].get('component')}")
        ok(f"{cid}: assumption 引用 {len(entry.get('assumption_ids') or [])} 项")

        # 3.4 内建检查
        checks = entry.get("checks") or []
        for c in checks:
            if c.get("status") != "pass":
                err(f"{cid}: 尺寸检查失败 {c}")
        if checks:
            ok(f"{cid}: 内建尺寸检查 {len(checks)} 项全部 pass")

        if entry.get("validation_status") != "model_level_pass_not_physical_validation":
            err(f"{cid}: validation_status={entry.get('validation_status')}")

    # 4. 已知外廓独立复算（对 components.json）
    for entry in entries:
        cid = entry["id"]
        if cid not in comp_by_id:
            continue
        data = comp_by_id[cid]
        dims = data.get("dims") or {}
        pcb = entry.get("pcb_bbox_mm") or {}
        for field, key in (("length", None), ("width", None)):
            expected = (dims.get(field) or {}).get("value")
            if expected is not None and pcb.get("size"):
                idx = 0 if field == "length" else 1
                actual = pcb["size"][idx]
                if abs(actual - float(expected)) > BBOX_TOL:
                    err(
                        f"{cid}: components.json {field}={expected} 与模型 {actual} 不符（>{BBOX_TOL}）"
                    )
                else:
                    ok(f"{cid}: {field}={expected} 与模型一致")

    # 5. 实例化示例与组合接口
    if "J" in ids:
        j = next(e for e in entries if e["id"] == "J")
        if not j.get("instances"):
            err("J: 缺少实例化示例")
        else:
            ok("J: 有实例化示例")
    if "K" in ids:
        k = next(e for e in entries if e["id"] == "K")
        if not k.get("instances"):
            err("K: 缺少实例化示例")
        else:
            ok("K: 有实例化示例")
    if "M01_M02" in ids:
        asm = next(e for e in entries if e["id"] == "M01_M02")
        iface = asm.get("interface_checks") or []
        if not iface:
            err("M01_M02: 缺少组合接口检查记录")
        else:
            bad = [c for c in iface if c.get("status") != "pass"]
            if bad:
                err(f"M01_M02: 接口检查失败 {bad}")
            else:
                ok(f"M01_M02: 接口检查 {len(iface)} 项通过")

    print()
    for line in passed:
        print(f"  [ok]   {line}")
    for line in warnings:
        print(f"  [warn] {line}")
    for line in errors:
        print(f"  [FAIL] {line}")
    print(f"\n结果: {len(passed)} 项通过, {len(warnings)} 警告, {len(errors)} 失败")
    if errors:
        print("模型级校验失败：不得声称通过。")
        return 1
    print("模型级校验通过（provisional / NOT FOR FABRICATION；不等于实物验证或可制造）。")
    return 0


def check_env_path(cid: str, kind: str, base: Path, sub: dict) -> None:
    path_rel = sub.get("path")
    if not path_rel:
        err(f"{cid}.{kind}: 既无 path 也无 not_applicable")
        return
    path = base / path_rel
    stats = check_step_file(path)
    if stats:
        if sub.get("solid_count") is not None and sub["solid_count"] != stats["solid_count"]:
            err(f"{cid}.{kind}: solid_count 与文件不符（manifest={sub['solid_count']}, 实际={stats['solid_count']}）")
        ok(f"{cid}.{kind}: 包络可重读（{stats['solid_count']} 实体）")


if __name__ == "__main__":
    sys.exit(main())
