#!/usr/bin/env python3
"""Independent verification tests for v1.1.0 ISO 3601-1 tolerance, dovetail, and cross-ref modules."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from dovetail_and_crossref import DovetailInput, evaluate_dovetail, find_nearest_standard_sizes
from iso3601_tolerance import (
    evaluate_iso3601_class_b,
    evaluate_squeeze_stackup,
    iso3601_class_b_cs_tolerance,
    iso3601_class_b_id_tolerance,
)


class TestV11EngineeringModules(unittest.TestCase):
    def test_iso3601_class_b_tolerances(self):
        # 25.00 mm ID x 3.55 mm CS
        res = evaluate_iso3601_class_b(25.00, 3.55)
        expected_id_tol = round((25.0 ** 0.95) * 0.009 + 0.11, 2)
        self.assertEqual(res.id_tolerance_mm, expected_id_tol)
        self.assertEqual(res.cs_tolerance_mm, 0.10)
        self.assertAlmostEqual(res.nominal_od_mm, 32.10, places=2)

        # Verify all 5 CS bracket boundaries
        self.assertEqual(iso3601_class_b_cs_tolerance(1.78), 0.08)
        self.assertEqual(iso3601_class_b_cs_tolerance(2.62), 0.09)
        self.assertEqual(iso3601_class_b_cs_tolerance(3.53), 0.10)
        self.assertEqual(iso3601_class_b_cs_tolerance(5.33), 0.13)
        self.assertEqual(iso3601_class_b_cs_tolerance(7.00), 0.15)
        with self.assertRaises(ValueError):
            iso3601_class_b_cs_tolerance(0.50)

    def test_worst_case_squeeze_stackup(self):
        # AS568-214 (3.53 mm CS) in 2.80 +0.05/-0.00 mm groove with 2% stretch
        st = evaluate_squeeze_stackup(3.53, 2.80, groove_depth_tol_plus_mm=0.05, groove_depth_tol_minus_mm=0.00, stretch_pct=2.0)
        self.assertGreater(st.max_squeeze_pct, st.nominal_squeeze_pct)
        self.assertLess(st.min_squeeze_pct, st.nominal_squeeze_pct)
        self.assertGreater(st.min_squeeze_pct, 12.0)
        self.assertEqual(st.status, "STACKUP_OK")

        # Shallow squeeze case triggers critical review
        low = evaluate_squeeze_stackup(1.78, 1.56, groove_depth_tol_plus_mm=0.08, stretch_pct=3.0)
        self.assertEqual(low.status, "CRITICAL_REVIEW")

    def test_dovetail_groove_geometry(self):
        # 60-deg undercut dovetail for 3.53 mm CS: 2.90 mm throat (~0.82*CS), 2.80 mm depth (~20.7% squeeze) -> ~77.7% fill (SCREENING_OK)
        ok = evaluate_dovetail(DovetailInput(oring_cs_mm=3.53, throat_width_mm=2.90, groove_depth_mm=2.80, wall_angle_deg=60.0))
        self.assertGreater(ok.bottom_width_mm, 6.00)
        self.assertAlmostEqual(ok.retention_ratio, 0.822, places=3)
        self.assertAlmostEqual(ok.face_squeeze_pct, 20.7, places=1)
        self.assertLess(ok.ambient_fill_pct, 85.0)
        self.assertEqual(ok.status, "SCREENING_OK")

        # Steeper 66-deg dovetail (2.82 mm throat, 2.75 mm depth) -> 88.0% ambient fill triggers tight-fill CAUTION
        tight = evaluate_dovetail(DovetailInput(oring_cs_mm=3.53, throat_width_mm=2.82, groove_depth_mm=2.75, wall_angle_deg=66.0))
        self.assertGreater(tight.ambient_fill_pct, 85.0)
        self.assertEqual(tight.status, "CAUTION")

        # Excess swell pushes dovetail past 95% fill -> CRITICAL_REVIEW
        hot = evaluate_dovetail(DovetailInput(oring_cs_mm=3.53, throat_width_mm=2.82, groove_depth_mm=2.75, wall_angle_deg=66.0, delta_temp_k=120.0, fluid_swell_pct=15.0))
        self.assertGreaterEqual(hot.service_fill_pct, 95.0)
        self.assertEqual(hot.status, "CRITICAL_REVIEW")

    def test_nearest_standard_crossref(self):
        # Query 25.0 x 3.53 -> AS568-214 (24.99 x 3.53) should rank #1
        res = find_nearest_standard_sizes(25.00, 3.53, top_n=5)
        self.assertEqual(len(res["matches"]), 5)
        self.assertEqual(res["matches"][0]["designation"], "AS568-214")
        self.assertIn("does NOT guarantee drop-in", res["engineering_disclaimer"])


if __name__ == "__main__":
    unittest.main()
