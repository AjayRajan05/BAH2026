import numpy as np
from .data.imd_engine import IMDDatasetEngine
from .models.downscaler import ClimateCoreDownscaler
from .sector_apps.matlab_bridge import MATLABHydrologyTwin
from .sector_apps.energy_twin import EnergyGridTwin

def run_digital_twin_pipeline(region, scenario_adjustments):
    """
    Orchestrates the entire Digital Twin pipeline:
    1. Ingests rainfall/temperature grid (IMD Layer).
    2. Slices grid to target region (e.g. Pune).
    3. Applies downscaling & scenario overrides (AI Core).
    4. Runs hydrodynamic routing (Sector Apps - Hydrology).
    5. Evaluates grid network vulnerabilities (Sector Apps - Energy).
    
    Parameters:
    -----------
    region : str
        Target region name (e.g. 'Pune Catchment').
    scenario_adjustments : dict
        Adjustments including:
        - factor: int (downscaling factor)
        - precipitation_multiplier: float
        - temperature_bias: float
        - default_flood_threshold: float
        
    Returns:
    --------
    results : dict
        A bundle containing metadata, summary metrics, and spatial grid layers.
    """
    data_engine = IMDDatasetEngine()
    downscaler = ClimateCoreDownscaler()
    hydro_twin = MATLABHydrologyTwin()
    energy_twin = EnergyGridTwin()
    
    factor = scenario_adjustments.get('factor', 4)
    multiplier = scenario_adjustments.get('precipitation_multiplier', 1.0)
    temp_bias = scenario_adjustments.get('temperature_bias', 0.0)
    flood_threshold = scenario_adjustments.get('default_flood_threshold', 0.5)
    
    print(f"[{region}] Ingesting meteorological grid...")
    baseline_grid = data_engine.get_regional_slice(region, spatial_tensor=None)
    
    print(f"[{region}] Running climate downscaler (Upscale Factor: {factor}x)...")
    downscaled_rain, uncertainty = downscaler.enhance_resolution(
        baseline_grid, 
        factor=factor, 
        precipitation_multiplier=multiplier, 
        temperature_bias=temp_bias
    )
    
    print(f"[{region}] Executing HydroPol2D routing solver...")
    flood_depth = hydro_twin.run_hydrology_twin(downscaled_rain)
    
    print(f"[{region}] Analyzing power infrastructure vulnerability...")
    evaluated_assets = energy_twin.evaluate_grid_stress(region, flood_depth, default_threshold=flood_threshold)
    
    # Compute summary stats
    mean_baseline_rain = float(baseline_grid.mean()) if hasattr(baseline_grid, 'mean') else float(np.mean(baseline_grid))
    mean_downscaled_rain = float(downscaled_rain.mean())
    max_flood_depth = float(flood_depth.max())
    
    critical_count = sum(1 for a in evaluated_assets if a["status"] == "Critical")
    at_risk_count = sum(1 for a in evaluated_assets if a["status"] == "At Risk")
    operational_count = sum(1 for a in evaluated_assets if a["status"] == "Operational")
    
    results = {
        "region": region,
        "metrics": {
            "avg_baseline_rain_mm": round(mean_baseline_rain, 2),
            "avg_downscaled_rain_mm": round(mean_downscaled_rain, 2),
            "max_flood_depth_m": round(max_flood_depth, 3),
            "total_assets_evaluated": len(evaluated_assets),
            "critical_assets": critical_count,
            "at_risk_assets": at_risk_count,
            "operational_assets": operational_count
        },
        "assets": evaluated_assets,
        "grids": {
            "baseline_rain": baseline_grid,
            "downscaled_rain": downscaled_rain,
            "uncertainty": uncertainty,
            "flood_depth": flood_depth
        }
    }
    print(f"[{region}] Digital Twin run completed successfully.")
    return results
