#!/usr/bin/env python3
"""哈基维利仓库工程数据一致性检查（只读）。

不修改任何权威数据，只报告结构性错误和可疑之处。
用法:
    python3 tools/check_repo.py

退出码 0 表示无错误（警告不阻塞），1 表示存在错误。
仅依赖 Python 标准库，便于在无 CAD 环境的机器上反复运行。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
warnings: list[str] = []
info: list[str] = []


def load(rel: str):
    path = ROOT / rel
    if not path.is_file():
        errors.append(f"{rel}: 文件不存在")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{rel}: JSON 解析失败: {exc}")
        return None


def check_required_files() -> None:
    required = [
        "AGENTS.md",
        "README.md",
        "docs/requirements.md",
        "docs/design-baseline.md",
        "docs/design-decisions.md",
        "docs/open-issues.md",
        "docs/source-register.md",
        "docs/electrical.md",
        "docs/manufacturing.md",
        "docs/firmware.md",
        "docs/sol-modeling.md",
        "docs/astra-handoff.md",
        "docs/task-board.md",
        "docs/measurement-plan.md",
        "hardware/components.json",
        "hardware/bom.json",
        "hardware/constraints.json",
        "hardware/gpio-map.json",
        "hardware/photo-index.json",
        "hardware/models/README.md",
        "tests/acceptance.md",
    ]
    for rel in required:
        if not (ROOT / rel).is_file():
            errors.append(f"缺少工程文件: {rel}")
    info.append(f"必需文件 {len(required)} 项")


def check_components() -> dict:
    data = load("hardware/components.json")
    if not data:
        return {}
    components = {c.get("id"): c for c in data.get("components", [])}
    expected_ids = {"M01", "M02", "J", "K", "L01", "A01", "D01", "E01", "P01"}
    missing = expected_ids - components.keys()
    extra = components.keys() - expected_ids
    if missing:
        errors.append(f"components.json 缺少元件: {sorted(missing)}")
    if extra:
        errors.append(f"components.json 存在未定义元件: {sorted(extra)}")

    valid_status = {
        "hand_sketch",
        "early_sketch",
        "seller",
        "unknown",
        "photo_inference",
        "design_assumption",
        "measured",
    }
    nullable = 0
    for cid, comp in components.items():
        for dim, spec in (comp.get("dims") or {}).items():
            if not isinstance(spec, dict):
                errors.append(f"{cid}.{dim}: 尺寸字段必须是对象")
                continue
            if "unit" not in spec or spec["unit"] != "mm":
                errors.append(f"{cid}.{dim}: unit 必须为 mm")
            value = spec.get("value")
            if value is None:
                nullable += 1
                if not spec.get("basis"):
                    warnings.append(f"{cid}.{dim}: 空值缺少 basis 说明")
            elif not isinstance(value, (int, float)) or value <= 0:
                errors.append(f"{cid}.{dim}: 数值必须为正数或 null")
            status = spec.get("status")
            if status not in valid_status:
                errors.append(f"{cid}.{dim}: status 非法: {status!r}")
            if spec.get("source") is None and status != "unknown":
                warnings.append(f"{cid}.{dim}: 非 unknown 状态但 source 为空")
    info.append(f"元件 {len(components)} 类；未知尺寸字段 {nullable} 个")

    d01 = components.get("D01", {}).get("dims", {})
    try:
        w = d01["length"]["value"]
        h = d01["width"]["value"]
        aw = d01["active_width"]["value"]
        ah = d01["active_height"]["value"]
        if aw > w or ah > h:
            errors.append("D01: 有效显示区大于 PCB 外廓")
        if abs((aw / ah) - (480 / 320)) > 0.005:
            errors.append("D01: 有效显示区比例与 480×320 不符")
    except (KeyError, TypeError):
        warnings.append("D01: 缺少外廓或有效显示区数值，无法做比例检查")

    k = components.get("K", {}).get("dims", {})
    try:
        if k["cap_diameter"]["value"] >= k["width"]["value"]:
            warnings.append("K: 按钮帽直径不小于模块宽度，请核对手稿")
    except (KeyError, TypeError):
        pass
    return components


def check_bom(components: dict) -> None:
    bom = load("hardware/bom.json")
    if not bom:
        return
    items = {i.get("id"): i for i in bom.get("items", [])}
    if set(items) != set(components):
        errors.append("bom.json 与 components.json 的元件 ID 不一致")
    installed = sum(i.get("installed", 0) for i in items.values())
    candidates = sum(i.get("candidate", 0) for i in items.values())
    spares = sum(i.get("spare", 0) for i in items.values())
    if installed != bom.get("installed_component_count"):
        errors.append(
            f"bom.json installed_component_count={bom.get('installed_component_count')}"
            f"，明细合计={installed}"
        )
    if candidates != bom.get("candidate_component_count"):
        errors.append(
            f"bom.json candidate_component_count={bom.get('candidate_component_count')}"
            f"，明细合计={candidates}"
        )
    if spares != bom.get("spares"):
        errors.append(f"bom.json spares={bom.get('spares')}，明细合计={spares}")
    for cid, item in items.items():
        planned = item.get("installed", 0) + item.get("candidate", 0)
        if components.get(cid, {}).get("qty") != planned:
            errors.append(
                f"components.json {cid}.qty={components.get(cid, {}).get('qty')}"
                f"，BOM installed+candidate={planned}"
            )
    qty = sum(c.get("qty", 0) for c in components.values())
    if qty != installed + candidates:
        errors.append(f"components.json qty 合计={qty}，BOM 装机+候选={installed + candidates}")
    if bom.get("product_name") is not None:
        warnings.append("bom.json product_name 已填写；产品名应仍为未定状态")
    info.append(f"BOM 装机 {installed} 件，候选 {candidates} 件，备用 {spares} 件")


def check_gpio(components: dict) -> None:
    gpio = load("hardware/gpio-map.json")
    if not gpio:
        return
    used = gpio.get("esp32_gpio") or {}
    if len(used) != gpio.get("used_gpio"):
        errors.append(f"gpio-map used_gpio={gpio.get('used_gpio')}，映射条数={len(used)}")
    if len(set(used.values())) != len(used):
        errors.append("gpio-map 存在重复功能信号")

    m01_pins = {str(p) for p in (components.get("M01", {}).get("pins") or [])}
    if m01_pins:
        unknown = set(used) - m01_pins
        if unknown:
            errors.append(f"gpio-map 使用了 M01 未引出的引脚: {sorted(unknown)}")
    for group, label in (("avoid_boot", "启动相关"), ("reserve_uart", "下载串口")):
        overlap = set(map(str, gpio.get(group) or [])) & set(used)
        if overlap:
            errors.append(f"gpio-map 使用了{label}引脚: {sorted(overlap)}")

    if m01_pins:
        non_gpio = {"EN", "GND", "VIN", "3V3"}
        exposed = len(m01_pins - non_gpio)
        expected_preferred = exposed - len(gpio.get("avoid_boot") or []) - len(
            gpio.get("reserve_uart") or []
        )
        if exposed != gpio.get("exposed_gpio"):
            errors.append(f"gpio-map exposed_gpio={gpio.get('exposed_gpio')}，实算={exposed}")
        if expected_preferred != gpio.get("preferred_gpio"):
            errors.append(
                f"gpio-map preferred_gpio={gpio.get('preferred_gpio')}，实算={expected_preferred}"
            )
    input_only = set(map(str, gpio.get("input_only") or []))
    if input_only and not input_only <= set(used):
        warnings.append("gpio-map input_only 中存在未分配引脚的记录")

    pcf = gpio.get("pcf8574", {})
    port_map = pcf.get("port_map") or {}
    if set(port_map) != {f"P{i}" for i in range(8)}:
        errors.append("gpio-map PCF 端口必须完整覆盖 P0–P7")
    if len(set(port_map.values())) != 8:
        errors.append("gpio-map PCF 端口映射存在重复按键")
    if pcf.get("address") is None:
        info.append("PCF8574 地址仍为未定（等待到货拨码扫描）")
    info.append(f"GPIO 优先 {gpio.get('preferred_gpio')} 路，已分配 {len(used)} 路")


def check_photo_index() -> None:
    index = load("hardware/photo-index.json")
    if not index:
        return
    images = index.get("images") or []
    info.append(f"照片索引 {len(images)} 张")
    for entry in images:
        rel = entry.get("path", "")
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"照片缺失: {rel}")
            continue
        data = path.read_bytes()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if blob != entry.get("blob_sha"):
            errors.append(f"照片 blob 不匹配: {rel}")

    actual = {
        str(p.relative_to(ROOT))
        for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and ".git" not in p.parts
    }
    indexed = {e.get("path") for e in images}
    if actual - indexed:
        errors.append(f"存在未登记照片: {sorted(actual - indexed)}")
    if indexed - actual:
        errors.append(f"索引中照片不存在: {sorted(indexed - actual)}")


def check_constraints(components: dict) -> None:
    constraints = load("hardware/constraints.json")
    if not constraints:
        return
    hard = constraints.get("hard") or {}
    if hard.get("wood_nominal_thickness") != 2:
        warnings.append("constraints 木板名义厚度不是 2 mm")
    if components:
        for cid, key in (("J", "joysticks"), ("K", "buttons")):
            if hard.get(key) != components[cid].get("qty"):
                errors.append(f"constraints.hard.{key} 与 components.{cid}.qty 不一致")
    search = constraints.get("initial_search") or {}
    if "assumption" not in str(search.get("status", "")):
        warnings.append("constraints.initial_search.status 缺少假设标记")
    if constraints.get("product_name") is not None:
        warnings.append("constraints.product_name 已填写；产品名应仍为未定状态")


def check_markdown_links() -> None:
    checked = 0
    for rel in ("README.md", "docs/task-board.md", "docs/measurement-plan.md"):
        path = ROOT / rel
        if not path.is_file():
            continue
        base = path.parent
        for target in _markdown_targets(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            clean = target.split("#", 1)[0]
            if not clean or clean.startswith("..."):
                continue
            resolved = (base / clean).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: 链接目标不存在: {target}")
            checked += 1
    info.append(f"检查相对链接 {checked} 个")


def _markdown_targets(text: str):
    import re

    return re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", text)


def main() -> int:
    check_required_files()
    components = check_components()
    check_bom(components)
    check_gpio(components)
    check_photo_index()
    check_constraints(components)
    check_markdown_links()

    print("== 哈基维利仓库数据检查 ==")
    for line in info:
        print(f"  info  {line}")
    for line in warnings:
        print(f"  WARN  {line}")
    for line in errors:
        print(f"  ERROR {line}")
    print(f"结果: {len(errors)} 错误 / {len(warnings)} 警告")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
