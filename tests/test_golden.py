import unittest

from doorforce.check import check_door
from doorforce.csvio import parse_csv, results_to_csv
from doorforce.report import render
from tests.helpers import cli, jsonable, read_json, read_text

CASES = ["clean", "defects", "edge"]


def run_case(name):
    path = "golden/%s.input.csv" % name
    return path, [check_door(d) for d in parse_csv(read_text(path))]


class GoldenTest(unittest.TestCase):
    def test_json_results_equal_golden(self):
        for name in CASES:
            with self.subTest(case=name):
                _, results = run_case(name)
                got = [jsonable(r) for r in results]
                self.assertEqual(got, read_json("golden", name + ".results.json"))

    def test_report_text_equal_golden(self):
        for name in CASES:
            with self.subTest(case=name):
                path, results = run_case(name)
                self.assertEqual("\n".join(render(path, results)) + "\n", read_text("golden", name + ".report.txt"))

    def test_results_csv_equal_golden(self):
        for name in CASES:
            with self.subTest(case=name):
                _, results = run_case(name)
                self.assertEqual(results_to_csv(results), read_text("golden", name + ".results.csv"))

    def test_clean_case_has_only_pass(self):
        _, results = run_case("clean")
        self.assertEqual({r.status for r in results}, {"PASS"})

    def test_defects_case_status_mix(self):
        _, results = run_case("defects")
        self.assertEqual([r.status for r in results],
                         ["PASS", "OVER", "PASS", "OVER", "OVER", "NOCLOSE", "CHECK", "CHECK", "CHECK"])

    def test_edge_case_row_count(self):
        _, results = run_case("edge")
        self.assertEqual(len(results), 14)

    def test_cli_output_equals_golden(self):
        for name in CASES:
            with self.subTest(case=name):
                code, out, _ = cli("demo", "golden/%s.input.csv" % name)
                self.assertEqual(code, 0)
                self.assertEqual(out, read_text("golden", name + ".report.txt"))

    def test_sample_file_equals_defects_input(self):
        self.assertEqual(read_text("samples", "doors.csv"), read_text("golden", "defects.input.csv"))
