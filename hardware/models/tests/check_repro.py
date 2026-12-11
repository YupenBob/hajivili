#!/usr/bin/env python3
"""复现性检查：把整库重新生成到临时目录，逐件比较几何结果。

用法（在 hardware/models 目录）：
    ../../.venv/bin/python tests/check_repro.py

比较项：元件 id 集合、body/material 包围盒（≤0.005 mm）、实体数、实体积（≤1e-3 mm³）。
STEP 头含时间戳，故不比较文件哈希；几何复算一致才是有意义的可复现证据。
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PY = sys.executable
BBOX_TOL = 0.005
VOL_TOL = 1e-3


def main() -> int:
    committed = BASE / "manifest.json"
    if not committed.is_file():
        print("[FAIL] 仓库内没有 manifest.json")
        return 1
    ref = json.loads(committed.read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        proc = subprocess.run(
            [PY, "build_all.py", "--out", str(tmp), "--no-preview"],
            cwd=BASE / "src",
            capture_output=True,
            text=True,
            timeout=1800,
        )
        print(proc.stdout.strip()[-1500:])
        if proc.returncode != 0:
            print(proc.stderr[-3000:])
            print("[FAIL] 复现生成失败")
            return 1
        repro = json.loads((tmp / "manifest.json").read_text(encoding="utf-8"))

    errors: list[str] = []
    ref_ids = [e["id"] for e in ref["components"]]
    new_ids = [e["id"] for e in repro["components"]]
    if ref_ids != new_ids:
        errors.append(f"元件集合不一致: {ref_ids} vs {new_ids}")
    new_by_id = {e["id"]: e for e in repro["components"]}

    print(f"\n{'ID':<10} {'body bbox 复算差(mm)':>22} {'material bbox 差(mm)':>22} {'体积差(mm3)':>12}")
    for entry in ref["components"]:
        cid = entry["id"]
        other = new_by_id.get(cid)
        if not other:
            errors.append(f"{cid}: 复现结果缺失")
            continue
        for key, label in (("bbox_mm", "body"), ("material_bbox_mm", "material")):
            for fld in ("min", "max"):
                for i in range(3):
                    delta = abs(entry[key][fld][i] - other[key][fld][i])
                    if delta > BBOX_TOL:
                        errors.append(f"{cid}.{label}.{fld}[{i}] 差 {delta:.4f} mm")
        vol_a = entry["material_geometry_stats"]["total_solid_volume_mm3"]
        vol_b = other["material_geometry_stats"]["total_solid_volume_mm3"]
        if abs(vol_a - vol_b) > VOL_TOL:
            errors.append(f"{cid}: 体积差 {abs(vol_a - vol_b):.6f} mm3")
        if entry["geometry_stats"]["solid_count"] != other["geometry_stats"]["solid_count"]:
            errors.append(f"{cid}: body 实体数不一致")
        if entry["material_geometry_stats"]["solid_count"] != other["material_geometry_stats"]["solid_count"]:
            errors.append(f"{cid}: material 实体数不一致")
        print(
            f"{cid:<10} {max(abs(entry['bbox_mm']['min'][i]-other['bbox_mm']['min'][i]) for i in range(3)):>22.6f} "
            f"{max(abs(entry['material_bbox_mm']['min'][i]-other['material_bbox_mm']['min'][i]) for i in range(3)):>22.6f} "
            f"{abs(vol_a-vol_b):>12.6f}"
        )

    print()
    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        print("复现性检查失败")
        return 1
    print("复现性检查通过：全库在临时目录重新生成后，包围盒/实体数/体积一致。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
