#!/usr/bin/env python3
"""Independent verification tests for AS568/ISO 3601 open datasets and SI groove calculator."""

import csv
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from groove_calculator import GlandInput, evaluate_gland


class TestOpenORingRepo(unittest.TestCase):
    def test_as568_394_rows_geometry_integrity(self):
        with (ROOT / "data" / "as568_dimensions_si.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 394)
        for r in rows:
            id_mm = float(r["id_mm"])
            cs_mm = float(r["cs_mm"])
            od_mm = float(r["od_mm"])
            self.assertAlmostEqual(od_mm, id_mm + 2.0 * cs_mm, places=2, msg=f"OD mismatch on {r['designation']}")
            id_in = float(r["id_in"])
            cs_in = float(r["cs_in"])
            od_in = float(r["od_in"])
            self.assertAlmostEqual(od_in, id_in + 2.0 * cs_in, places=4, msg=f"Inch OD mismatch on {r['designation']}")

    def test_iso3601_metric_rows_integrity(self):
        data = json.loads((ROOT / "data" / "iso3601_metric_common_si.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(data["count"], 80)
        for r in data["rows"]:
            self.assertAlmostEqual(r["od_mm"], r["id_mm"] + 2.0 * r["cs_mm"], places=2)

    def test_as568_214_compact_vs_widened_case_study(self):
        # Case A: Compact groove at ambient
        ambient = evaluate_gland(GlandInput(24.99, 3.53, 25.50, 2.80, 4.20, delta_temp_k=0.0, fluid_swell_pct=0.0))
        self.assertAlmostEqual(ambient.stretch_pct, 2.04, places=2)
        self.assertAlmostEqual(ambient.squeeze_pct, 19.9, places=1)
        self.assertAlmostEqual(ambient.ambient_fill_pct, 83.2, places=1)
        self.assertEqual(ambient.status, "SCREENING_OK")

        # Case B: Compact groove hot + 15% fluid swell -> hydrostatic overfill (>100%)
        overfill = evaluate_gland(GlandInput(24.99, 3.53, 25.50, 2.80, 4.20, delta_temp_k=100.0, linear_cte_per_k=1.8e-4, fluid_swell_pct=15.0))
        self.assertGreaterEqual(overfill.service_fill_pct, 100.0)
        self.assertEqual(overfill.status, "CRITICAL_REVIEW")

        # Case C: ISO-style widened groove (4.80 mm) restores void margin (<90%)
        widened = evaluate_gland(GlandInput(24.99, 3.53, 25.50, 2.80, 4.80, delta_temp_k=100.0, linear_cte_per_k=1.8e-4, fluid_swell_pct=15.0))
        self.assertLess(widened.service_fill_pct, 90.0)
        self.assertEqual(widened.status, "SCREENING_OK")

    def test_zero_third_party_trademarks(self):
        banned = ["viton", "kalrez", "teflon", "chemraz", "aflas", "simriz", "perlast", "dupont", "chemours"]
        for p in ROOT.rglob("*"):
            if p.is_file() and p.suffix in {".md", ".json", ".jsonld", ".html", ".cff", ".csv", ".py"} and p.name != "test_groove_calculator.py":
                txt = p.read_text(encoding="utf-8").lower()
                for b in banned:
                    self.assertNotIn(b, txt, f"Found trademark term {b} in {p.name}")


if __name__ == "__main__":
    unittest.main()
