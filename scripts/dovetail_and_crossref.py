#!/usr/bin/env python3
"""Dovetail face-seal groove screening calculator & nearest AS568/ISO 3601 cross-reference matcher.

Zero-dependency Python 3 module & CLI providing:
1. Trapezoidal dovetail groove retention ratio, face squeeze %, ambient fill %, and hot/swollen fill %.
2. Nearest nominal size lookup across SAE AS568 (394 sizes) and common ISO 3601 metric datasets,
   always paired with explicit engineering fit boundaries (nominal closeness != drop-in qualification).

Reference: https://oxxring.com/pages/o-ring-groove-design-calculator
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
from dataclasses import asdict, dataclass

DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class DovetailInput:
    oring_cs_mm: float
    throat_width_mm: float
    groove_depth_mm: float
    wall_angle_deg: float = 66.0  # angle measured from groove base (standard 66 deg => 24 deg undercut)
    delta_temp_k: float = 0.0
    linear_cte_per_k: float = 1.8e-4
    fluid_swell_pct: float = 0.0


@dataclass(frozen=True)
class DovetailResult:
    bottom_width_mm: float
    retention_ratio: float
    face_squeeze_pct: float
    oring_area_mm2: float
    nominal_trapezoid_area_mm2: float
    ambient_fill_pct: float
    service_fill_pct: float
    warnings: list[str]
    status: str


def evaluate_dovetail(inp: DovetailInput) -> DovetailResult:
    if inp.oring_cs_mm <= 0 or inp.throat_width_mm <= 0 or inp.groove_depth_mm <= 0:
        raise ValueError("CS, throat width, and groove depth must be positive.")
    if not (45.0 <= inp.wall_angle_deg <= 80.0):
        raise ValueError("wall_angle_deg must be between 45 and 80 degrees from groove floor.")

    rad = math.radians(inp.wall_angle_deg)
    overhang_each_side = inp.groove_depth_mm / math.tan(rad)
    bottom_width = inp.throat_width_mm + 2.0 * overhang_each_side
    retention_ratio = inp.throat_width_mm / inp.oring_cs_mm
    face_squeeze_pct = ((inp.oring_cs_mm - inp.groove_depth_mm) / inp.oring_cs_mm) * 100.0

    oring_area = (math.pi / 4.0) * (inp.oring_cs_mm ** 2)
    trap_area = 0.5 * (inp.throat_width_mm + bottom_width) * inp.groove_depth_mm
    ambient_fill = (oring_area / trap_area) * 100.0
    thermal_vol_pct = 3.0 * inp.linear_cte_per_k * inp.delta_temp_k * 100.0
    service_fill = ambient_fill * (1.0 + (thermal_vol_pct + inp.fluid_swell_pct) / 100.0)

    warnings: list[str] = []
    if retention_ratio >= 0.90:
        warnings.append(f"WEAK_RETENTION: throat/CS ratio {retention_ratio:.2f} >= 0.90 may allow O-ring drop-out during assembly.")
    elif retention_ratio < 0.72:
        warnings.append(f"TIGHT_THROAT_PINCH: throat/CS ratio {retention_ratio:.2f} < 0.72 risks installation nicking or tearing.")

    if face_squeeze_pct < 18.0:
        warnings.append(f"LOW_FACE_SQUEEZE: {face_squeeze_pct:.1f}% below typical 18-28% dovetail face-seal screening band.")
    elif face_squeeze_pct > 28.0:
        warnings.append(f"HIGH_FACE_SQUEEZE: {face_squeeze_pct:.1f}% above typical 18-28% dovetail face-seal screening band.")

    if service_fill >= 95.0:
        warnings.append(f"HIGH_DOVETAIL_FILL: service fill {service_fill:.1f}% >= 95% (nominal sharp-corner trapezoid; real corner radii reduce void further).")
    elif service_fill > 85.0:
        warnings.append(f"TIGHT_DOVETAIL_FILL: service fill {service_fill:.1f}% leaves limited void after accounting for top/bottom corner radii.")

    status = "CRITICAL_REVIEW" if any(w.startswith(("HIGH_DOVETAIL", "LOW_FACE", "TIGHT_THROAT")) for w in warnings) else ("CAUTION" if warnings else "SCREENING_OK")
    return DovetailResult(
        bottom_width_mm=round(bottom_width, 3),
        retention_ratio=round(retention_ratio, 3),
        face_squeeze_pct=round(face_squeeze_pct, 1),
        oring_area_mm2=round(oring_area, 3),
        nominal_trapezoid_area_mm2=round(trap_area, 3),
        ambient_fill_pct=round(ambient_fill, 1),
        service_fill_pct=round(service_fill, 1),
        warnings=warnings,
        status=status,
    )


def find_nearest_standard_sizes(
    target_id_mm: float,
    target_cs_mm: float,
    top_n: int = 5,
    data_dir: pathlib.Path = DATA_DIR,
) -> dict:
    """Find nearest nominal AS568 and ISO 3601 metric sizes for first-pass cross-reference screening."""
    if target_id_mm <= 0 or target_cs_mm <= 0:
        raise ValueError("Target ID and CS must be positive.")

    candidates: list[dict] = []
    with (data_dir / "as568_dimensions_si.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            id_mm = float(r["id_mm"])
            cs_mm = float(r["cs_mm"])
            candidates.append({
                "standard": "SAE AS568",
                "designation": r["designation"],
                "id_mm": id_mm,
                "cs_mm": cs_mm,
                "od_mm": float(r["od_mm"]),
            })

    metric = json.loads((data_dir / "iso3601_metric_common_si.json").read_text(encoding="utf-8"))
    for r in metric["rows"]:
        candidates.append({
            "standard": "ISO 3601 Metric",
            "designation": r.get("designation") or f"{r['id_mm']}x{r['cs_mm']}",
            "id_mm": float(r["id_mm"]),
            "cs_mm": float(r["cs_mm"]),
            "od_mm": float(r["od_mm"]),
        })

    scored: list[dict] = []
    for c in candidates:
        id_delta_mm = c["id_mm"] - target_id_mm
        cs_delta_mm = c["cs_mm"] - target_cs_mm
        id_pct = abs(id_delta_mm) / target_id_mm * 100.0
        cs_pct = abs(cs_delta_mm) / target_cs_mm * 100.0
        # Cross-section mismatch dominates squeeze & gland fill sensitivity (3x weight vs ID %)
        score = round(cs_pct * 3.0 + id_pct, 3)
        item = dict(c)
        item.update({
            "id_delta_mm": round(id_delta_mm, 3),
            "cs_delta_mm": round(cs_delta_mm, 3),
            "id_diff_pct": round(id_pct, 2),
            "cs_diff_pct": round(cs_pct, 2),
            "weighted_mismatch_score": score,
        })
        scored.append(item)

    scored.sort(key=lambda x: (x["weighted_mismatch_score"], abs(x["cs_delta_mm"]), abs(x["id_delta_mm"])))
    return {
        "query": {"target_id_mm": round(target_id_mm, 3), "target_cs_mm": round(target_cs_mm, 3)},
        "matches": scored[:top_n],
        "engineering_disclaimer": (
            "Nominal ID/CS closeness is for initial screening only and does NOT guarantee drop-in sealing fit. "
            "Always verify groove squeeze %, stretch %, gland fill %, and elastomer compatibility before substitution."
        ),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Dovetail Groove Calculator & AS568/Metric Nearest Matcher")
    sub = p.add_subparsers(dest="cmd", required=True)

    dt = sub.add_parser("dovetail", help="Evaluate trapezoidal dovetail face-seal groove")
    dt.add_argument("--cs", type=float, required=True, help="Nominal O-ring CS (mm)")
    dt.add_argument("--throat", type=float, required=True, help="Top throat opening width (mm)")
    dt.add_argument("--depth", type=float, required=True, help="Groove depth H (mm)")
    dt.add_argument("--angle", type=float, default=66.0, help="Wall angle from groove floor (deg, default 66)")
    dt.add_argument("--dt", type=float, default=0.0, help="Temperature rise above ambient (K)")
    dt.add_argument("--swell", type=float, default=0.0, help="Expected fluid volume swell (%)")

    xr = sub.add_parser("crossref", help="Find nearest standard AS568 and ISO 3601 metric sizes")
    xr.add_argument("--id", type=float, required=True, help="Target inside diameter (mm)")
    xr.add_argument("--cs", type=float, required=True, help="Target cross-section (mm)")
    xr.add_argument("--top", type=int, default=5, help="Number of nearest candidates")

    args = p.parse_args()
    if args.cmd == "dovetail":
        res = evaluate_dovetail(DovetailInput(
            oring_cs_mm=args.cs,
            throat_width_mm=args.throat,
            groove_depth_mm=args.depth,
            wall_angle_deg=args.angle,
            delta_temp_k=args.dt,
            fluid_swell_pct=args.swell,
        ))
        print(json.dumps(asdict(res), indent=2))
    else:
        print(json.dumps(find_nearest_standard_sizes(args.id, args.cs, top_n=args.top), indent=2))


if __name__ == "__main__":
    main()
