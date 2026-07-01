"""
Compound Adaptation Risk Twin (CART) — fuses hydrology, human, energy, and social layers.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

CAS_WEIGHTS = {
    "flood": 0.35,
    "human": 0.30,
    "infrastructure": 0.20,
    "social": 0.15,
}

_HUMAN_CLASS_SCORE = {
    "STABLE": 0.0,
    "SLIDING": 0.55,
    "TOPPLING": 0.8,
    "DROWNING": 1.0,
}

_EXPOSURE_SCORE = {"LOW": 0.1, "MODERATE": 0.5, "HIGH": 1.0}
_INFRA_SCORE = {"OPERATIONAL": 0.0, "CRITICAL": 1.0}


def _normalize_depth(depth_m: np.ndarray) -> np.ndarray:
    peak = float(depth_m.max())
    if peak <= 1e-9:
        return np.zeros_like(depth_m)
    return np.clip(depth_m / peak, 0.0, 1.0)


def _human_score_grid(class_grid: np.ndarray) -> np.ndarray:
    scores = np.zeros(class_grid.shape, dtype=np.float64)
    for cls, val in _HUMAN_CLASS_SCORE.items():
        scores[class_grid == cls] = val
    return scores


def compute_compound_scores(
    flood_depths: list,
    human_risk: dict,
    infrastructure: list,
    social_assets: list,
) -> Dict[str, Any]:
    """
  Compute per-cell Compound Adaptation Score (CAS) and asset-level compound risk.
    """
    depth = np.asarray(flood_depths, dtype=np.float64)
    class_grid = np.asarray(human_risk["class_grid"], dtype=object)
    risk_index = np.asarray(human_risk["instability_index"], dtype=np.float64)

    flood_norm = _normalize_depth(depth)
    human_norm = _human_score_grid(class_grid)
    human_norm = np.maximum(human_norm, risk_index)

    infra_density = np.zeros_like(depth)
    for asset in infrastructure:
        row, col = asset["grid_row"], asset["grid_col"]
        weight = 1.0 if asset["risk_status"] == "CRITICAL" else 0.25
        infra_density[row, col] = min(1.0, infra_density[row, col] + weight)

    social_density = np.zeros_like(depth)
    for asset in social_assets:
        row, col = asset["grid_row"], asset["grid_col"]
        weight = _EXPOSURE_SCORE.get(asset["exposure_level"], 0.5)
        social_density[row, col] = min(1.0, social_density[row, col] + weight)

    cas_grid = (
        CAS_WEIGHTS["flood"] * flood_norm
        + CAS_WEIGHTS["human"] * human_norm
        + CAS_WEIGHTS["infrastructure"] * infra_density
        + CAS_WEIGHTS["social"] * social_density
    )
    cas_grid = np.clip(cas_grid, 0.0, 1.0)

    high_risk_cells = int(np.sum(cas_grid >= 0.6))
    compound_assets: List[Dict[str, Any]] = []

    for asset in infrastructure:
        row, col = asset["grid_row"], asset["grid_col"]
        compound_assets.append({
            **asset,
            "compound_score": round(float(cas_grid[row, col]), 4),
            "compound_tier": _tier(float(cas_grid[row, col])),
            "asset_category": "energy",
        })

    for asset in social_assets:
        row, col = asset["grid_row"], asset["grid_col"]
        compound_assets.append({
            **asset,
            "compound_score": round(float(cas_grid[row, col]), 4),
            "compound_tier": _tier(float(cas_grid[row, col])),
            "asset_category": "social",
        })

    compound_assets.sort(key=lambda a: a["compound_score"], reverse=True)

    return {
        "cas_grid": cas_grid.tolist(),
        "summary": {
            "mean_cas": round(float(cas_grid.mean()), 4),
            "max_cas": round(float(cas_grid.max()), 4),
            "high_risk_cells": high_risk_cells,
            "high_risk_fraction": round(high_risk_cells / max(cas_grid.size, 1), 4),
            "compound_high_assets": sum(1 for a in compound_assets if a["compound_tier"] == "HIGH"),
        },
        "assets": compound_assets,
    }


def _tier(score: float) -> str:
    if score >= 0.65:
        return "HIGH"
    if score >= 0.35:
        return "MODERATE"
    return "LOW"


def generate_adaptation_narrative(
    region: str,
    day_of_year: int,
    prec_multiplier: float,
    metrics: dict,
    human_summary: dict,
    compound_summary: dict,
    infrastructure: list,
    social_assets: list,
    drought_stress: dict | None = None,
    ensemble_summary: dict | None = None,
) -> str:
    """Build a policy-facing scenario narrative from pipeline outputs."""
    critical_grid = sum(1 for a in infrastructure if a.get("risk_status") == "CRITICAL")
    high_social = sum(1 for a in social_assets if a.get("exposure_level") == "HIGH")
    unsafe = human_summary.get("unsafe_cells", 0)
    total = human_summary.get("total_cells", 1)
    unsafe_pct = round(100.0 * unsafe / max(total, 1), 1)

    top_energy = next(
        (a["name"] for a in infrastructure if a.get("risk_status") == "CRITICAL"),
        None,
    )
    top_social = next(
        (a["name"] for a in social_assets if a.get("exposure_level") == "HIGH"),
        None,
    )

    lines = [
        f"Under {prec_multiplier:.1f}× monsoon rainfall on day {day_of_year} in {region}, "
        f"peak rainfall reaches {metrics.get('peak_daily_rainfall_mm', 0):.1f} mm with "
        f"maximum flood depth {metrics.get('max_flood_depth_m', 0):.3f} m.",
        f"Human instability analysis flags {unsafe} of {total} grid cells ({unsafe_pct}%) "
        f"as SLIDING, TOPPLING, or DROWNING hazard zones.",
        f"Compound Adaptation Score peaks at {compound_summary.get('max_cas', 0):.2f} "
        f"with {compound_summary.get('high_risk_cells', 0)} high-risk cells and "
        f"{compound_summary.get('compound_high_assets', 0)} critical compound assets.",
        f"Energy infrastructure: {critical_grid} of {len(infrastructure)} substations/lines "
        f"are CRITICAL (flood depth > 0.3 m).",
        f"Social exposure: {high_social} of {len(social_assets)} hospitals/schools/clinics "
        f"face HIGH compound flood exposure.",
    ]

    if drought_stress:
        lines.append(
            f"Drought stress index (SPI proxy): {drought_stress.get('spi_proxy', 0):.2f} "
            f"({drought_stress.get('stress_level', 'UNKNOWN')}) — cumulative rainfall "
            f"{drought_stress.get('cumulative_rainfall_mm', 0):.1f} mm vs climatology "
            f"{drought_stress.get('climatology_mean_mm', 0):.1f} mm."
        )

    if ensemble_summary:
        depths = ensemble_summary.get("max_depth_by_member", [])
        lines.append(
            f"Ensemble ({ensemble_summary.get('member_count', 0)} members): "
            f"flood depth range {min(depths):.3f}–{max(depths):.3f} m across "
            f"precipitation multipliers {ensemble_summary.get('multipliers', [])}."
        )

    actions = []
    if top_energy:
        actions.append(f"pre-emptive load rerouting near {top_energy}")
    if top_social:
        actions.append(f"evacuation readiness at {top_social}")
    if unsafe_pct > 5:
        actions.append("activate NDMA-style early warning for low-lying corridors")
    if drought_stress and drought_stress.get("stress_level") in (
        "SEVERE_DROUGHT", "MODERATE_DROUGHT"
    ):
        actions.append("activate drought contingency irrigation and reservoir protocols")

    if actions:
        lines.append("Recommended adaptation actions: " + "; ".join(actions) + ".")

    return " ".join(lines)
