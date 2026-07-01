"""Region configuration loader for digital twin pilots."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config" / "regions"

_DEFAULTS: Dict[str, Any] = {
    "flood_thresholds": {"infrastructure_critical_m": 0.3, "social_high_exposure_m": 0.5},
    "human_risk": {"manning_n": 0.035, "channel_slope": 0.02, "slope_deg": 10.0},
    "routing": {"cell_size_m": 250.0, "infiltration_mm": 5.0, "routing_hours": 6.0, "n_steps": 12},
    "cart_weights": {"flood": 0.35, "human": 0.30, "infrastructure": 0.20, "social": 0.15},
    "imd": {"realtime_window_days": 7, "use_realtime_default": False},
    "ensemble": {
        "enabled_default": False,
        "member_count": 5,
        "multipliers": [0.7, 1.0, 1.3, 1.6, 2.0],
    },
    "drought": {"climatology_years": 5, "enabled_default": True},
    "validation": {"export_csv": True},
}


def _merge_defaults(data: Dict[str, Any]) -> Dict[str, Any]:
    merged = {**_DEFAULTS, **data}
    for key in _DEFAULTS:
        if isinstance(_DEFAULTS[key], dict) and key in data:
            merged[key] = {**_DEFAULTS[key], **data[key]}
    return merged


def _bbox_from_raw(data: Dict[str, Any]) -> Dict[str, float]:
    if "bbox" in data and data["bbox"]:
        return dict(data["bbox"])
    required = ("lat_min", "lat_max", "lon_min", "lon_max")
    if all(k in data for k in required):
        return {k: float(data[k]) for k in required}
    return {}


def _resolve_yaml_path(region_name: str) -> Path | None:
    slug = region_name.lower().replace(" ", "_").replace("-", "_")
    direct = CONFIG_DIR / f"{slug}.yaml"
    if direct.is_file():
        return direct

    for path in CONFIG_DIR.glob("*.yaml"):
        with path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        candidates = {
            str(data.get("region", "")).lower(),
            str(data.get("display_name", "")).lower(),
            str(data.get("region_id", "")).lower().replace("-", "_"),
            path.stem.lower(),
        }
        if region_name.lower() in candidates or slug in candidates:
            return path
    return None


def load_region_config(region_name: str) -> Dict[str, Any]:
    """Load YAML region config; falls back to defaults if file missing."""
    path = _resolve_yaml_path(region_name)
    if path is None:
        return {"region": region_name, **_DEFAULTS}

    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    merged = _merge_defaults(data)
    merged["region"] = data.get("region") or data.get("display_name") or region_name
    merged["region_id"] = data.get("region_id", path.stem)

    bbox = _bbox_from_raw(data)
    if bbox:
        merged["bbox"] = bbox

    roughness = data.get("hydraulic_roughness")
    if roughness is not None:
        merged.setdefault("human_risk", {})
        merged["human_risk"]["manning_n"] = float(roughness)

    return merged


def list_region_profiles() -> List[Dict[str, Any]]:
    """Return all registered pilot regions from YAML profiles."""
    profiles: List[Dict[str, Any]] = []
    if not CONFIG_DIR.is_dir():
        return profiles

    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        with path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        display = data.get("region") or data.get("display_name") or path.stem.replace("_", " ").title()
        bbox = _bbox_from_raw(data)
        profiles.append(
            {
                "region_id": data.get("region_id", path.stem),
                "display_name": display,
                "bbox": bbox,
                "hydraulic_roughness": data.get(
                    "hydraulic_roughness",
                    data.get("human_risk", {}).get("manning_n", 0.035),
                ),
            }
        )
    return profiles


def list_region_names() -> List[str]:
    """Display names for all configured regions."""
    names = [p["display_name"] for p in list_region_profiles()]
    return names or ["Pune Catchment"]


def region_bbox_dict(region_name: str) -> Dict[str, float]:
    """Bounding box for a region as lat/lon min/max dict."""
    cfg = load_region_config(region_name)
    bbox = cfg.get("bbox") or {}
    if not bbox:
        raise ValueError(f"No bounding box configured for region '{region_name}'")
    return {
        "lat_min": float(bbox["lat_min"]),
        "lat_max": float(bbox["lat_max"]),
        "lon_min": float(bbox["lon_min"]),
        "lon_max": float(bbox["lon_max"]),
    }


def build_region_bounds_registry() -> Dict[str, Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Legacy REGION_BOUNDS map: display_name → ((lat_lo, lat_hi), (lon_lo, lon_hi))."""
    registry: Dict[str, Tuple[Tuple[float, float], Tuple[float, float]]] = {}
    for profile in list_region_profiles():
        bbox = profile.get("bbox") or {}
        if not bbox:
            continue
        registry[profile["display_name"]] = (
            (float(bbox["lat_min"]), float(bbox["lat_max"])),
            (float(bbox["lon_min"]), float(bbox["lon_max"])),
        )
    if not registry:
        registry["Pune Catchment"] = ((18.0, 19.0), (73.5, 74.5))
    return registry
