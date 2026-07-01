"""
Native MATLAB Engine bridge to HydroPol2D hydrodynamic routing routines.
Phase B: local-inertial physics router with velocity + Human_risk flag=3 output.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict

import numpy as np

from src.sector_apps.physics_router import route_local_inertial

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
HYDROPOL2D_PATH = PROJECT_ROOT / "src" / "sector_apps" / "hydropol2d"
PUNE_WORKSPACE = HYDROPOL2D_PATH / "pune_catchment"

_CODE_TO_CLASS = {0: "STABLE", 1: "SLIDING", 2: "TOPPLING", 3: "DROWNING"}


class MATLABHydrologyTwin:
    """Connects Python pipeline to HydroPol2D physics routing + human risk."""

    def __init__(self) -> None:
        self.eng = None
        self._matlab_available = False
        self._bootstrap_matlab()

    def _bootstrap_matlab(self) -> None:
        try:
            import matlab.engine

            logger.info("Starting MATLAB Engine for HydroPol2D Phase-B routing...")
            self.eng = matlab.engine.start_matlab()
            for path in (HYDROPOL2D_PATH, PUNE_WORKSPACE):
                self.eng.addpath(self.eng.genpath(str(path).replace("\\", "/")), nargout=0)
            self._matlab_available = True
            logger.info("MATLAB Engine online with Pune workspace mounted.")
        except Exception as exc:
            logger.warning(
                "MATLAB Engine unavailable (%s). Python local-inertial fallback enabled.",
                exc,
            )
            self._matlab_available = False

    def compute_physics_routing(
        self,
        high_res_rainfall: list,
        region_config: dict | None = None,
        soil_moisture_pct: list | np.ndarray | None = None,
    ) -> Dict[str, Any]:
        """
        Run Phase-B local-inertial routing with velocity and human-risk grids.

        Returns dict with flood_depth_m, velocity_m_s, human_class_grid, routing_engine.
        """
        rain_array = np.asarray(high_res_rainfall, dtype=np.float64)
        if rain_array.ndim != 2:
            raise ValueError(f"high_res_rainfall must be 2D, got shape {rain_array.shape}")

        routing_cfg = (region_config or {}).get("routing", {})

        if self._matlab_available and self.eng is not None:
            try:
                return self._matlab_physics_route(rain_array)
            except Exception as exc:
                logger.error("MATLAB physics routing failed: %s. Using Python fallback.", exc)

        result = route_local_inertial(
            rain_array,
            cell_size_m=float(routing_cfg.get("cell_size_m", 250.0)),
            manning_n=float((region_config or {}).get("human_risk", {}).get("manning_n", 0.035)),
            infiltration_mm=float(routing_cfg.get("infiltration_mm", 5.0)),
            routing_hours=float(routing_cfg.get("routing_hours", 6.0)),
            n_steps=int(routing_cfg.get("n_steps", 12)),
            soil_moisture_pct=soil_moisture_pct,
        )
        return self._format_python_result(result)

    def compute_flash_flood(self, high_res_rainfall: list) -> list:
        """Backward-compatible depth-only API."""
        return self.compute_physics_routing(high_res_rainfall)["flood_depth_m"]

    def _matlab_physics_route(self, rain_array: np.ndarray) -> Dict[str, Any]:
        import matlab

        matlab_matrix = matlab.double(rain_array.tolist())
        self.eng.workspace["dt_rainfall_in"] = matlab_matrix
        self.eng.eval("dt_routing_out = DigitalTwin_PhysicsRouter(dt_rainfall_in);", nargout=0)

        out = self.eng.workspace["dt_routing_out"]
        depth = np.array(out["flood_depth_m"], dtype=np.float64)
        velocity = np.array(out["velocity_m_s"], dtype=np.float64)
        codes = np.array(out["human_class_codes"], dtype=np.int32)

        class_grid = np.vectorize(_CODE_TO_CLASS.get)(codes)
        engine = str(out["routing_engine"]) if "routing_engine" in out else "HydroPol2D_LocalInertial"

        return {
            "flood_depth_m": depth.tolist(),
            "velocity_m_s": velocity.tolist(),
            "human_class_grid": class_grid.tolist(),
            "human_class_codes": codes.tolist(),
            "routing_engine": engine,
        }

    @staticmethod
    def _format_python_result(result: dict) -> Dict[str, Any]:
        codes = result["human_class_codes"]
        if hasattr(codes, "tolist"):
            codes = codes.tolist()
        grid = result["human_class_grid"]
        if hasattr(grid, "tolist"):
            grid = grid.tolist()
        depth = result["flood_depth_m"]
        velocity = result["velocity_m_s"]
        return {
            "flood_depth_m": depth.tolist() if hasattr(depth, "tolist") else depth,
            "velocity_m_s": velocity.tolist() if hasattr(velocity, "tolist") else velocity,
            "human_class_grid": grid,
            "human_class_codes": codes,
            "routing_engine": result.get("routing_engine", "Python_LocalInertial"),
        }
