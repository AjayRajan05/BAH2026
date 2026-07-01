"""Shared lat/lon to flood-grid coordinate mapping."""

from __future__ import annotations

import numpy as np


def latlon_to_grid_index(
    lat: float,
    lon: float,
    lat_min: float,
    lat_max: float,
    lon_min: float,
    lon_max: float,
    n_rows: int,
    n_cols: int,
) -> tuple[int, int]:
    lat_frac = (lat - lat_min) / max(lat_max - lat_min, 1e-9)
    lon_frac = (lon - lon_min) / max(lon_max - lon_min, 1e-9)
    row = int(np.clip(np.floor(lat_frac * n_rows), 0, n_rows - 1))
    col = int(np.clip(np.floor(lon_frac * n_cols), 0, n_cols - 1))
    return row, col
