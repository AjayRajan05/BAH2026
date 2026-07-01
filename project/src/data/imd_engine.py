"""
Operational meteorological data acquisition via the official IMD gridded repository (imdlib).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Tuple

import imdlib as imd
import numpy as np
import xarray as xr

from src.config.region_config import build_region_bounds_registry, region_bbox_dict

logger = logging.getLogger(__name__)

# India grid specification (IMD 0.25° resolution)
LAT_MIN, LAT_MAX, LAT_STEP = 6.5, 38.5, 0.25
LON_MIN, LON_MAX, LON_STEP = 66.5, 100.0, 0.25
LAT_SIZE = 129
LON_SIZE = 135

REGION_BOUNDS: Dict[str, Tuple[Tuple[float, float], Tuple[float, float]]] = (
    build_region_bounds_registry()
)


class IMDDatasetEngine:
    """Wraps imdlib for live IMD gridded rainfall/temperature with disk caching."""

    def __init__(self, cache_dir: str | Path | None = None) -> None:
        project_root = Path(__file__).resolve().parents[2]
        self.cache_dir = Path(cache_dir or project_root / "data" / "raw")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lat_array = np.linspace(LAT_MIN, LAT_MAX, LAT_SIZE)
        self.lon_array = np.linspace(LON_MIN, LON_MAX, LON_SIZE)

    def _resolve_operational_year(
        self, target_year: int, var_type: str
    ) -> tuple[xr.DataArray, int]:
        """Fetch target year; fall back to most recent completed year on IMD server errors."""
        last_exc: Exception | None = None
        for candidate in range(target_year, target_year - 6, -1):
            try:
                da = self._download_and_open(var_type, candidate)
                if candidate != target_year:
                    logger.warning(
                        "IMD year %s unavailable for %s; using %s as operational baseline.",
                        target_year,
                        var_type,
                        candidate,
                    )
                return da, candidate
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "IMD fetch failed for %s/%s: %s",
                    var_type,
                    candidate,
                    exc,
                )
        raise RuntimeError(
            f"Unable to acquire IMD {var_type} data for {target_year} "
            f"or any fallback year in the last 5 years."
        ) from last_exc

    def _download_and_open(self, var_type: str, year: int) -> xr.DataArray:
        file_dir = str(self.cache_dir)
        fn_format = "yearwise"
        imd.get_data(var_type, year, year, fn_format=fn_format, file_dir=file_dir)
        imd_obj = imd.open_data(var_type, year, year, fn_format, file_dir)
        ds = imd_obj.get_xarray()
        if isinstance(ds, xr.Dataset):
            var_name = var_type if var_type in ds else list(ds.data_vars)[0]
            da = ds[var_name]
        else:
            da = ds
        return da

    def fetch_live_variable(self, var_type: str, year: int) -> tuple[xr.DataArray, int]:
        """Fetch rain, tmin, or tmax gridded binaries with automatic year fallback."""
        da, operational_year = self._resolve_operational_year(year, var_type)
        return da.assign_attrs(
            source="IMD",
            units="mm/day" if var_type == "rain" else "degC",
            operational_year=operational_year,
            requested_year=year,
        ), operational_year

    def fetch_realtime_state(
        self,
        year: int,
        var_type: str = "rain",
        window_days: int = 7,
    ) -> xr.DataArray:
        """
        Near-real-time IMD state: mean of the most recent ``window_days`` in the
        operational year file (imdlib yearwise cache). Falls back to annual layer.
        """
        da, operational_year = self._resolve_operational_year(year, var_type)

        if "time" not in da.dims:
            return da.assign_attrs(
                data_mode="IMD_annual",
                realtime_window_days=0,
                operational_year=operational_year,
            )

        n_days = da.sizes["time"]
        start = max(0, n_days - window_days)
        recent_mean = da.isel(time=slice(start, n_days)).mean(dim="time")

        return recent_mean.assign_attrs(
            source="IMD",
            data_mode="IMD_realtime_window",
            realtime_window_days=int(n_days - start),
            operational_year=operational_year,
            requested_year=year,
            units="mm/day" if var_type == "rain" else "degC",
        )

    def fetch_live_monsoon_layer(self, year: int, var_type: str = "rain") -> xr.DataArray:
        """
        Pull gridded IMD binary .grd data for the requested year with network-safe fallback.
        """
        da, operational_year = self._resolve_operational_year(year, var_type)
        da = da.assign_attrs(
            source="IMD",
            units="mm/day" if var_type == "rain" else "degC",
            operational_year=operational_year,
            requested_year=year,
        )
        return da

    @staticmethod
    def _region_bbox(region: str) -> Dict[str, float]:
        if region in REGION_BOUNDS:
            (lat_lo, lat_hi), (lon_lo, lon_hi) = REGION_BOUNDS[region]
            return {
                "lat_min": lat_lo,
                "lat_max": lat_hi,
                "lon_min": lon_lo,
                "lon_max": lon_hi,
            }
        return region_bbox_dict(region)

    def _crop_to_bbox(self, da: xr.DataArray, bbox: Dict[str, float]) -> xr.DataArray:
        lat_coord = "lat" if "lat" in da.coords else "latitude"
        lon_coord = "lon" if "lon" in da.coords else "longitude"
        lat_vals = da.coords[lat_coord].values
        if len(lat_vals) > 1 and lat_vals[0] > lat_vals[-1]:
            lat_slice = slice(bbox["lat_max"], bbox["lat_min"])
        else:
            lat_slice = slice(bbox["lat_min"], bbox["lat_max"])
        return da.sel(**{lat_coord: lat_slice, lon_coord: slice(bbox["lon_min"], bbox["lon_max"])})

    def _extract_daily_matrix(
        self, da: xr.DataArray, day_of_year: int
    ) -> np.ndarray:
        if "time" in da.dims:
            n_days = da.sizes["time"]
            idx = max(0, min(day_of_year - 1, n_days - 1))
            daily = da.isel(time=idx)
        else:
            daily = da
        return np.asarray(daily.values, dtype=np.float64)

    def compute_soil_moisture_proxy(
        self,
        spatial_rain: xr.DataArray,
        tmax_matrix: np.ndarray,
        day_of_year: int,
    ) -> np.ndarray:
        """
        Antecedent Precipitation Index (API) soil moisture proxy.

        API_t = API_{t-1} * k + Rain_t, where k is a temperature-driven decay factor.
        """
        rain_matrix = self._extract_daily_matrix(spatial_rain, day_of_year)

        if "time" not in spatial_rain.dims:
            return np.clip(rain_matrix * 2.0, 10.0, 100.0)

        n_days = spatial_rain.sizes["time"]
        end_idx = max(1, min(day_of_year, n_days))
        start_idx = max(0, end_idx - 5)

        tmax_matrix = np.asarray(tmax_matrix, dtype=np.float64)
        if tmax_matrix.shape != rain_matrix.shape:
            tmax_matrix = np.full(rain_matrix.shape, float(np.mean(tmax_matrix)))

        decay_k = 0.85 - (tmax_matrix * 0.002)
        decay_k = np.clip(decay_k, 0.5, 0.9)

        soil_moisture_proxy = np.zeros_like(rain_matrix, dtype=np.float64)
        for t in range(start_idx, end_idx):
            day_rain = np.asarray(
                self._extract_daily_matrix(spatial_rain, t + 1), dtype=np.float64
            )
            if day_rain.shape != rain_matrix.shape:
                day_rain = np.full(rain_matrix.shape, float(np.mean(day_rain)))
            soil_moisture_proxy = soil_moisture_proxy * decay_k + day_rain

        return np.clip(soil_moisture_proxy, 10.0, 100.0)

    def generate_surface_state(
        self,
        year: int,
        day_of_year: int,
        region: str,
    ) -> Dict[str, np.ndarray | float | int]:
        """
        Fuse rainfall and temperature matrices to derive a soil moisture proxy for a region.
        """
        bbox = self._region_bbox(region)
        rain_da, rain_year = self.fetch_live_variable("rain", year)
        tmax_da, tmax_year = self.fetch_live_variable("tmax", year)

        spatial_rain = self._crop_to_bbox(rain_da, bbox)
        spatial_tmax = self._crop_to_bbox(tmax_da, bbox)

        rain_matrix = self._extract_daily_matrix(spatial_rain, day_of_year)
        tmax_matrix = self._extract_daily_matrix(spatial_tmax, day_of_year)

        tmin_da, _ = self.fetch_live_variable("tmin", year)
        spatial_tmin = self._crop_to_bbox(tmin_da, bbox)
        tmin_matrix = self._extract_daily_matrix(spatial_tmin, day_of_year)

        soil_moisture = self.compute_soil_moisture_proxy(
            spatial_rain, tmax_matrix, day_of_year
        )

        if rain_matrix.ndim != 2:
            raise ValueError(f"Expected 2D rainfall slice, got shape {rain_matrix.shape}")

        return {
            "rainfall": rain_matrix,
            "temperature_max": tmax_matrix,
            "temperature_min": tmin_matrix,
            "temperature": tmax_matrix,
            "soil_moisture": soil_moisture,
            "operational_year_rain": rain_year,
            "operational_year_temp": tmax_year,
        }

    def slice_regional_from_layer(
        self,
        ds: xr.DataArray,
        region: str,
    ) -> np.ndarray:
        """Extract a 2D regional matrix from a time-less or pre-sliced layer."""
        bbox = self._region_bbox(region)
        regional = self._crop_to_bbox(ds, bbox)
        return np.asarray(regional.values, dtype=np.float64)

    def slice_regional_matrix(
        self,
        ds: xr.DataArray,
        region: str,
        day_of_year: int,
    ) -> np.ndarray:
        """
        Extract a 2D regional matrix for the given day-of-year from a full-India layer.
        """
        bbox = self._region_bbox(region)
        cropped = self._crop_to_bbox(ds, bbox)
        matrix = self._extract_daily_matrix(cropped, day_of_year)
        if matrix.ndim != 2:
            raise ValueError(
                f"Expected 2D regional slice, got shape {matrix.shape}"
            )
        return matrix
