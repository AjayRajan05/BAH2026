"""
Central FastAPI server for the AI-Powered Digital Twin of India's Climate.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from scipy.ndimage import zoom

# Ensure project root is on sys.path when launched via `uvicorn main:app`
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.region_config import (
    list_region_names,
    list_region_profiles,
    load_region_config,
    region_bbox_dict,
)
from src.data.imd_engine import IMDDatasetEngine
from src.models.drought_stress import compute_drought_stress_index
from src.models.downscaler import ClimateCoreDownscaler
from src.models.scenario_ensemble import (
    default_ensemble_multipliers,
    run_precipitation_ensemble,
)
from src.validation.diagnostics import build_validation_bundle, export_validation_csv
from src.sector_apps.compound_risk import compute_compound_scores, generate_adaptation_narrative
from src.sector_apps.energy_twin import fetch_osm_infrastructure_risk
from src.sector_apps.human_risk import assess_human_risk
from src.sector_apps.matlab_bridge import MATLABHydrologyTwin
from src.sector_apps.social_exposure import fetch_social_exposure_risk

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("climate_digital_twin")

app = FastAPI(
    title="AI-Powered Digital Twin of India's Climate",
    description="Live IMD ingestion, AI downscaling, HydroPol2D routing, CART compound risk",
    version="1.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy singletons — MATLAB engine startup is expensive
_imd_engine: Optional[IMDDatasetEngine] = None
_downscaler: Optional[ClimateCoreDownscaler] = None
_hydro_twin: Optional[MATLABHydrologyTwin] = None


class SimulateRequest(BaseModel):
    region: str = Field(default="Pune Catchment", examples=["Pune Catchment", "Indo-Gangetic Plain"])
    year: int = Field(default=2025, ge=1901, le=2100)
    day: int = Field(default=210, ge=1, le=366)
    prec_multiplier: float = Field(default=1.5, ge=0.1, le=5.0)
    temp_bias: float = Field(default=1.2, ge=-10.0, le=10.0)
    downscale_factor: int = Field(default=4, ge=1, le=16)
    use_realtime_imd: bool = Field(default=False)
    run_ensemble: bool = Field(default=False)
    compute_drought: bool = Field(default=True)
    export_validation: bool = Field(default=True)


class TimeSeriesRequest(BaseModel):
    region: str = Field(default="Pune Catchment")
    year: int = Field(default=2024, ge=1901, le=2100)
    day: int = Field(default=200, ge=1, le=359)
    window_days: int = Field(default=7, ge=1, le=14)
    prec_multiplier: float = Field(default=1.5, ge=0.1, le=5.0)
    temp_bias: float = Field(default=0.0, ge=-10.0, le=10.0)
    downscale_factor: int = Field(default=4, ge=1, le=16)


def _get_imd_engine() -> IMDDatasetEngine:
    global _imd_engine
    if _imd_engine is None:
        _imd_engine = IMDDatasetEngine()
    return _imd_engine


def _get_downscaler() -> ClimateCoreDownscaler:
    global _downscaler
    if _downscaler is None:
        _downscaler = ClimateCoreDownscaler()
    return _downscaler


def _get_hydro_twin() -> MATLABHydrologyTwin:
    global _hydro_twin
    if _hydro_twin is None:
        _hydro_twin = MATLABHydrologyTwin()
    return _hydro_twin


def _region_bbox(region: str) -> Dict[str, float]:
    supported = list_region_names()
    if region not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported region '{region}'. Choose from: {supported}",
        )
    return region_bbox_dict(region)


def _upscale_field(coarse: np.ndarray, target_shape: tuple[int, int]) -> np.ndarray:
    if coarse.shape == target_shape:
        return coarse
    factors = (
        target_shape[0] / coarse.shape[0],
        target_shape[1] / coarse.shape[1],
    )
    return zoom(coarse, factors, order=1)


@app.get("/api/regions")
def list_regions() -> Dict[str, Any]:
    return {"regions": list_region_profiles()}


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok", "service": "india-climate-digital-twin"}


@app.post("/api/simulate")
def simulate_pipeline(payload: SimulateRequest) -> Dict[str, Any]:
    """
    End-to-end digital twin pipeline:
    IMD ingest → regional slice → AI downscale → HydroPol2D routing → OSM risk audit.
    """
    try:
        bbox = _region_bbox(payload.region)
        region_config = load_region_config(payload.region)
        imd_engine = _get_imd_engine()
        downscaler = _get_downscaler()
        hydro_twin = _get_hydro_twin()

        logger.info(
            "Pipeline start | region=%s year=%d day=%d prec=%.2f temp_bias=%.2f",
            payload.region,
            payload.year,
            payload.day,
            payload.prec_multiplier,
            payload.temp_bias,
        )

        # 1. Live IMD surface state — rainfall, temperature, soil moisture proxy
        imd_cfg = region_config.get("imd", {})
        window_days = int(imd_cfg.get("realtime_window_days", 7))
        use_realtime = payload.use_realtime_imd or imd_cfg.get("use_realtime_default", False)

        surface_state = imd_engine.generate_surface_state(
            payload.year, payload.day, payload.region
        )
        coarse_matrix = np.asarray(surface_state["rainfall"], dtype=np.float64)
        soil_moisture_coarse = np.asarray(surface_state["soil_moisture"], dtype=np.float64)
        temperature_coarse = np.asarray(surface_state["temperature"], dtype=np.float64)
        operational_year = int(surface_state.get("operational_year_rain", payload.year))

        if use_realtime:
            monsoon_layer = imd_engine.fetch_realtime_state(
                payload.year, var_type="rain", window_days=window_days
            )
            coarse_matrix = imd_engine.slice_regional_from_layer(
                monsoon_layer, payload.region
            )
            imd_data_mode = monsoon_layer.attrs.get("data_mode", "IMD_realtime_window")
            operational_year = int(
                monsoon_layer.attrs.get("operational_year", operational_year)
            )
        else:
            monsoon_layer = imd_engine.fetch_live_monsoon_layer(payload.year, var_type="rain")
            imd_data_mode = "IMD_annual_day"

        # 1b. Drought stress index (SPI proxy from multi-year IMD climatology)
        drought_stress: Dict[str, Any] = {}
        drought_cfg = region_config.get("drought", {})
        if payload.compute_drought and drought_cfg.get("enabled_default", True):
            drought_stress = compute_drought_stress_index(
                imd_engine,
                payload.region,
                payload.year,
                payload.day,
                climatology_years=int(drought_cfg.get("climatology_years", 5)),
                current_layer=monsoon_layer if not use_realtime else None,
            )

        # 2. Scenario ensemble (optional uncertainty band)
        ensemble_result: Dict[str, Any] | None = None
        ens_cfg = region_config.get("ensemble", {})
        if payload.run_ensemble or ens_cfg.get("enabled_default", False):
            multipliers = ens_cfg.get("multipliers") or default_ensemble_multipliers(
                payload.prec_multiplier,
                size=int(ens_cfg.get("member_count", 5)),
            )
            ensemble_result = run_precipitation_ensemble(
                coarse_matrix,
                downscaler,
                hydro_twin,
                multipliers=multipliers,
                downscale_factor=payload.downscale_factor,
                temp_bias=payload.temp_bias,
                region_config=region_config,
            )

        # 3. AI downscale + climate scenario modification (central scenario)
        downscale_result = downscaler.execute_ai_downscale(
            coarse_matrix,
            factor=payload.downscale_factor,
            prec_multiplier=payload.prec_multiplier,
            temp_bias=payload.temp_bias,
        )
        high_res_rain = downscale_result["high_res_data"]
        rain_shape = (len(high_res_rain), len(high_res_rain[0]) if high_res_rain else 0)
        soil_moisture_hr = _upscale_field(soil_moisture_coarse, rain_shape).tolist()

        # 4. Phase-B HydroPol2D routing — soil moisture modulates infiltration
        if ensemble_result:
            routing_result = hydro_twin.compute_physics_routing(
                ensemble_result["rainfall_p50"],
                region_config=region_config,
                soil_moisture_pct=soil_moisture_hr,
            )
            flood_depths = routing_result["flood_depth_m"]
        else:
            routing_result = hydro_twin.compute_physics_routing(
                high_res_rain,
                region_config=region_config,
                soil_moisture_pct=soil_moisture_hr,
            )
            flood_depths = routing_result["flood_depth_m"]
        velocities = routing_result["velocity_m_s"]

        # 4. OSM energy infrastructure vulnerability
        infrastructure = fetch_osm_infrastructure_risk(bbox, flood_depths)

        # 5. Human instability — native flag=3 when routing provides class grid
        human_risk = assess_human_risk(
            flood_depths,
            velocities=velocities,
            human_class_grid=routing_result.get("human_class_grid"),
            classifier="flag3",
        )

        # 6. OSM social infrastructure exposure
        social_assets = fetch_social_exposure_risk(
            bbox, flood_depths, human_risk["class_grid"]
        )

        # 7. Compound Adaptation Risk Twin (CART) scoring + narrative
        compound = compute_compound_scores(
            flood_depths, human_risk, infrastructure, social_assets
        )

        # 8. Aggregate metrics
        rain_arr = np.asarray(high_res_rain, dtype=np.float64)
        flood_arr = np.asarray(flood_depths, dtype=np.float64)
        critical_assets = sum(1 for a in infrastructure if a["risk_status"] == "CRITICAL")
        high_social = sum(1 for a in social_assets if a["exposure_level"] == "HIGH")

        operational_year = int(
            monsoon_layer.attrs.get("operational_year", operational_year)
        )

        metrics = {
            "peak_daily_rainfall_mm": round(float(rain_arr.max()), 2),
            "mean_rainfall_mm": round(float(rain_arr.mean()), 2),
            "mean_temperature_c": round(float(temperature_coarse.mean()) + payload.temp_bias, 2),
            "peak_temperature_c": round(float(temperature_coarse.max()) + payload.temp_bias, 2),
            "mean_soil_saturation_pct": round(float(soil_moisture_coarse.mean()), 2),
            "max_flood_depth_m": round(float(flood_arr.max()), 4),
            "total_assets_scanned": len(infrastructure),
            "assets_compromised": critical_assets,
            "assets_operational": len(infrastructure) - critical_assets,
            "unsafe_human_cells": human_risk["summary"]["unsafe_cells"],
            "social_facilities_scanned": len(social_assets),
            "social_high_exposure": high_social,
            "max_compound_score": compound["summary"]["max_cas"],
            "high_risk_cells": compound["summary"]["high_risk_cells"],
            "max_velocity_m_s": human_risk["summary"].get("max_velocity_m_s", 0.0),
            "routing_engine": routing_result.get("routing_engine", "unknown"),
            "drought_spi": drought_stress.get("spi_proxy", 0.0),
            "drought_stress_level": drought_stress.get("stress_level", "UNKNOWN"),
            "imd_data_mode": imd_data_mode,
        }

        narrative = generate_adaptation_narrative(
            region=payload.region,
            day_of_year=payload.day,
            prec_multiplier=payload.prec_multiplier,
            metrics=metrics,
            human_summary=human_risk["summary"],
            compound_summary=compound["summary"],
            infrastructure=infrastructure,
            social_assets=social_assets,
            drought_stress=drought_stress or None,
            ensemble_summary=ensemble_result,
        )

        validation_bundle = build_validation_bundle(
            region=payload.region,
            rainfall_mm=high_res_rain,
            flood_depth_m=flood_depths,
            routing_engine=routing_result.get("routing_engine", "unknown"),
            human_summary=human_risk["summary"],
            infiltration_mm=float(region_config.get("routing", {}).get("infiltration_mm", 5.0)),
            cell_size_m=float(region_config.get("routing", {}).get("cell_size_m", 250.0)),
        )
        validation_paths: Dict[str, str] = {}
        val_cfg = region_config.get("validation", {})
        if payload.export_validation and val_cfg.get("export_csv", True):
            validation_paths = export_validation_csv(validation_bundle)

        layers_out = {
                "coarse_rainfall": coarse_matrix.tolist(),
                "high_res_rainfall": high_res_rain,
                "uncertainty_map": downscale_result["uncertainty_map"],
                "soil_moisture_pct": soil_moisture_coarse.tolist(),
                "temperature_c": temperature_coarse.tolist(),
                "flood_depths": flood_depths,
                "velocity_m_s": velocities,
                "human_instability_index": human_risk["instability_index"],
                "human_risk_classes": human_risk["class_grid"],
                "compound_adaptation_score": compound["cas_grid"],
            }
        if ensemble_result:
            layers_out["flood_depth_p10"] = ensemble_result["flood_depth_p10"]
            layers_out["flood_depth_p90"] = ensemble_result["flood_depth_p90"]
            layers_out["flood_depth_std"] = ensemble_result["flood_depth_std"]

        return {
            "metadata": {
                "region": payload.region,
                "requested_year": payload.year,
                "operational_year": operational_year,
                "day_of_year": payload.day,
                "bbox": bbox,
                "downscale_factor": payload.downscale_factor,
                "prec_multiplier": payload.prec_multiplier,
                "temp_bias": payload.temp_bias,
                "grid_shape": {
                    "coarse": list(coarse_matrix.shape),
                    "high_res": [len(high_res_rain), len(high_res_rain[0]) if high_res_rain else 0],
                },
                "cart_version": "1.2",
                "routing_engine": routing_result.get("routing_engine"),
                "human_classifier": "HydroPol2D_flag3",
                "imd_data_mode": imd_data_mode,
                "realtime_window_days": window_days if use_realtime else 0,
                "surface_state": {
                    "imd_temperature_source": "tmax",
                    "soil_moisture_model": "API_decay",
                },
            },
            "metrics": metrics,
            "narrative": narrative,
            "layers": layers_out,
            "drought_stress": drought_stress,
            "ensemble": ensemble_result,
            "validation": {
                "bundle": validation_bundle,
                "export_paths": validation_paths,
            },
            "routing": routing_result,
            "human_risk": human_risk,
            "compound_risk": compound,
            "infrastructure": infrastructure,
            "social_exposure": social_assets,
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Pipeline execution failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/simulate/timeseries")
def run_time_series_twin(payload: TimeSeriesRequest) -> Dict[str, Any]:
    """
    Sequential multi-day state progression for trend visualization.
    Lighter than full CART — aggregates daily peak rain, soil saturation, and grid risk.
    """
    try:
        bbox = _region_bbox(payload.region)
        region_config = load_region_config(payload.region)
        imd_engine = _get_imd_engine()
        downscaler = _get_downscaler()
        hydro_twin = _get_hydro_twin()

        timeline: list[Dict[str, Any]] = []
        end_day = min(payload.day + payload.window_days, 365)

        for current_day in range(payload.day, end_day):
            surface_state = imd_engine.generate_surface_state(
                payload.year, current_day, payload.region
            )
            coarse_matrix = np.asarray(surface_state["rainfall"], dtype=np.float64)
            soil_coarse = np.asarray(surface_state["soil_moisture"], dtype=np.float64)

            downscale_result = downscaler.execute_ai_downscale(
                coarse_matrix,
                factor=payload.downscale_factor,
                prec_multiplier=payload.prec_multiplier,
                temp_bias=payload.temp_bias,
            )
            high_res_rain = downscale_result["high_res_data"]
            rain_shape = (len(high_res_rain), len(high_res_rain[0]) if high_res_rain else 0)
            soil_hr = _upscale_field(soil_coarse, rain_shape).tolist()

            routing_result = hydro_twin.compute_physics_routing(
                high_res_rain,
                region_config=region_config,
                soil_moisture_pct=soil_hr,
            )
            flood_depths = routing_result["flood_depth_m"]
            grid_vulnerabilities = fetch_osm_infrastructure_risk(bbox, flood_depths)

            timeline.append(
                {
                    "day": current_day,
                    "peak_rainfall_mm": round(float(coarse_matrix.max()), 2),
                    "mean_temperature_c": round(
                        float(surface_state["temperature"].mean()) + payload.temp_bias, 2
                    ),
                    "mean_soil_saturation_pct": round(float(soil_coarse.mean()), 2),
                    "max_flood_depth_m": round(float(np.max(flood_depths)), 4),
                    "compromised_assets": sum(
                        1 for a in grid_vulnerabilities if a["risk_status"] == "CRITICAL"
                    ),
                    "assets_scanned": len(grid_vulnerabilities),
                    "routing_engine": routing_result.get("routing_engine", "unknown"),
                }
            )

        return {
            "region": payload.region,
            "year": payload.year,
            "window_start_doy": payload.day,
            "window_days": len(timeline),
            "bbox": bbox,
            "timeline": timeline,
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Time series pipeline failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# Mount zero-compile React frontend (must be last route)
frontend_dir = PROJECT_ROOT / "frontend"
if frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="static")
