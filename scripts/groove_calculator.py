#!/usr/bin/env python3
"""Zero-dependency SI metric O-ring gland geometry & fill-margin calculator.

Implements first-pass screening equations aligned with ISO 3601-2 conventions:
- Installation ID stretch (%)
- Stretch-adjusted effective cross-section (mm)
- Radial / axial compression (squeeze %)
- Ambient and hot/swollen gland fill ratio (%)
- Conservative engineering flags (not a substitute for ISO 3601-2 tolerance stack-up or assembly test)

Reference: https://oxxring.com/pages/o-ring-groove-design-calculator
License: MIT
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class GlandInput:
    oring_id_mm: float
    oring_cs_mm: float
    groove_root_id_mm: float
    groove_depth_mm: float
    groove_width_mm: float
    delta_temp_k: float = 0.0
    linear_cte_per_k: float = 1.8e-4
    fluid_swell_pct: float = 0.0
    duty: str = "static_radial"  # static_radial | dynamic_radial | static_face


@dataclass(frozen=True)
class GlandResult:
    stretch_pct: float
    effective_cs_mm: float
    squeeze_pct: float
    oring_area_mm2: float
    gland_area_mm2: float
    ambient_fill_pct: float
    thermal_vol_expansion_pct: float
    service_fill_pct: float
    warnings: list[str]
    status: str


def evaluate_gland(inp: GlandInput) -> GlandResult:
    if inp.oring_id_mm <= 0 or inp.oring_cs_mm <= 0:
        raise ValueError("O-ring ID and cross-section must be positive.")
    if inp.groove_depth_mm <= 0 or inp.groove_width_mm <= 0:
        raise ValueError("Groove depth and width must be positive.")

    stretch_pct = ((inp.groove_root_id_mm - inp.oring_id_mm) / inp.oring_id_mm) * 100.0
    effective_cs_mm = inp.oring_cs_mm * (1.0 - 0.5 * (max(stretch_pct, 0.0) / 100.0))
    squeeze_pct = ((effective_cs_mm - inp.groove_depth_mm) / effective_cs_mm) * 100.0

    oring_area_mm2 = (math.pi / 4.0) * (inp.oring_cs_mm ** 2)
    gland_area_mm2 = inp.groove_width_mm * inp.groove_depth_mm
    ambient_fill_pct = (oring_area_mm2 / gland_area_mm2) * 100.0

    thermal_vol_expansion_pct = 3.0 * inp.linear_cte_per_k * inp.delta_temp_k * 100.0
    service_fill_pct = ambient_fill_pct * (1.0 + (thermal_vol_expansion_pct + inp.fluid_swell_pct) / 100.0)

    warnings: list[str] = []
    if stretch_pct > 5.0:
        warnings.append(f"HIGH_STRETCH: {stretch_pct:.2f}% exceeds conservative 5% static guideline.")
    elif stretch_pct < 0.0:
        warnings.append(f"NEGATIVE_STRETCH: O-ring ID ({inp.oring_id_mm} mm) exceeds groove root ({inp.groove_root_id_mm} mm).")

    min_sq, max_sq = (10.0, 18.0) if inp.duty == "dynamic_radial" else (15.0, 25.0)
    if squeeze_pct < min_sq:
        warnings.append(f"LOW_SQUEEZE: {squeeze_pct:.1f}% below typical {min_sq:.0f}-{max_sq:.0f}% target for {inp.duty}.")
    elif squeeze_pct > max_sq:
        warnings.append(f"HIGH_SQUEEZE: {squeeze_pct:.1f}% above typical {min_sq:.0f}-{max_sq:.0f}% target for {inp.duty}.")

    if service_fill_pct >= 100.0:
        warnings.append(f"GLAND_OVERFILL_LOCK: service fill {service_fill_pct:.1f}% >= 100% (hydrostatic lock / forced extrusion risk).")
    elif service_fill_pct > 90.0:
        warnings.append(f"TIGHT_SERVICE_FILL: service fill {service_fill_pct:.1f}% leaves <10% void margin.")

    status = "CRITICAL_REVIEW" if any(w.startswith("GLAND_OVERFILL") or w.startswith("LOW_SQUEEZE") for w in warnings) else ("CAUTION" if warnings else "SCREENING_OK")
    return GlandResult(
        stretch_pct=round(stretch_pct, 2),
        effective_cs_mm=round(effective_cs_mm, 3),
        squeeze_pct=round(squeeze_pct, 1),
        oring_area_mm2=round(oring_area_mm2, 3),
        gland_area_mm2=round(gland_area_mm2, 3),
        ambient_fill_pct=round(ambient_fill_pct, 1),
        thermal_vol_expansion_pct=round(thermal_vol_expansion_pct, 2),
        service_fill_pct=round(service_fill_pct, 1),
        warnings=warnings,
        status=status,
    )


def main() -> None:
    p = argparse.ArgumentParser(description="SI Metric O-Ring Gland Screening Calculator")
    p.add_argument("--id", type=float, required=True, help="O-ring nominal inside diameter (mm)")
    p.add_argument("--cs", type=float, required=True, help="O-ring nominal cross-section (mm)")
    p.add_argument("--root", type=float, required=True, help="Groove root diameter (mm)")
    p.add_argument("--depth", type=float, required=True, help="Radial groove depth H (mm)")
    p.add_argument("--width", type=float, required=True, help="Groove width G (mm)")
    p.add_argument("--dt", type=float, default=0.0, help="Temperature rise above ambient (K)")
    p.add_argument("--cte", type=float, default=1.8e-4, help="Elastomer linear CTE (1/K)")
    p.add_argument("--swell", type=float, default=0.0, help="Expected fluid volume swell (%)")
    p.add_argument("--duty", default="static_radial", choices=["static_radial", "dynamic_radial", "static_face"])
    args = p.parse_args()
    res = evaluate_gland(GlandInput(
        oring_id_mm=args.id,
        oring_cs_mm=args.cs,
        groove_root_id_mm=args.root,
        groove_depth_mm=args.depth,
        groove_width_mm=args.width,
        delta_temp_k=args.dt,
        linear_cte_per_k=args.cte,
        fluid_swell_pct=args.swell,
        duty=args.duty,
    ))
    print(json.dumps(asdict(res), indent=2))


if __name__ == "__main__":
    main()
