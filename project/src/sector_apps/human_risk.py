"""
Human instability classification aligned with HydroPol2D Human_Instability_Module.
Supports flag=1 (drag-friction index) and flag=3 (slide/topple/drowning classifier).
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
from scipy.ndimage import gaussian_filter

# P1-HR-001 validated parameters
_WEIGHT_KG = 75.0
_HEIGHT_M = 1.75
_BODY_WIDTH_M = 0.35
_BODY_DEPTH_M = 0.20
_GRAVITY = 9.81
_FRICTION_COEFF = 0.6
_DRAG_COEFF = 1.0
_WATER_DENSITY = 1000.0
_PERSON_WIDTH_M = 0.35
_PERSON_DEPTH_M = 0.20

_MANNING_N = 0.035
_CHANNEL_SLOPE = 0.02

RISK_CLASSES = ("STABLE", "SLIDING", "TOPPLING", "DROWNING")
_CODE_TO_CLASS = {0: "STABLE", 1: "SLIDING", 2: "TOPPLING", 3: "DROWNING"}
_CLASS_TO_CODE = {v: k for k, v in _CODE_TO_CLASS.items()}


def generate_pune_dem(n_rows: int, n_cols: int) -> np.ndarray:
    """V-tilted synthetic DEM matching DigitalTwin_GeneratePuneDEM.m."""
    y = np.linspace(0, 1, n_rows)
    x = np.linspace(0, 1, n_cols)
    y_grid, x_grid = np.meshgrid(y, x, indexing="ij")

    channel_axis = np.abs(x_grid - 0.5)
    lateral_tilt = 8.0 * channel_axis
    longitudinal = 12.0 * (1.0 - y_grid)
    channel_mask = channel_axis < 0.08
    incision = 3.0 * channel_mask

    return 850.0 + longitudinal + lateral_tilt - incision


def estimate_surface_velocity(depth_m: np.ndarray, manning_n: float = _MANNING_N, slope: float = _CHANNEL_SLOPE) -> np.ndarray:
    """Manning uniform-flow velocity estimate (m/s) from flood depth."""
    h = np.clip(depth_m, 0.0, None)
    return (1.0 / manning_n) * np.power(h, 2.0 / 3.0) * np.sqrt(slope)


def compute_instability_index(depth_m: np.ndarray, velocity_m_s: np.ndarray) -> np.ndarray:
    """HydroPol2D flag_human_instability=1 risk factor."""
    h = np.asarray(depth_m, dtype=np.float64)
    v = np.asarray(velocity_m_s, dtype=np.float64)

    f_person = _WEIGHT_KG * _GRAVITY
    f_buoy = _PERSON_WIDTH_M * _PERSON_DEPTH_M * h * _WATER_DENSITY * _GRAVITY
    available_friction = _FRICTION_COEFF * np.maximum(f_person - f_buoy, 0.0)
    hydro_force = 0.5 * _DRAG_COEFF * _WATER_DENSITY * _PERSON_WIDTH_M * h * v**2

    risk = np.zeros_like(h)
    supported = available_friction > 0
    risk[supported] = hydro_force[supported] / available_friction[supported]
    risk[~supported & (h > 0)] = 1.0
    return np.clip(risk, 0.0, 1.0)


def classify_human_risk_flag3(
    depth_m: np.ndarray,
    velocity_m_s: np.ndarray,
    slope_deg: float = 10.0,
    mass_kg: float = _WEIGHT_KG,
    height_m: float = _HEIGHT_M,
    body_width_m: float = _BODY_WIDTH_M,
    body_depth_m: float = _BODY_DEPTH_M,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Python port of HydroPol2D Human_risk.m (flag=3).
    Returns numeric codes (0-3) and string class grid.
    """
    h = np.asarray(depth_m, dtype=np.float64)
    v = np.asarray(velocity_m_s, dtype=np.float64)
    ro = _WATER_DENSITY
    g = _GRAVITY
    mu = _FRICTION_COEFF
    cd = _DRAG_COEFF
    m = mass_kg
    y = height_m
    w = body_width_m
    d = body_depth_m
    slope = slope_deg

    cos_slope = np.cos(np.radians(slope))
    sin_slope = np.sin(np.radians(slope))
    sin_90_slope = np.sin(np.radians(90 - slope))
    cos_90_slope = np.cos(np.radians(90 - slope))

    h_eff = h / cos_slope
    sub1 = h_eff <= y / 2
    sub2 = h_eff > y / 2

    v_s1 = sub1 * ((2 * h * d**2) * np.pi) / (cos_slope * 4)
    a_s1 = sub1 * ((2 * h * d**2) / cos_slope)

    v_s2 = sub2 * (((y * np.pi * d**2) / 4) + ((h_eff - y / 2) * np.pi * (w**2 / 4)))
    a_s2 = sub2 * ((y * d) + ((h_eff - y / 2) * w))

    l1 = 0.5 * ro * cd * (sin_90_slope**2) * cos_90_slope * (v**2) * a_s1
    l2 = 0.5 * ro * cd * (sin_90_slope**2) * cos_90_slope * (v**2) * a_s2
    l_force = l1 + l2

    d1 = 0.5 * ro * cd * (sin_90_slope**3) * (v**2) * a_s1
    d2 = 0.5 * ro * cd * (sin_90_slope**3) * (v**2) * a_s2
    drag = d1 + d2

    wp = m * g * sin_slope
    wn = m * g * cos_slope

    bn1 = ro * g * v_s1 * cos_slope
    bn2 = ro * g * v_s2 * cos_slope
    bn = bn1 + bn2

  # Centre of gravity (simplified from MATLAB branch expressions)
    x_gs1 = sub1 * (d / 2)
    y_gs1 = sub1 * (h_eff / 2)
    denom2 = 2 * ((np.pi * d**2) / 4) * (y / 2) + ((np.pi * w**2) / 4) * (h_eff - y / 2)
    denom2 = np.maximum(denom2, 1e-12)
    x_gs2 = sub2 * (
        (2 * ((np.pi * d**2) / 4) * (y / 2) * (d / 2))
        + ((np.pi * w**2) / 4) * (h_eff - y / 2) * (w / 2)
    ) / denom2
    y_gs2 = sub2 * (
        2 * ((np.pi * d**2) / 4) * ((y**2) / 8)
        + ((np.pi * w**2) / 4) * (h_eff - y / 2) * (0.5 * (h_eff - y / 2) + y / 2)
    ) / denom2
    x_gs = x_gs1 + x_gs2
    y_gs = y_gs1 + y_gs2

    t_friction = mu * (wn - bn - l_force)
    momentum = (
        drag * (h / 2)
        + (wp * (7 / 12) * y * cos_slope)
        + (bn * ((x_gs / cos_slope) + (y_gs * sin_slope)))
        + l_force * ((x_gs / cos_slope) + ((h / 2) * np.tan(np.radians(slope))))
    )

    slide = ((drag + wp) > t_friction).astype(int)
    topple_thresh = wn * (((5 / 6) * d) / cos_slope + ((7 / 12) * y) / sin_slope)
    topple = (momentum > topple_thresh).astype(int) * 2
    drowning = (h > ((13 / 16) * y)).astype(int) * 3

    codes = np.maximum(np.maximum(slide, topple), drowning)
    class_grid = np.vectorize(_CODE_TO_CLASS.get)(codes)
    return codes, class_grid


def assess_human_risk(
    flood_depths: list,
    velocities: Optional[list] = None,
    human_class_grid: Optional[list] = None,
    classifier: str = "flag3",
) -> Dict[str, Any]:
    """
    Produce human instability grids from routing output.
    Uses native flag=3 classes when provided; otherwise computes from depth+velocity.
    """
    depth = np.asarray(flood_depths, dtype=np.float64)
    if depth.ndim != 2:
        raise ValueError(f"flood_depths must be 2D, got shape {depth.shape}")

    depth_smooth = gaussian_filter(depth, sigma=0.5)

    if velocities is not None:
        velocity = np.asarray(velocities, dtype=np.float64)
    else:
        velocity = estimate_surface_velocity(depth_smooth)

    if human_class_grid is not None:
        class_grid = np.asarray(human_class_grid, dtype=object)
        codes = np.vectorize(lambda c: _CLASS_TO_CODE.get(str(c), 0))(class_grid)
    elif classifier == "flag3":
        codes, class_grid = classify_human_risk_flag3(depth_smooth, velocity)
    else:
        risk_index = compute_instability_index(depth_smooth, velocity)
        class_grid = _classify_from_index(depth_smooth, risk_index)
        codes = np.vectorize(lambda c: _CLASS_TO_CODE.get(str(c), 0))(class_grid)

    risk_index = compute_instability_index(depth_smooth, velocity)
    class_counts = {name: int(np.sum(class_grid == name)) for name in RISK_CLASSES}
    unsafe_cells = int(
        class_counts["SLIDING"] + class_counts["TOPPLING"] + class_counts["DROWNING"]
    )

    return {
        "instability_index": risk_index.tolist(),
        "class_grid": class_grid.tolist(),
        "class_codes": codes.tolist() if hasattr(codes, "tolist") else codes,
        "velocity_m_s": velocity.tolist(),
        "classifier": classifier,
        "summary": {
            "total_cells": int(depth.size),
            "unsafe_cells": unsafe_cells,
            "unsafe_fraction": round(unsafe_cells / max(int(depth.size), 1), 4),
            "class_counts": class_counts,
            "max_instability_index": round(float(risk_index.max()), 4),
            "mean_velocity_m_s": round(
                float(velocity[depth > 0.05].mean()) if np.any(depth > 0.05) else 0.0, 4
            ),
            "max_velocity_m_s": round(float(velocity.max()), 4),
        },
    }


def _classify_from_index(depth_m: np.ndarray, risk_index: np.ndarray) -> np.ndarray:
    classes = np.full(depth_m.shape, "STABLE", dtype=object)
    wet = depth_m > 0.05
    classes[wet & (risk_index < 0.35)] = "STABLE"
    classes[wet & (risk_index >= 0.35) & (risk_index < 0.6)] = "SLIDING"
    classes[wet & (risk_index >= 0.6) & (risk_index < 1.0)] = "TOPPLING"
    classes[wet & (risk_index >= 1.0)] = "DROWNING"
    classes[depth_m > 1.2] = "DROWNING"
    return classes
