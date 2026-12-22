"""check_repo.py 的最小回归测试。

用法:
    python3 -m unittest discover -s tests -p 'test_*.py'

每个用例在临时目录复制仓库后注入一个错误，检查脚本必须以非零退出。
不依赖第三方库；不修改工作仓库。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class CheckRepoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="haji-check-test-"))
        self.repo = self.tmp / "repo"
        shutil.copytree(
            REPO,
            self.repo,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".agents"),
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_check(self) -> tuple[int, str]:
        result = subprocess.run(
            ["python3", "tools/check_repo.py"],
            cwd=self.repo,
            capture_output=True,
            text=True,
        )
        return result.returncode, result.stdout

    def load_json(self, rel: str):
        return json.loads((self.repo / rel).read_text(encoding="utf-8"))

    def save_json(self, rel: str, data) -> None:
        (self.repo / rel).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def test_baseline_passes(self) -> None:
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("0 错误", out)

    def test_duplicate_component_id_fails(self) -> None:
        data = self.load_json("hardware/components.json")
        data["components"].append(dict(data["components"][0]))
        self.save_json("hardware/components.json", data)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("ID 重复", out)

    def test_measured_must_use_s09(self) -> None:
        data = self.load_json("hardware/components.json")
        for comp in data["components"]:
            if comp["id"] == "M01":
                comp["dims"]["length"].update(
                    status="measured", source="S08 手稿", basis="test"
                )
        self.save_json("hardware/components.json", data)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("S09", out)

    def test_measured_with_s09_passes(self) -> None:
        data = self.load_json("hardware/components.json")
        for comp in data["components"]:
            if comp["id"] == "M01":
                comp["dims"]["length"].update(
                    status="measured",
                    source="S09 实测 2026-12-20",
                    basis="test",
                )
        self.save_json("hardware/components.json", data)
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_reserved_gpio_fails(self) -> None:
        data = self.load_json("hardware/gpio-map.json")
        data["esp32_gpio"]["4"] = "LED_R"
        self.save_json("hardware/gpio-map.json", data)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("保留", out)

    def test_empty_photo_index_fails(self) -> None:
        (self.repo / "hardware/photo-index.json").write_text("{}", encoding="utf-8")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("photo-index", out)

    def test_broken_relative_link_fails(self) -> None:
        readme = self.repo / "README.md"
        readme.write_text(
            readme.read_text(encoding="utf-8")
            + "\n[broken](<docs/no-such-file.md>)\n",
            encoding="utf-8",
        )
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("链接目标不存在", out)


if __name__ == "__main__":
    unittest.main()
