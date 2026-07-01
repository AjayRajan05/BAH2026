"""
Drought stress index from live IMD rainfall climatology (regional SPI proxy).
"""

from __future__ import annotations

import logging
from typing import Any, Dict

import numpy as np
import xarray as xr

from src.config.region_config import list_region_names
from src.data.imd_engine import IMDDatasetEngine

logger = logging.getLogger(__name__)


def _regional_cumulative_rain(
    da: xr.DataArray,
    region: str,
    day_of_year: int,
) -> float:
    engine = IMDDatasetEngine()
    total = 0.0
    n_days = min(day_of_year, da.sizes.get("time", day_of_year))
    for doy in range(1, n_days + 1):
        slice_mat = engine.slice_regional_matrix(da, region, doy)
        total += float(slice_mat.mean())
    return total


def compute_drought_stress_index(
    imd_engine: IMDDatasetEngine,
    region: str,
    year: int,
    day_of_year: int,
    climatology_years: int = 10,
    current_layer: xr.DataArray | None = None,
) -> Dict[str, Any]:
    """
    Compute a standardized precipitation index (SPI) proxy for the region.

    Compares cumulative rainfall from DOY 1 → day_of_year against a
    multi-year IMD climatology for the same window.
    """
    if region not in list_region_names():
        raise ValueError(f"Unknown region: {region}")

    historical_totals: list[float] = []
    for y in range(year - climatology_years, year):
        try:
            layer = imd_engine.fetch_live_monsoon_layer(y, var_type="rain")
            historical_totals.append(
                _regional_cumulative_rain(layer, region, day_of_year)
            )
        except Exception as exc:
            logger.warning("Climatology year %s skipped: %s", y, exc)

    if len(historical_totals) < 3:
        return {
            "spi_proxy": 0.0,
            "stress_level": "UNKNOWN",
            "cumulative_rainfall_mm": 0.0,
            "climatology_mean_mm": 0.0,
            "climatology_std_mm": 0.0,
            "years_used": len(historical_totals),
        }

    if current_layer is None:
        current_layer = imd_engine.fetch_live_monsoon_layer(year, var_type="rain")
    current_total = _regional_cumulative_rain(current_layer, region, day_of_year)

    clim_mean = float(np.mean(historical_totals))
    clim_std = float(np.std(historical_totals))
    spi = (current_total - clim_mean) / max(clim_std, 1e-6)

    if spi <= -1.5:
        stress = "SEVERE_DROUGHT"
    elif spi <= -1.0:
        stress = "MODERATE_DROUGHT"
    elif spi <= -0.5:
        stress = "MILD_STRESS"
    elif spi >= 1.0:
        stress = "EXCESS_RAIN"
    else:
        stress = "NORMAL"

    return {
        "spi_proxy": round(spi, 3),
        "stress_level": stress,
        "cumulative_rainfall_mm": round(current_total, 2),
        "climatology_mean_mm": round(clim_mean, 2),
        "climatology_std_mm": round(clim_std, 2),
        "years_used": len(historical_totals),
        "window_doy_start": 1,
        "window_doy_end": day_of_year,
    }
