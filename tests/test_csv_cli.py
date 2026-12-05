import math
import os
import tempfile
import unittest

from doorforce.csvio import parse_csv, results_to_csv, split_rows
from doorforce.check import check_door
from doorforce.jsnum import fixed1, num_str, parse_number
from doorforce import units
from tests.helpers import cli

HEAD = "id,units,width,height,handle_offset,closer_moment,closer_force,dp,limit\n"


class CsvTest(unittest.TestCase):
    def test_split_handles_quotes_crlf_bom_and_blank_lines(self):
        rows = split_rows('﻿a,"b,c"\r\n\r\n"x ""y""",z\r\n')
        self.assertEqual(rows, [["a", "b,c"], ['x "y"', "z"]])

    def test_empty_text_raises(self):
        for text in ("", "\n\n", " , \n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_csv(text)

    def test_missing_header_columns_named(self):
        with self.assertRaises(ValueError) as cm:
            parse_csv("id,units\nA,SI\n")
        self.assertIn("width, height, handle_offset", str(cm.exception))

    def test_us_row_converts_once_to_si(self):
        d = parse_csv(HEAD + "A,us,36,84,3,,10,0.35,5\n")[0]
        self.assertAlmostEqual(d.width_m, 36 * units.IN)
        self.assertAlmostEqual(d.closer_n, 10 * units.LBF)
        self.assertAlmostEqual(d.dp_pa, 0.35 * units.INH2O)
        self.assertAlmostEqual(d.limit, 5 * units.LBF)

    def test_header_order_case_and_extra_columns_do_not_matter(self):
        text = "LIMIT,Dp,closer_force,closer_moment,handle_offset,height,width,UNITS,id,extra\nADA2010-INT,0,,10,0.076,2.1,0.9,si,Z,x\n"
        d = parse_csv(text)[0]
        self.assertEqual((d.id, d.width_m, d.closer_nm, d.limit), ("Z", 0.9, 10.0, "ADA2010-INT"))

    def test_bad_units_gives_check_row(self):
        r = check_door(parse_csv(HEAD + "A,XX,0.9,2.1,0.07,10,,0,ADA2010-INT\n")[0])
        self.assertEqual(r.status, "CHECK")
        self.assertEqual(r.findings[0].message, "units must be SI or US")

    def test_short_row_is_padded_with_empty_cells(self):
        r = check_door(parse_csv(HEAD + "A,SI,0.9\n")[0])
        self.assertEqual(r.status, "CHECK")

    def test_results_csv_quotes_and_precision(self):
        rows = parse_csv(HEAD + '"A,1",SI,0.914,2.134,0.076,15,,0,ADA2010-INT\n')
        out = results_to_csv([check_door(rows[0])])
        self.assertTrue(out.startswith("id,status,closer_n"))
        self.assertIn('"A,1",PASS,17.89976133651551,0,17.89976133651551,22.2411080763025,', out)
        self.assertTrue(out.endswith("\n"))


class JsNumberTest(unittest.TestCase):
    def test_parse_number_forms(self):
        self.assertEqual(parse_number("0x10"), 16.0)
        self.assertEqual(parse_number("1e1"), 10.0)
        self.assertEqual(parse_number(".5"), 0.5)
        self.assertEqual(parse_number("-Infinity"), -math.inf)
        for bad in ("abc", "1_0", "1,5", "nan", "--1", "1e"):
            self.assertTrue(math.isnan(parse_number(bad)), bad)

    def test_num_str_matches_javascript(self):
        cases = {15.0: "15", 0.5: "0.5", 1e21: "1e+21", 1e-7: "1e-7", 1.5e-7: "1.5e-7", 123456789012345680000.0: "123456789012345680000",
                 0.000001: "0.000001", -2.5: "-2.5", 0.0: "0", math.inf: "Infinity"}
        for x, s in cases.items():
            self.assertEqual(num_str(x), s)

    def test_fixed1_rounds_half_away_from_zero(self):
        self.assertEqual(fixed1(0.25), "0.3")
        self.assertEqual(fixed1(-0.25), "-0.3")
        self.assertEqual(fixed1(-0.04), "0.0")
        self.assertEqual(fixed1(17.8997), "17.9")
        self.assertEqual(fixed1(math.inf), "Infinity")


class CliTest(unittest.TestCase):
    def test_demo_default_file_exits_0_with_summary(self):
        code, out, _ = cli("demo")
        self.assertEqual(code, 0)
        self.assertIn("Summary: PASS 2, OVER 3, NOCLOSE 1, CHECK 3", out)
        self.assertTrue(out.rstrip().endswith("A qualified person must measure the door and decide."))

    def test_missing_file_exits_2(self):
        code, out, err = cli("demo", "no-such-file.csv")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("demo: cannot use no-such-file.csv: "))

    def test_empty_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "empty.csv")
            open(path, "w").close()
            code, _, err = cli("demo", path)
        self.assertEqual(code, 2)
        self.assertIn("CSV is empty", err)

    def test_header_only_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "head.csv")
            with open(path, "w") as fh:
                fh.write(HEAD)
            code, _, err = cli("demo", path)
        self.assertEqual(code, 2)
        self.assertIn("no data rows", err)

    def test_bad_header_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.csv")
            with open(path, "w") as fh:
                fh.write("a,b\n1,2\n")
            code, _, err = cli("demo", path)
        self.assertEqual(code, 2)
        self.assertIn("CSV header missing columns", err)

    def test_no_command_and_wrong_command_exit_2(self):
        for args in ([], ["report"], ["--help"]):
            with self.subTest(args=args):
                code, out, err = cli(*args)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("usage: python -m doorforce demo", err)

    def test_bad_values_in_file_still_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.csv")
            with open(path, "w") as fh:
                fh.write(HEAD + "A,SI,x,2.1,0.07,10,,0,ADA2010-INT\n")
            code, out, _ = cli("demo", path)
        self.assertEqual(code, 0)
        self.assertIn("Summary: PASS 0, OVER 0, NOCLOSE 0, CHECK 1", out)
