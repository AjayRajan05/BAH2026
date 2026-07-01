"""
Live OpenStreetMap social-infrastructure exposure against flood hazard grids.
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
REQUEST_TIMEOUT_S = 45
HUMAN_UNSAFE_CLASSES = frozenset({"SLIDING", "TOPPLING", "DROWNING"})


def _build_social_query(lat_min: float, lon_min: float, lat_max: float, lon_max: float) -> str:
    return f"""
[out:json][timeout:30];
(
  node["amenity"="hospital"]({lat_min},{lon_min},{lat_max},{lon_max});
  node["amenity"="school"]({lat_min},{lon_min},{lat_max},{lon_max});
  node["amenity"="clinic"]({lat_min},{lon_min},{lat_max},{lon_max});
  node["emergency"="assembly_point"]({lat_min},{lon_min},{lat_max},{lon_max});
  way["amenity"="hospital"]({lat_min},{lon_min},{lat_max},{lon_max});
  way["amenity"="school"]({lat_min},{lon_min},{lat_max},{lon_max});
);
out center body;
"""


def _classify_social_risk(
    flood_depth_m: float,
    human_class: str,
    facility_type: str,
) -> str:
    if human_class in HUMAN_UNSAFE_CLASSES or flood_depth_m > 0.5:
        return "HIGH"
    if flood_depth_m > 0.2 or human_class == "SLIDING":
        return "MODERATE"
    return "LOW"


def fetch_social_exposure_risk(
    bbox: dict,
    flood_depths: list,
    human_class_grid: list | None = None,
) -> list:
    """
    Query OSM hospitals, schools, clinics, and assembly points; assess compound exposure.
    """
    lat_min = float(bbox["lat_min"])
    lat_max = float(bbox["lat_max"])
    lon_min = float(bbox["lon_min"])
    lon_max = float(bbox["lon_max"])

    depth_grid = np.asarray(flood_depths, dtype=np.float64)
    class_grid = (
        np.asarray(human_class_grid, dtype=object)
        if human_class_grid is not None
        else None
    )
    n_rows, n_cols = depth_grid.shape

    headers = {
        "User-Agent": "IndiaClimateDigitalTwin/1.0 (BAH2026; cart-social-exposure)",
    }

    elements: List[Dict[str, Any]] = []
    query = _build_social_query(lat_min, lon_min, lat_max, lon_max)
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
                "OSM social exposure query returned %d facilities from %s.",
                len(elements),
                endpoint,
            )
            break
        except requests.RequestException as exc:
            logger.warning("Social Overpass query failed at %s: %s", endpoint, exc)

    if not elements:
        return []

    parsed: List[Dict[str, Any]] = []
    for element in elements:
        tags = element.get("tags", {})
        facility_type = tags.get("amenity") or tags.get("emergency", "facility")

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
            float(lat), float(lon), lat_min, lat_max, lon_min, lon_max, n_rows, n_cols,
        )
        depth_m = float(depth_grid[row, col])
        human_class = (
            str(class_grid[row, col]) if class_grid is not None else "STABLE"
        )
        exposure = _classify_social_risk(depth_m, human_class, facility_type)

        parsed.append({
            "id": element.get("id"),
            "name": tags.get("name", f"{facility_type}-{element.get('id')}"),
            "facility_type": facility_type,
            "lat": float(lat),
            "lon": float(lon),
            "grid_row": row,
            "grid_col": col,
            "flood_depth_m": round(depth_m, 4),
            "human_risk_class": human_class,
            "exposure_level": exposure,
        })

    return parsed
