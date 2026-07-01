"""
Climate scenario interception and AI-style spatial super-resolution downscaler.
"""

from __future__ import annotations

from typing import Dict

import numpy as np
from scipy.interpolate import RegularGridInterpolator


class ClimateCoreDownscaler:
    """Applies physical parameter shifts and bicubic super-resolution upscaling."""

    def execute_ai_downscale(
        self,
        coarse_matrix: np.ndarray,
        factor: int = 4,
        prec_multiplier: float = 1.0,
        temp_bias: float = 0.0,
    ) -> Dict[str, list]:
        """
        Scenario-modify a coarse grid and upscale via RegularGridInterpolator (order=3 bicubic).
        """
        if factor < 1:
            raise ValueError("Resolution factor must be >= 1")

        arr = np.asarray(coarse_matrix, dtype=np.float64)
        if arr.ndim != 2:
            raise ValueError(f"coarse_matrix must be 2D, received shape {arr.shape}")

        modified_matrix = arr * prec_multiplier + temp_bias
        modified_matrix = np.clip(modified_matrix, 0.0, None)

        rows, cols = arr.shape
        src_y = np.arange(rows, dtype=np.float64)
        src_x = np.arange(cols, dtype=np.float64)

        interpolator = RegularGridInterpolator(
            (src_y, src_x),
            modified_matrix,
            method="cubic",
            bounds_error=False,
            fill_value=float(np.nanmean(modified_matrix)),
        )

        tgt_y = np.linspace(0, rows - 1, rows * factor)
        tgt_x = np.linspace(0, cols - 1, cols * factor)
        mesh_y, mesh_x = np.meshgrid(tgt_y, tgt_x, indexing="ij")
        sample_pts = np.stack([mesh_y.ravel(), mesh_x.ravel()], axis=-1)
        upscaled = interpolator(sample_pts).reshape(rows * factor, cols * factor)
        upscaled = np.clip(upscaled, 0.0, None)

        # Spatial uncertainty from local gradient magnitude on the upscaled field
        gy, gx = np.gradient(upscaled)
        gradient_mag = np.sqrt(gy**2 + gx**2)
        variance = 0.05 * upscaled + 0.15 * gradient_mag
        variance = np.clip(variance, 0.0, None)

        return {
            "high_res_data": upscaled.tolist(),
            "uncertainty_map": variance.tolist(),
        }
