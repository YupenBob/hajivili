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
import re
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
        "docs/audit-log.md",
        "docs/runs/README.md",
        "docs/handoffs/codex-sol-r1.md",
        "docs/handoffs/codex-astra-r1.md",
        "docs/handoffs/astra-r2.md",
        "docs/astra-r2-brief.md",
        "docs/astra-round2.md",
        "docs/astra-round2.1.md",
        "docs/astra-r2.2-brief.md",
        "docs/astra-round2.2.md",
        "docs/astra-round2.2.1.md",
        "docs/astra-r2.2.2-brief.md",
        "docs/handoffs/astra-r2.2.2.md",
        "docs/requirements-r2.2.2.md",
        "docs/astra-r3-brief.md",
        "docs/hos-r1-brief.md",
        "docs/handoffs/codex-hos-r1.md",
        "docs/requirements-hos.md",
        "docs/handoffs/astra-r3.md",
        "docs/license.md",
        "docs/workspace-map.md",
        "docs/r3-layer-spec.md",
        "docs/r3-layer-spec.md",
        "docs/brand/star-core-h.svg",
        "docs/brand/BRAND.md",
        "docs/brand/README.md",
        "docs/astra-r2.2.1-brief.md",
        "docs/handoffs/astra-r2.2.1.md",
        "docs/requirements-r2.2.1.md",
        "docs/handoffs/astra-r2.2.md",
        "docs/requirements-r2.2.md",
        "docs/astra-r2.1-brief.md",
        "docs/handoffs/astra-r2.1.md",
        "docs/requirements-r2.1.md",
        "docs/requirements-r2.md",
        "docs/sol-r1-acceptance.md",
        "hardware/components.json",
        "hardware/bom.json",
        "hardware/constraints.json",
        "hardware/gpio-map.json",
        "hardware/photo-index.json",
        "hardware/models/README.md",
        "hardware/references/handwritten-notes.md",
        "tests/acceptance.md",
    ]
    for rel in required:
        if not (ROOT / rel).is_file():
            errors.append(f"缺少工程文件: {rel}")
    info.append(f"必需文件 {len(required)} 项")


def check_components() -> dict:
    data = load("hardware/components.json")
    if not data:
        errors.append("components.json: 内容为空或无法解析")
        return {}
    raw_components = data.get("components")
    if not isinstance(raw_components, list) or not raw_components:
        errors.append("components.json: components 必须是非空数组")
        return {}
    ids = [c.get("id") for c in raw_components if isinstance(c, dict)]
    if len(ids) != len(set(ids)):
        dupes = sorted({x for x in ids if ids.count(x) > 1})
        errors.append(f"components.json: 元件 ID 重复: {dupes}")
    for c in raw_components:
        if not isinstance(c, dict):
            errors.append("components.json: components 条目必须是对象")
    components = {c.get("id"): c for c in raw_components if isinstance(c, dict)}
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
            if status == "unknown" and value is not None:
                errors.append(f"{cid}.{dim}: status=unknown 但 value 非 null")
            if status == "measured":
                source = spec.get("source")
                if not isinstance(source, str) or not re.fullmatch(
                    r"S09 实测 \d{4}-\d{2}-\d{2}", source
                ):
                    errors.append(
                        f"{cid}.{dim}: measured 必须引用 'S09 实测 YYYY-MM-DD'，当前={source!r}"
                    )
                if value is None:
                    errors.append(f"{cid}.{dim}: measured 但 value 为 null")
                if not spec.get("basis"):
                    errors.append(f"{cid}.{dim}: measured 缺少 basis")
            if spec.get("source") is None and status != "unknown":
                warnings.append(f"{cid}.{dim}: 非 unknown 状态但 source 为空")
        for ann in comp.get("raw_annotations") or []:
            if not isinstance(ann, dict):
                errors.append(f"{cid}.raw_annotations: 条目必须是对象")
                continue
            for field in ("label", "role", "status", "basis", "source"):
                if field not in ann:
                    errors.append(f"{cid}.raw_annotations: 缺少 {field}")
            if ann.get("status") not in {"unresolved", "interpreted"}:
                errors.append(f"{cid}.raw_annotations: status 非法: {ann.get('status')!r}")
            value_mm = ann.get("value_mm")
            if value_mm is not None:
                if isinstance(value_mm, bool) or not (
                    isinstance(value_mm, (int, float))
                    or (
                        isinstance(value_mm, list)
                        and value_mm
                        and all(
                            isinstance(v, (int, float)) and not isinstance(v, bool)
                            for v in value_mm
                        )
                    )
                ):
                    errors.append(f"{cid}.raw_annotations: value_mm 类型非法: {value_mm!r}")
    info.append(f"元件 {len(components)} 类；未知尺寸字段 {nullable} 个")

    d01 = components.get("D01", {}).get("dims", {})
    resolution = components.get("D01", {}).get("resolution")
    if resolution != [480, 320]:
        errors.append(f"D01: resolution 应为 [480, 320]，当前={resolution!r}")
    try:
        w = d01["length"]["value"]
        h = d01["width"]["value"]
        aw = d01["active_width"]["value"]
        ah = d01["active_height"]["value"]
        if None in (w, h, aw, ah):
            raise TypeError("D01 外廓或 AA 存在 null")
        if aw > w or ah > h:
            errors.append("D01: 有效显示区大于 PCB 外廓")
        if abs((aw / ah) - (480 / 320)) > 0.005:
            errors.append("D01: 有效显示区比例与 480×320 不符")
    except (KeyError, TypeError, ZeroDivisionError):
        errors.append("D01: 缺少外廓或有效显示区数值，无法做比例检查")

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
        errors.append("bom.json: 内容为空或无法解析")
        return
    raw_items = bom.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        errors.append("bom.json: items 必须是非空数组")
        return
    ids = [i.get("id") for i in raw_items if isinstance(i, dict)]
    if len(ids) != len(set(ids)):
        dupes = sorted({x for x in ids if ids.count(x) > 1})
        errors.append(f"bom.json: 元件 ID 重复: {dupes}")
    items = {i.get("id"): i for i in raw_items if isinstance(i, dict)}
    if set(items) != set(components):
        errors.append("bom.json 与 components.json 的元件 ID 不一致")

    def valid_count(value, label: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append(f"{label}: 必须是非负整数，当前={value!r}")
            return 0
        return value

    installed = 0
    candidates = 0
    spares = 0
    for cid, item in items.items():
        installed += valid_count(item.get("installed", 0), f"bom.json {cid}.installed")
        candidates += valid_count(item.get("candidate", 0), f"bom.json {cid}.candidate")
        spares += valid_count(item.get("spare", 0), f"bom.json {cid}.spare")

    if installed != valid_count(
        bom.get("installed_component_count"), "bom.json installed_component_count"
    ):
        errors.append(
            f"bom.json installed_component_count={bom.get('installed_component_count')}"
            f"，明细合计={installed}"
        )
    if candidates != valid_count(
        bom.get("candidate_component_count"), "bom.json candidate_component_count"
    ):
        errors.append(
            f"bom.json candidate_component_count={bom.get('candidate_component_count')}"
            f"，明细合计={candidates}"
        )
    if spares != valid_count(bom.get("spares"), "bom.json spares"):
        errors.append(f"bom.json spares={bom.get('spares')}，明细合计={spares}")

    total_qty = 0
    for cid, comp in components.items():
        qty = valid_count(comp.get("qty"), f"components.json {cid}.qty")
        total_qty += qty
        item = items.get(cid, {})
        planned = valid_count(item.get("installed", 0), f"bom.json {cid}.installed") + valid_count(
            item.get("candidate", 0), f"bom.json {cid}.candidate"
        )
        if qty != planned:
            errors.append(
                f"components.json {cid}.qty={qty}，BOM installed+candidate={planned}"
            )
    if total_qty != installed + candidates:
        errors.append(
            f"components.json qty 合计={total_qty}，BOM 装机+候选={installed + candidates}"
        )

    e01_comp = components.get("E01", {})
    e01_bom = items.get("E01", {})
    if valid_count(e01_comp.get("spare", 0), "components.json E01.spare") != valid_count(
        e01_bom.get("spare", 0), "bom.json E01.spare"
    ):
        errors.append("E01: components.spare 与 BOM E01.spare 不一致")

    if bom.get("product_name") not in (None, "HajiVILI-H1"):
        warnings.append("bom.json product_name 不是正式名称 HajiVILI-H1")
    info.append(f"BOM 装机 {installed} 件，候选 {candidates} 件，备用 {spares} 件")


def check_gpio(components: dict) -> None:
    gpio = load("hardware/gpio-map.json")
    if not gpio:
        errors.append("gpio-map.json: 内容为空或无法解析")
        return
    used = gpio.get("esp32_gpio")
    if not isinstance(used, dict) or not used:
        errors.append("gpio-map.json: esp32_gpio 必须是非空对象")
        return
    if len(used) != gpio.get("used_gpio"):
        errors.append(f"gpio-map used_gpio={gpio.get('used_gpio')}，映射条数={len(used)}")
    if len(set(used.values())) != len(used):
        errors.append("gpio-map 存在重复功能信号")
    for pin, func in used.items():
        if not re.fullmatch(r"[A-Z0-9_]+", str(func)):
            errors.append(f"gpio-map GPIO{pin} 功能名非法: {func!r}")

    m01_pins = {str(p) for p in (components.get("M01", {}).get("pins") or [])}
    if m01_pins:
        unknown = set(used) - m01_pins
        if unknown:
            errors.append(f"gpio-map 使用了 M01 未引出的引脚: {sorted(unknown)}")
        forbidden = {"EN", "GND", "VIN", "3V3"} & set(used)
        if forbidden:
            errors.append(f"gpio-map 把电源/地/使能脚当 GPIO: {sorted(forbidden)}")
    for group, label in (
        ("avoid_boot", "启动相关"),
        ("reserve_uart", "下载串口"),
        ("reserved", "保留"),
    ):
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
    if input_only:
        bad = {
            pin: used[pin]
            for pin in input_only & set(used)
            if not str(used[pin]).startswith("J_")
        }
        if bad:
            errors.append(f"gpio-map input_only 引脚分配了非摇杆功能: {bad}")

    pcf = gpio.get("pcf8574", {})
    port_map = pcf.get("port_map") or {}
    if set(port_map) != {f"P{i}" for i in range(8)}:
        errors.append("gpio-map PCF 端口必须完整覆盖 P0–P7")
    allowed_buttons = {"UP", "RIGHT", "DOWN", "LEFT", "X", "A", "B", "Y"}
    if set(port_map.values()) != allowed_buttons:
        errors.append(f"gpio-map PCF 端口映射必须覆盖八键: {sorted(port_map.values())}")
    address = pcf.get("address")
    if address is None:
        info.append("PCF8574 地址仍为未定（等待到货拨码扫描）")
    elif isinstance(address, bool) or not isinstance(address, int) or not (0x20 <= address <= 0x3F):
        errors.append(f"gpio-map PCF 地址非法: {address!r}")
    info.append(f"GPIO 优先 {gpio.get('preferred_gpio')} 路，已分配 {len(used)} 路")


def check_photo_index() -> None:
    index = load("hardware/photo-index.json")
    if not index:
        errors.append("photo-index.json: 内容为空或无法解析")
        return
    images = index.get("images")
    if not isinstance(images, list) or not images:
        errors.append("photo-index.json: images 必须是非空数组")
        return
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

    ignored_dirs = {".git", ".agents", ".venv", "venv", "__pycache__", "node_modules", "build", "dist", ".pytest_cache", "preview", "references", "brand", "press"}
    actual = {
        str(p.relative_to(ROOT))
        for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and not (set(p.parts) & ignored_dirs)
    }
    indexed = {e.get("path") for e in images}
    if actual - indexed:
        errors.append(f"存在未登记照片: {sorted(actual - indexed)}")
    if indexed - actual:
        errors.append(f"索引中照片不存在: {sorted(indexed - actual)}")


def check_constraints(components: dict) -> None:
    constraints = load("hardware/constraints.json")
    if not constraints:
        errors.append("constraints.json: 内容为空或无法解析")
        return
    hard = constraints.get("hard")
    if not isinstance(hard, dict):
        errors.append("constraints.json: hard 必须是对象")
        hard = {}
    if hard.get("wood_nominal_thickness") != 2:
        warnings.append("constraints 木板名义厚度不是 2 mm")
    if components:
        for cid, key in (("J", "joysticks"), ("K", "buttons")):
            if hard.get(key) != components[cid].get("qty"):
                errors.append(f"constraints.hard.{key} 与 components.{cid}.qty 不一致")
    search = constraints.get("initial_search")
    if not isinstance(search, dict):
        errors.append("constraints.json: initial_search 必须是对象")
    elif "assumption" not in str(search.get("status", "")):
        warnings.append("constraints.initial_search.status 缺少假设标记")
    if constraints.get("product_name") not in (None, "HajiVILI-H1"):
        warnings.append("constraints.product_name 不是正式名称 HajiVILI-H1")
    if constraints.get("team_identifier") not in (None, "HajiVILI_official"):
        warnings.append("constraints.team_identifier 不是 HajiVILI_official")


def check_markdown_links() -> None:
    checked = 0
    candidates = [ROOT / "README.md"]
    candidates += sorted((ROOT / "docs").rglob("*.md"))
    candidates += sorted((ROOT / "hardware").rglob("*.md"))
    candidates += sorted((ROOT / "tests").rglob("*.md"))
    for path in candidates:
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        base = path.parent
        for target in _markdown_targets(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            clean = target.split("#", 1)[0]
            if not clean or clean.startswith("..."):
                continue
            resolved = (base / clean).resolve()
            if not resolved.is_relative_to(ROOT):
                errors.append(f"{rel}: 链接越出仓库: {target}")
            elif not resolved.exists():
                errors.append(f"{rel}: 链接目标不存在: {target}")
            checked += 1
    info.append(f"检查相对链接 {checked} 个（全部 Markdown）")


def _markdown_targets(text: str):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.findall(
        r"\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)", text
    )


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
