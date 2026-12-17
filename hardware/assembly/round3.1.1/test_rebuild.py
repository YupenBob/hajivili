"""在全新目录从 R3 重建，核对全部归档字节和每个成员。NOT FOR FABRICATION。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import manual
import pack
from export import generate
from guides import HERE
from verify import verify


class RebuildTests(unittest.TestCase):
    def test_rebuild(self):
        original = HERE / "results"
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            generate(out)
            verify(out, record=True)
            html = out / manual.MANUAL
            html.write_text(manual.build(out), encoding="utf8")
            pack.formal(out, html, check=False)
            pack.aliases(out, check=False)
            for suffix, count in (("FORMAL", 16), ("QUICK", 3)):
                name = f"R3.1.1-{suffix}.zip"
                with ZipFile(original / name) as old, ZipFile(out / name) as new:
                    self.assertEqual(old.namelist(), new.namelist())
                    self.assertEqual(len(old.namelist()), count)
                    changed = [n for n in old.namelist() if old.read(n) != new.read(n)]
                    print(name, "different members", len(changed), "/", count, changed, flush=True)
                    self.assertEqual(changed, [])
                self.assertTrue((original / name).read_bytes() == (out / name).read_bytes(), name)
            for path in out.rglob("*.dxf"):
                expected = original / path.relative_to(out)
                self.assertTrue(path.read_bytes() == expected.read_bytes(), expected)


if __name__ == "__main__":
    unittest.main()
