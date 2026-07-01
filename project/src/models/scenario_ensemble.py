"""
Precipitation scenario ensemble for uncertainty-aware flood projections.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from src.models.downscaler import ClimateCoreDownscaler
from src.sector_apps.matlab_bridge import MATLABHydrologyTwin


def default_ensemble_multipliers(center: float, size: int = 5) -> List[float]:
    """Build symmetric multiplier set around the user's scenario."""
    if size <= 1:
        return [center]
    spread = np.linspace(-0.5, 0.5, size)
    multipliers = [round(float(np.clip(center + s, 0.5, 2.5)), 2) for s in spread]
    return sorted(set(multipliers))


def run_precipitation_ensemble(
    coarse_matrix: np.ndarray,
    downscaler: ClimateCoreDownscaler,
    hydro_twin: MATLABHydrologyTwin,
    multipliers: List[float],
    downscale_factor: int,
    temp_bias: float,
    region_config: dict | None = None,
) -> Dict[str, Any]:
    """
    Run N precipitation scenarios and return flood-depth percentile envelopes.
    """
    flood_members: List[np.ndarray] = []
    rain_members: List[np.ndarray] = []

    for mult in multipliers:
        ds = downscaler.execute_ai_downscale(
            coarse_matrix,
            factor=downscale_factor,
            prec_multiplier=mult,
            temp_bias=temp_bias,
        )
        rain = np.asarray(ds["high_res_data"], dtype=np.float64)
        route = hydro_twin.compute_physics_routing(
            rain.tolist(), region_config=region_config
        )
        flood_members.append(np.asarray(route["flood_depth_m"], dtype=np.float64))
        rain_members.append(rain)

    stack = np.stack(flood_members, axis=0)
    rain_stack = np.stack(rain_members, axis=0)

    return {
        "multipliers": multipliers,
        "member_count": len(multipliers),
        "flood_depth_p10": np.percentile(stack, 10, axis=0).tolist(),
        "flood_depth_p50": np.percentile(stack, 50, axis=0).tolist(),
        "flood_depth_p90": np.percentile(stack, 90, axis=0).tolist(),
        "flood_depth_mean": stack.mean(axis=0).tolist(),
        "flood_depth_std": stack.std(axis=0).tolist(),
        "rainfall_p50": np.percentile(rain_stack, 50, axis=0).tolist(),
        "max_depth_by_member": [round(float(m.max()), 4) for m in flood_members],
    }
