"""仅为合成反例和内存内文件变异。无试切、机端或实物结果。"""

import unittest
from importlib.metadata import PackagePath
from unittest.mock import patch

from flip import blank, check
from guides import HERE
from header_guard import PINNED, check_dependency, check_header
from verify import parse, signature


def fixture():
    record = blank()
    record.update(
        stock_id="synthetic",
        reviewer="synthetic",
        approved_limit_mm=0.1,
        measurement_uncertainty_mm=0.01,
    )
    for row in record["controls"]:
        for face in ("front", "back"):
            row[face + "_mm"] = list(row[face + "_nominal"])
    return record


class FlipTests(unittest.TestCase):
    def test_nominal_review_only(self):
        self.assertEqual(check(fixture())["decision"], "REVIEW_ONLY")
        self.assertEqual(check(fixture())["max_error_mm"], 0.01)

    def test_missing_or_invalid(self):
        for record in [None, blank(), {}, [], {"controls": []}]:
            self.assertEqual(check(record)["decision"], "STOP")
        for key, value in [
            ("stock_id", None),
            ("reviewer", " "),
            ("unit", "inch"),
            ("approved_limit_mm", 0.11),
            ("approved_limit_mm", False),
            ("measurement_uncertainty_mm", -0.1),
            ("measurement_uncertainty_mm", float("nan")),
            ("controls", fixture()["controls"][:-1]),
        ]:
            with self.subTest(key=key, value=value):
                record = fixture()
                record[key] = value
                self.assertEqual(check(record)["decision"], "STOP")

    def test_station_errors(self):
        for key, value in [
            ("id", 2),
            ("front_nominal", [4, 4]),
            ("back_mm", [4, 418]),
            ("front_mm", [None, 418]),
            ("front_mm", [4, float("inf")]),
            ("back_mm", [419]),
            ("front_mm", [True, 418]),
        ]:
            with self.subTest(key=key, value=value):
                record = fixture()
                record["controls"][0][key] = value
                self.assertEqual(check(record)["decision"], "STOP")

    def test_mutual_error_despite_small_individual_offsets(self):
        d = fixture()
        row = d["controls"][-1]
        row["front_mm"][0] += 0.06
        row["back_mm"][0] += 0.06
        self.assertAlmostEqual(check(d)["max_error_mm"], 0.13)
        self.assertEqual(check(d)["decision"], "STOP")

    def test_common_shift_no_fit(self):
        d = fixture()
        for row in d["controls"]:
            row["front_mm"][1] += 0.11
            row["back_mm"][1] += 0.11
        self.assertEqual(check(d)["decision"], "STOP")

    def test_one_diagonal_outlier_with_uncertainty(self):
        d = fixture()
        d["controls"][3]["front_mm"] = [4.06, 4.07]
        self.assertEqual(check(d)["decision"], "STOP")
        d["measurement_uncertainty_mm"] = 0
        self.assertEqual(check(d)["decision"], "REVIEW_ONLY")


class HeaderTests(unittest.TestCase):
    def test_tampered_source(self):
        original = PackagePath.read_binary
        for path in PINNED:

            def corrupted(item, target=path):
                data = original(item)
                return data + b"!" if str(item) == target else data

            with (
                self.subTest(path=path),
                patch.object(PackagePath, "read_binary", corrupted),
                self.assertRaisesRegex(ValueError, "摘要异常"),
            ):
                check_dependency()

    def test_all_raw_headers(self):
        paths = sorted((HERE / "results").rglob("*.dxf"))
        self.assertEqual(len(paths), 7)
        for path in paths:
            with self.subTest(name=path.name):
                check_header(path.read_bytes(), path.name)

    def test_header_defects_before_parser_defaults(self):
        # 仅在内存构造反例。错误变量、丢项、重复、组码/值错误和额外变量均须失败。
        name = "R3.1.1-DESIGN-BACK.dxf"
        data = (HERE / "results" / "formal" / "design" / name).read_bytes()
        field = b"  9\n$LIGHTGLYPHDISPLAY\n280\n1\n"
        before, found, after = data.partition(field)
        self.assertEqual(found, field)
        for bad in (
            b"  9\n$LIGHTG" + b"Yulsoh" + b"HDISPLAY\n280\n1\n",
            b"",
            field * 2,
            b"  9\n$LIGHTGLYPHDISPLAY\n 70\n1\n",
            b"  9\n$LIGHTGLYPHDISPLAY\n280\n0\n",
            field + b"  9\n$UNEXPECTED\n280\n1\n",
        ):
            with self.subTest(tag=bad), self.assertRaisesRegex(ValueError, "HEADER"):
                parse(before + bad + after, name, design=True)


class CutTests(unittest.TestCase):
    name = "R3.1.1-CUT-FRONT.dxf"
    data = (HERE / "results" / "formal" / "machine" / name).read_bytes()

    def test_layer_or_scale_substitution(self):
        for old, new in [
            (b"CUT_OUTER", b"ENGRAVE_ASSEMBLY"),
            (b"CUT_INNER", b"REF_DIM"),
            (b"AC1024", b"AC1027"),
        ]:
            with self.subTest(replacement=new), self.assertRaises(AssertionError):
                parse(self.data.replace(old, new), self.name)

    def test_cut_rejects_fill_text_and_open_loop(self):
        doc, _ = parse(self.data, self.name)
        ms = doc.modelspace()
        attr = {"layer": "CUT_OUTER"}
        for entity in [
            ms.add_hatch(dxfattribs=attr),
            ms.add_solid([(1, 1), (1, 2), (2, 2), (2, 1)], dxfattribs=attr),
            ms.add_text("not a contour", dxfattribs=attr),
            ms.add_lwpolyline([(1, 1), (1, 2), (2, 2)], close=False, dxfattribs=attr),
            ms.add_lwpolyline([(1, 1), (2, 2), (1, 2), (2, 1)], close=True, dxfattribs=attr),
        ]:
            entity.dxf.color = 256
            with self.subTest(entity=entity.dxftype()), self.assertRaises(AssertionError):
                signature(entity)


if __name__ == "__main__":
    unittest.main()
