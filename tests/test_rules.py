import math
import unittest

from doorforce.check import check_door, describe
from tests.helpers import door


def ids(r):
    return [f.id for f in r.findings]


class RuleTest(unittest.TestCase):
    def test_dfc001_fires_above_limit(self):
        r = check_door(door(closer_nm=22))
        self.assertEqual(r.status, "OVER")
        self.assertIn("DFC001", ids(r))

    def test_dfc001_silent_below_limit(self):
        self.assertNotIn("DFC001", ids(check_door(door(closer_nm=15))))

    def test_dfc002_fires_inside_ten_percent(self):
        r = check_door(door(closer_nm=17.5))
        self.assertEqual((r.status, ids(r)), ("PASS", ["DFC002"]))

    def test_dfc002_fires_when_force_equals_limit(self):
        r = check_door(door(closer_n=20.0, limit=20.0, width_m=0.9, height_m=2.1, handle_offset_m=0.07))
        self.assertIn("DFC002", ids(r))
        self.assertEqual(r.status, "PASS")

    def test_dfc002_silent_far_below_limit(self):
        self.assertNotIn("DFC002", ids(check_door(door(closer_nm=10))))

    def test_dfc003_fires_when_force_not_positive(self):
        r = check_door(door(closer_nm=0.0, dp_pa=-60.0, limit="CODE-SET-MOTION"))
        self.assertEqual(r.status, "NOCLOSE")
        self.assertEqual(ids(r), ["DFC003", "DFC005"])

    def test_dfc003_silent_for_positive_force(self):
        self.assertNotIn("DFC003", ids(check_door(door(closer_nm=10))))

    def test_dfc004_fires_when_closer_reaches_limit(self):
        r = check_door(door(closer_nm=22))
        self.assertIn("DFC004", ids(r))
        self.assertEqual(r.max_dp_pa, 0.0)

    def test_dfc004_silent_when_margin_left(self):
        self.assertNotIn("DFC004", ids(check_door(door(closer_nm=10))))

    def test_dfc005_fires_for_negative_pressure(self):
        self.assertIn("DFC005", ids(check_door(door(closer_nm=15, dp_pa=-5.0))))

    def test_dfc005_silent_for_zero_and_positive(self):
        self.assertNotIn("DFC005", ids(check_door(door(closer_nm=15, dp_pa=5.0))))
        self.assertNotIn("DFC005", ids(check_door(door(closer_nm=15))))

    def test_dfc006_fires_for_full_open_preset(self):
        self.assertIn("DFC006", ids(check_door(door(closer_n=40.0, limit="CODE-FULL-OPEN"))))

    def test_dfc006_silent_for_other_presets(self):
        self.assertNotIn("DFC006", ids(check_door(door(closer_n=40.0, limit="CODE-SET-MOTION"))))

    def test_inp001_offset_zero_and_half_width(self):
        for d in (0.0, -0.1, 0.457, 0.5):
            with self.subTest(offset=d):
                r = check_door(door(closer_nm=10, handle_offset_m=d))
                self.assertEqual((r.status, ids(r)), ("CHECK", ["INP001"]))

    def test_inp001_silent_just_below_half_width(self):
        self.assertNotIn("INP001", ids(check_door(door(closer_nm=10, handle_offset_m=0.456))))

    def test_inp002_bad_width_height_dp(self):
        for kw in ({"width_m": None}, {"height_m": 0.0}, {"width_m": math.nan}, {"dp_pa": math.inf}):
            with self.subTest(**kw):
                self.assertIn("INP002", ids(check_door(door(closer_nm=10, **kw))))

    def test_inp003_both_none_negative(self):
        for kw in ({"closer_nm": 5.0, "closer_n": 5.0}, {}, {"closer_nm": -1.0}, {"closer_n": math.nan}):
            with self.subTest(**kw):
                self.assertIn("INP003", ids(check_door(door(**kw))))

    def test_inp004_unknown_and_missing_limit(self):
        r = check_door(door(closer_nm=10, limit="ADA2099"))
        self.assertEqual(r.findings[0].message, "unknown or missing limit: ADA2099")
        self.assertEqual(check_door(door(closer_nm=10, limit="")).findings[0].message,
                         "unknown or missing limit: ")
        self.assertIn("INP004", ids(check_door(door(closer_nm=10, limit=0.0))))

    def test_inp005_is_warning_and_still_calculated(self):
        r = check_door(door(closer_nm=5, width_m=0.5))
        self.assertEqual((r.status, ids(r)), ("PASS", ["INP005"]))
        self.assertIsNotNone(r.total_n)

    def test_inp005_silent_inside_range(self):
        self.assertNotIn("INP005", ids(check_door(door(closer_nm=10))))

    def test_check_row_has_no_force_values(self):
        r = check_door(door(handle_offset_m=0.0, closer_nm=10))
        self.assertIsNone(r.total_n)
        self.assertIsNone(r.margin_n)

    def test_preset_name_is_trimmed_and_case_insensitive(self):
        self.assertEqual(check_door(door(closer_nm=10, limit=" ada2010-int ")).limit_id, "ADA2010-INT")

    def test_describe_pass_and_over(self):
        self.assertEqual(describe(check_door(door(closer_nm=15))),
                         "Force at handle 17.9 N (4.0 lbf). Limit 22.2 N (ADA2010-INT). Below the limit by 4.3 N.")
        self.assertTrue(describe(check_door(door(closer_nm=22))).endswith("Above the limit by 4.0 N."))

    def test_describe_check(self):
        r = check_door(door(handle_offset_m=0.0, closer_nm=10))
        self.assertEqual(describe(r),
                         "Input error: INP001 handle offset must be between 0 and half the width.")


if __name__ == "__main__":
    unittest.main()
