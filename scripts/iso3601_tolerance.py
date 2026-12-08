#!/usr/bin/env python3
"""ISO 3601-1 Class B O-ring dimensional tolerance and worst-case stack-up calculator.

Zero-dependency Python 3 module & CLI implementing:
- ISO 3601-1 Class B (general industrial) inside diameter (d1) tolerance equation:
    tol_d1 = +/- [(d1^0.95 * 0.009) + 0.11] mm (rounded to 0.01 mm)
- ISO 3601-1 Class B cross-section (d2) tolerance bands (0.80 < d2 <= 8.40 mm)
- Optional worst-case radial/axial squeeze stack-up against machined groove depth tolerance

Reference: https://oxxring.com/pages/size-guide
License: MIT
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass


CS_TOLERANCE_BANDS_CLASS_B: tuple[tuple[float, float, float], ...] = (
    (0.80, 2.25, 0.08),
    (2.25, 3.15, 0.09),
    (3.15, 4.50, 0.10),
    (4.50, 6.30, 0.13),
    (6.30, 8.40, 0.15),
)


@dataclass(frozen=True)
class ToleranceResult:
    standard: str
    nominal_id_mm: float
    id_tolerance_mm: float
    id_min_mm: float
    id_max_mm: float
    nominal_cs_mm: float
    cs_tolerance_mm: float
    cs_min_mm: float
    cs_max_mm: float
    nominal_od_mm: float
    notes: list[str]


@dataclass(frozen=True)
class StackupResult:
    nominal_squeeze_pct: float
    min_squeeze_pct: float
    max_squeeze_pct: float
    cs_min_mm: float
    cs_max_mm: float
    groove_depth_min_mm: float
    groove_depth_max_mm: float
    warnings: list[str]
    status: str


def iso3601_class_b_id_tolerance(d1_mm: float) -> float:
    """Return symmetric +/- inside diameter tolerance (mm) per ISO 3601-1 Class B."""
    if d1_mm <= 0:
        raise ValueError("Nominal inside diameter d1_mm must be positive.")
    return round((d1_mm ** 0.95) * 0.009 + 0.11, 2)


def iso3601_class_b_cs_tolerance(d2_mm: float) -> float:
    """Return symmetric +/- cross-section tolerance (mm) per ISO 3601-1 Class B bands."""
    for lo, hi, tol in CS_TOLERANCE_BANDS_CLASS_B:
        if lo < d2_mm <= hi:
            return tol
    raise ValueError(
        f"Cross-section d2={d2_mm} mm is outside supported ISO 3601-1 Class B range (0.80, 8.40] mm."
    )


def evaluate_iso3601_class_b(d1_mm: float, d2_mm: float) -> ToleranceResult:
    tol_id = iso3601_class_b_id_tolerance(d1_mm)
    tol_cs = iso3601_class_b_cs_tolerance(d2_mm)
    notes = [
        "ISO 3601-1 Class B covers general industrial tolerances; aerospace Class A tolerances are tighter and dash-specific.",
        "Always confirm compound shrinkage class (e.g., FKM/FFKM vs NBR) with manufacturing quality drawings.",
    ]
    return ToleranceResult(
        standard="ISO 3601-1 Class B (general industrial)",
        nominal_id_mm=round(d1_mm, 3),
        id_tolerance_mm=tol_id,
        id_min_mm=round(d1_mm - tol_id, 3),
        id_max_mm=round(d1_mm + tol_id, 3),
        nominal_cs_mm=round(d2_mm, 3),
        cs_tolerance_mm=tol_cs,
        cs_min_mm=round(d2_mm - tol_cs, 3),
        cs_max_mm=round(d2_mm + tol_cs, 3),
        nominal_od_mm=round(d1_mm + 2.0 * d2_mm, 3),
        notes=notes,
    )


def evaluate_squeeze_stackup(
    d2_mm: float,
    groove_depth_mm: float,
    groove_depth_tol_plus_mm: float = 0.05,
    groove_depth_tol_minus_mm: float = 0.00,
    stretch_pct: float = 0.0,
) -> StackupResult:
    """Evaluate worst-case min/max compression (squeeze %) under ISO 3601-1 Class B CS + hardware tolerance."""
    if groove_depth_mm <= 0:
        raise ValueError("groove_depth_mm must be positive.")
    tol_cs = iso3601_class_b_cs_tolerance(d2_mm)
    stretch_factor = 1.0 - 0.5 * (max(stretch_pct, 0.0) / 100.0)

    cs_nom_eff = d2_mm * stretch_factor
    cs_min_eff = (d2_mm - tol_cs) * stretch_factor
    cs_max_eff = (d2_mm + tol_cs) * stretch_factor

    h_min = groove_depth_mm - abs(groove_depth_tol_minus_mm)
    h_max = groove_depth_mm + abs(groove_depth_tol_plus_mm)
    if h_min <= 0:
        raise ValueError("Minimum groove depth must remain positive.")

    nom_sq = ((cs_nom_eff - groove_depth_mm) / cs_nom_eff) * 100.0
    min_sq = ((cs_min_eff - h_max) / cs_min_eff) * 100.0
    max_sq = ((cs_max_eff - h_min) / cs_max_eff) * 100.0

    warnings: list[str] = []
    if min_sq < 8.0:
        warnings.append(f"LOW_WORST_CASE_SQUEEZE: min squeeze {min_sq:.1f}% < 8.0% (leakage risk at cold/max-gland stack-up).")
    elif min_sq < 12.0:
        warnings.append(f"TIGHT_LOW_SQUEEZE_MARGIN: min squeeze {min_sq:.1f}% is below conservative 12% static margin.")
    if max_sq > 30.0:
        warnings.append(f"HIGH_WORST_CASE_SQUEEZE: max squeeze {max_sq:.1f}% > 30.0% (excessive compression set / assembly force risk).")

    status = "CRITICAL_REVIEW" if any(w.startswith("LOW_WORST") or w.startswith("HIGH_WORST") for w in warnings) else ("CAUTION" if warnings else "STACKUP_OK")
    return StackupResult(
        nominal_squeeze_pct=round(nom_sq, 1),
        min_squeeze_pct=round(min_sq, 1),
        max_squeeze_pct=round(max_sq, 1),
        cs_min_mm=round(d2_mm - tol_cs, 3),
        cs_max_mm=round(d2_mm + tol_cs, 3),
        groove_depth_min_mm=round(h_min, 3),
        groove_depth_max_mm=round(h_max, 3),
        warnings=warnings,
        status=status,
    )


def main() -> None:
    p = argparse.ArgumentParser(description="ISO 3601-1 Class B Tolerance & Squeeze Stack-Up Calculator")
    p.add_argument("--id", type=float, required=True, help="Nominal inside diameter d1 (mm)")
    p.add_argument("--cs", type=float, required=True, help="Nominal cross-section d2 (mm)")
    p.add_argument("--depth", type=float, default=None, help="Optional nominal groove depth H (mm) for stack-up")
    p.add_argument("--depth-plus", type=float, default=0.05, help="Groove depth +tolerance (mm)")
    p.add_argument("--depth-minus", type=float, default=0.00, help="Groove depth -tolerance (mm)")
    p.add_argument("--stretch", type=float, default=0.0, help="Installation ID stretch (%)")
    args = p.parse_args()

    out: dict = {"tolerance": asdict(evaluate_iso3601_class_b(args.id, args.cs))}
    if args.depth is not None:
        out["stackup"] = asdict(evaluate_squeeze_stackup(
            d2_mm=args.cs,
            groove_depth_mm=args.depth,
            groove_depth_tol_plus_mm=args.depth_plus,
            groove_depth_tol_minus_mm=args.depth_minus,
            stretch_pct=args.stretch,
        ))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
