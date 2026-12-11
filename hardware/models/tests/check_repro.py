#!/usr/bin/env python3
"""整库重生成并和仓库版本逐 STEP 比较。忽略文件头时间戳。"""

import subprocess
import sys
import tempfile
from pathlib import Path

from check_models import Audit, DEFAULT_BASE, load_json, step_paths


def main():
    base = DEFAULT_BASE
    reference = load_json(base / "manifest.json")
    with tempfile.TemporaryDirectory(prefix="hajivili-models-") as temp:
        out = Path(temp)
        subprocess.run([sys.executable, str(base / "src/build_all.py"), "--out", temp],
                       check=True, timeout=1800)
        subprocess.run([sys.executable, str(base / "tests/check_models.py"), "--base", temp],
                       check=True, timeout=1800, stdout=subprocess.DEVNULL)
        generated = load_json(out / "manifest.json")
        ref_paths = {p for e in reference["components"] for p in step_paths(e)}
        new_paths = {p for e in generated["components"] for p in step_paths(e)}
        audit = Audit(out)
        audit.check(ref_paths == new_paths, "全部 STEP/包络/实例文件路径可复现")
        committed = Audit(base)
        for path in sorted(ref_paths & new_paths):
            audit.compare(audit.read(path), committed.read(path), f"{path} 实体边界、质心、体积及拓扑一致")
        for ref, other in ((reference, base), (generated, out)):
            ref.pop("source_commit")
            for entry in ref["components"]:
                entry["source_paths"] = [(other/p).resolve() for p in entry["source_paths"]]
        audit.check(reference == generated, "manifest 几何、工况及来源记录可复现")
        print(f"复现结论: {len(ref_paths)} 个 STEP 对比，{len(audit.errors)+len(committed.errors)} 失败")
        return bool(audit.errors or committed.errors)


if __name__ == "__main__":
    sys.exit(main())
