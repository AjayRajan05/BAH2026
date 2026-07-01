"""
Live OpenStreetMap power-grid infrastructure risk assessment against flood depths.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

import numpy as np
import requests

from src.sector_apps.grid_mapping import latlon_to_grid_index

logger = logging.getLogger(__name__)

OVERPASS_URL = "http://overpass-api.de/api/interpreter"
OVERPASS_FALLBACK_URL = "https://overpass.kumi.systems/api/interpreter"
FLOOD_CRITICAL_THRESHOLD_M = 0.3
REQUEST_TIMEOUT_S = 45


def _build_overpass_query(lat_min: float, lon_min: float, lat_max: float, lon_max: float) -> str:
    return f"""
[out:json][timeout:30];
(
  node["power"="substation"]({lat_min},{lon_min},{lat_max},{lon_max});
  way["power"="line"]({lat_min},{lon_min},{lat_max},{lon_max});
);
out center body;
"""


def fetch_osm_infrastructure_risk(bbox: dict, flood_depths: list) -> list:
    """
    Query live OSM substations and transmission lines; flag assets by flood depth.

    Parameters
    ----------
    bbox : dict
        Keys: lat_min, lat_max, lon_min, lon_max
    flood_depths : list
        2D nested list of high-resolution flood depth values (metres)
    """
    lat_min = float(bbox["lat_min"])
    lat_max = float(bbox["lat_max"])
    lon_min = float(bbox["lon_min"])
    lon_max = float(bbox["lon_max"])

    depth_grid = np.asarray(flood_depths, dtype=np.float64)
    if depth_grid.ndim != 2:
        raise ValueError(f"flood_depths must be 2D, got shape {depth_grid.shape}")

    n_rows, n_cols = depth_grid.shape
    query = _build_overpass_query(lat_min, lon_min, lat_max, lon_max)

    headers = {
        "User-Agent": "IndiaClimateDigitalTwin/1.0 (BAH2026; climate-twin@open-energy)",
    }

    elements: List[Dict[str, Any]] = []
    for endpoint in (OVERPASS_URL, OVERPASS_FALLBACK_URL):
        try:
            response = requests.post(
                endpoint,
                data={"data": query},
                headers=headers,
                timeout=REQUEST_TIMEOUT_S,
            )
            response.raise_for_status()
            elements = response.json().get("elements", [])
            logger.info(
                "OSM Overpass returned %d infrastructure features from %s.",
                len(elements),
                endpoint,
            )
            break
        except requests.RequestException as exc:
            logger.warning("Overpass API request failed at %s: %s", endpoint, exc)

    if not elements:
        return []

    parsed: List[Dict[str, Any]] = []
    for element in elements:
        tags = element.get("tags", {})
        power_type = tags.get("power", "unknown")

        if element.get("type") == "node":
            lat = element.get("lat")
            lon = element.get("lon")
        elif "center" in element:
            lat = element["center"].get("lat")
            lon = element["center"].get("lon")
        else:
            continue

        if lat is None or lon is None:
            continue

        row, col = latlon_to_grid_index(
            float(lat), float(lon),
            lat_min, lat_max, lon_min, lon_max,
            n_rows, n_cols,
        )
        depth_m = float(depth_grid[row, col])
        risk_status = "CRITICAL" if depth_m > FLOOD_CRITICAL_THRESHOLD_M else "OPERATIONAL"

        parsed.append({
            "id": element.get("id"),
            "name": tags.get("name", f"{power_type}-{element.get('id')}"),
            "power_type": power_type,
            "lat": float(lat),
            "lon": float(lon),
            "grid_row": row,
            "grid_col": col,
            "flood_depth_m": round(depth_m, 4),
            "risk_status": risk_status,
        })

    return parsed
