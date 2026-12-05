import math
import unittest

from doorforce import force, units
from doorforce.limits import LIMITS, resolve_limit
from tests.helpers import door


class UnitsTest(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(units.LBF, 4.4482216152605)
        self.assertEqual(units.INH2O, 249.08891)

    def test_si_factor_is_one(self):
        self.assertEqual(units.factor("length", "SI"), 1.0)

    def test_us_factor_and_round_trip(self):
        self.assertEqual(units.factor("force", "US"), units.LBF)
        self.assertAlmostEqual(units.from_si(5 * units.LBF, "force", "US"), 5.0, places=12)

    def test_unknown_system_raises(self):
        with self.assertRaises(ValueError):
            units.factor("length", "XX")


class ForceTest(unittest.TestCase):
    def test_closer_force_from_moment(self):
        self.assertAlmostEqual(force.closer_force(door(closer_nm=15)), 15 / (0.914 - 0.076))

    def test_closer_force_from_force(self):
        self.assertEqual(force.closer_force(door(closer_n=45.0)), 45.0)

    def test_pressure_force_formula(self):
        d = door(dp_pa=85.0)
        area = 0.914 * 2.134
        self.assertAlmostEqual(force.pressure_force(d), 0.914 * area * 85 / (2 * 0.838))

    def test_total_is_sum(self):
        d = door(closer_n=45.0, dp_pa=85.0)
        self.assertEqual(force.total_force(d), 45.0 + force.pressure_force(d))

    def test_max_pressure_reaches_limit(self):
        d = door(closer_n=45.0)
        dp = force.max_pressure(d, 133.4)
        self.assertAlmostEqual(force.total_force(door(closer_n=45.0, dp_pa=dp)), 133.4)

    def test_max_pressure_zero_when_closer_reaches_limit(self):
        self.assertEqual(force.max_pressure(door(closer_n=50.0), 50.0), 0.0)

    def test_us_form_with_k_5_2_agrees_within_a_tenth_percent(self):
        # US form: F = (5.2 * A * dp) / (W - d) in lbf, with A in ft2, dp in inch of water, W and d in inches.
        w_in, h_in, d_in, dp_inh2o = 36.0, 84.0, 3.0, 0.35
        si = door(width_m=w_in * units.IN, height_m=h_in * units.IN, handle_offset_m=d_in * units.IN,
                  dp_pa=dp_inh2o * units.INH2O)
        area_ft2 = w_in * h_in / 144
        us_lbf = 5.2 * area_ft2 * dp_inh2o * w_in / (2 * (w_in - d_in))
        self.assertLess(abs(force.pressure_force(si) / units.LBF / us_lbf - 1), 0.001)


class LimitsTest(unittest.TestCase):
    def test_preset_values_in_newtons(self):
        self.assertAlmostEqual(resolve_limit("ADA2010-INT").limit_n, 22.2411080763025)
        self.assertAlmostEqual(resolve_limit("NFPA101-EXISTING").limit_n, 222.411080763025)

    def test_four_presets(self):
        self.assertEqual(sorted(LIMITS), ["ADA2010-INT", "CODE-FULL-OPEN", "CODE-SET-MOTION", "NFPA101-EXISTING"])

    def test_custom_number_is_newtons(self):
        r = resolve_limit(30.0)
        self.assertEqual((r.id, r.limit_n), ("CUSTOM", 30.0))

    def test_bad_numbers_and_names(self):
        for v in (0.0, -1.0, math.inf, math.nan, "", None, "nope"):
            with self.subTest(v=v):
                self.assertIsNone(resolve_limit(v))
