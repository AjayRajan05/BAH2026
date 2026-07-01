"""
Python local-inertial physics router mirroring DigitalTwin_PhysicsRouter.m.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from scipy.ndimage import uniform_filter

from src.sector_apps.human_risk import classify_human_risk_flag3, generate_pune_dem


def route_local_inertial(
    rainfall_mm: np.ndarray,
    cell_size_m: float = 250.0,
    manning_n: float = 0.035,
    infiltration_mm: float = 5.0,
    routing_hours: float = 6.0,
    n_steps: int = 12,
    soil_moisture_pct: np.ndarray | float | None = None,
) -> Dict[str, Any]:
    """
    Infiltration excess + stable multi-pass diffusion routing on Pune v-tilted DEM.
    Velocity from Manning equation over DEM-derived slopes.
    """
    del routing_hours, n_steps  # retained in signature for config compatibility

    rain = np.asarray(rainfall_mm, dtype=np.float64)
    n_rows, n_cols = rain.shape
    dem = generate_pune_dem(n_rows, n_cols)

    if soil_moisture_pct is not None:
        sm = np.asarray(soil_moisture_pct, dtype=np.float64)
        if sm.shape != rain.shape:
            sm = np.full(rain.shape, float(np.mean(sm)))
        saturation = np.clip(sm / 100.0, 0.0, 1.0)
        effective_infiltration = infiltration_mm * (1.0 - 0.7 * saturation)
    else:
        effective_infiltration = infiltration_mm

    excess_mm = np.maximum(rain - effective_infiltration, 0.0)
    h = excess_mm / 1000.0

    for _ in range(8):
        h = uniform_filter(h, size=3, mode="nearest")
        h = np.clip(h, 0.0, None)

    max_allowed = float(excess_mm.max()) / 1000.0 * 1.5 + 0.01
    h = np.minimum(h, max_allowed)

    surface = dem + h
    dzdy, dzdx = np.gradient(surface, cell_size_m)
    slope_mag = np.sqrt(dzdx**2 + dzdy**2)
    velocity = (1.0 / manning_n) * np.power(np.maximum(h, 0.0), 2.0 / 3.0) * np.sqrt(slope_mag + 1e-6)

    wet_slopes = slope_mag[slope_mag > 1e-4]
    slope_deg = float(np.degrees(np.mean(wet_slopes))) if wet_slopes.size else 10.0

    class_codes, class_grid = classify_human_risk_flag3(h, velocity, slope_deg)

    return {
        "flood_depth_m": h,
        "velocity_m_s": velocity,
        "human_class_codes": class_codes,
        "human_class_grid": class_grid,
        "routing_engine": "Python_LocalInertial",
        "dem_m": dem,
    }
