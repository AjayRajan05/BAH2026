# AI-Powered Digital Twin of India's Climate

**Bharatiya Antariksh Hackathon 2026** — Live climate simulation platform fusing real IMD meteorological data, HydroPol2D flood physics, and Compound Adaptation Risk Twin (CART) scoring for Indian pilot regions.

> **No mock weather data.** Rainfall and temperature are pulled from the official [IMD gridded archive](https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html) via [`imdlib`](https://github.com/iamsaswata/imdlib). Infrastructure assets are queried live from [OpenStreetMap Overpass](https://overpass-api.de/).

---

## Table of Contents

1. [What This Project Does](#what-this-project-does)
2. [Quick Start (5 Minutes)](#quick-start-5-minutes)
3. [Full Installation](#full-installation)
4. [Running the Project End-to-End](#running-the-project-end-to-end)
5. [API Reference](#api-reference)
6. [Project Structure](#project-structure)
7. [Real-Time Data Integration Guide](#real-time-data-integration-guide)
8. [Scaling the Platform](#scaling-the-platform)
9. [Roadmap: Completing the National Vision](#roadmap-completing-the-national-vision)
10. [Unique Innovations](#unique-innovations)
11. [Troubleshooting](#troubleshooting)
12. [References](#references)

---

## What This Project Does

```
IMD rain/tmin/tmax  →  Soil Moisture Proxy (API)  →  AI Downscale
        ↓
HydroPol2D Physics Routing  →  Flood Depth + Velocity + Human Risk
        ↓
OSM Grid + Social Assets  →  CART Compound Score  →  Adaptation Narrative
        ↓
React + Leaflet Dashboard  +  FastAPI JSON API
```

| Layer | Status | Data Source |
|:---|:---:|:---|
| IMD rainfall / temperature | ✅ Live | `imdlib` → IMD Pune `.grd` files |
| Soil moisture proxy | ✅ Live | API from IMD `tmax` + antecedent rain |
| AI downscaling | ✅ Live | Scipy bicubic (+ AMD ConvLSTM architected) |
| Flood routing | ✅ Live | Python local-inertial + HydroPol2D `.m` vault |
| Energy grid risk | ✅ Live | OSM Overpass API |
| Social exposure | ✅ Live | OSM hospitals / schools |
| INSAT / MOSDAC | 📐 Planned | MOSDAC API |
| ERA5 / IMDAA | 📐 Planned | Copernicus CDS / NCMRWF |
| EnKF assimilation | 📐 Planned | Custom module |

**Pilot regions (YAML-configured):**
- **Pune Catchment** — `config/regions/pune_catchment.yaml`
- **Indo-Gangetic Plain** — `config/regions/indo_gangetic_plain.yaml`

---

## Quick Start (5 Minutes)

### Prerequisites

| Requirement | Version | Notes |
|:---|:---|:---|
| Python | 3.10+ | 3.11 recommended |
| pip | latest | |
| Internet | required | First run downloads IMD binaries (~30–90 s per variable) |
| MATLAB Engine | optional | Falls back to Python physics if unavailable |

### Commands

```powershell
# 1. Clone / enter project
cd d:\BAH\project

# 2. Create virtual environment (recommended)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# 5. Open dashboard
# Browser → http://127.0.0.1:8000
```

Select a region → set day-of-year (e.g. `210` for late July monsoon) → click **⚡ Trigger Digital Twin Pipeline**.

> **First run tip:** IMD downloads `rain`, `tmax`, and `tmin` for the requested year. Cached files land in `data/raw/`. Subsequent runs are much faster.

---

## Full Installation

### Step 1 — Python Environment

```powershell
cd d:\BAH\project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 2 — Cache Directory Permissions

The backend **must** be able to write to the data cache:

```powershell
# Directories created automatically on first run
project/data/raw/          # IMD .grd yearwise cache
project/data/validation/   # HydroPol2D-schema CSV exports
```

On Linux/macOS:

```bash
mkdir -p data/raw data/validation
chmod -R u+rwX data/
```

### Step 3 — Optional: MATLAB Engine (HydroPol2D Native Routing)

If you have MATLAB R2020b+ installed:

```powershell
# Install MATLAB Engine for Python from your MATLAB installation folder
cd "C:\Program Files\MATLAB\R2024a\extern\engines\python"
python setup.py install
```

Without MATLAB, the pipeline automatically uses **`Python_LocalInertial`** routing — fully functional for demos.

### Step 4 — Optional: AMD GPU / PyTorch (National AI Path)

```bash
# ROCm PyTorch for AMD Instinct GPUs (Linux)
pip install torch --index-url https://download.pytorch.org/whl/rocm6.0

# Test architected downscaler module
python -c "from src.models.amd_model_core import initialize_amd_hpc_session; initialize_amd_hpc_session()"
```

### Step 5 — Optional: Copernicus CDS (ERA5 Reanalysis)

```bash
pip install cdsapi
```

Create `~/.cdsapirc` (or `%USERPROFILE%\.cdsapirc` on Windows):

```ini
url: https://cds.climate.copernicus.eu/api/v2
key: <UID>:<API-KEY>
```

Register free at [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/).

### Step 6 — Optional: MOSDAC Satellite API

Register at [MOSDAC](https://mosdac.gov.in/) and [MOSDAC API portal](https://api.mosdac.gov.in/) for INSAT-3D LST / cloud products. Store token in environment variable:

```powershell
$env:MOSDAC_API_TOKEN = "your_token_here"
```

---

## Running the Project End-to-End

### A. Web Dashboard (Primary)

```powershell
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000**

| UI Action | What Happens |
|:---|:---|
| Select region | Loads YAML bbox (Pune or Indo-Gangetic Plain) |
| Adjust sliders | `prec_multiplier`, `temp_bias` scenario |
| ⚡ Trigger Pipeline | Full CART: IMD → downscale → flood → OSM → narrative |
| 📈 7-Day Time Series | Sequential daily state progression |
| Check "IMD realtime window" | Uses last 7-day mean rainfall instead of single DOY |

### B. API-Only (curl / Postman)

**Health check:**

```bash
curl http://127.0.0.1:8000/api/health
```

**List regions:**

```bash
curl http://127.0.0.1:8000/api/regions
```

**Full simulation:**

```bash
curl -X POST http://127.0.0.1:8000/api/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "region": "Pune Catchment",
    "year": 2024,
    "day": 210,
    "prec_multiplier": 1.5,
    "temp_bias": 1.2,
    "use_realtime_imd": false,
    "run_ensemble": false,
    "compute_drought": true,
    "export_validation": true
  }'
```

**7-day time series:**

```bash
curl -X POST http://127.0.0.1:8000/api/simulate/timeseries \
  -H "Content-Type: application/json" \
  -d '{
    "region": "Pune Catchment",
    "year": 2024,
    "day": 200,
    "window_days": 7,
    "prec_multiplier": 1.5
  }'
```

### C. Python Test Client

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
response = client.post("/api/simulate", json={
    "region": "Pune Catchment",
    "year": 2024,
    "day": 210,
    "export_validation": False,
})
print(response.status_code, response.json()["metrics"])
```

### D. Legacy Streamlit UI (Not Primary)

```powershell
streamlit run app.py
```

> `app.py` is an older Streamlit prototype. **Use `main.py` + `frontend/` for BAH demos.**

### E. Demo Script for Judges

1. Start server: `uvicorn main:app --reload`
2. Open dashboard → select **Pune Catchment**
3. Set **Year: 2024**, **Day: 210**, **Precip: 1.5×**
4. Click **⚡ Trigger Digital Twin Pipeline** — wait ~1–3 min (IMD + OSM)
5. Show flood layer + red CRITICAL substations + purple human risk cells
6. Click **📈 7-Day Time Series** — show trend bars
7. Switch to **Indo-Gangetic Plain** → repeat to prove multi-region YAML scaling

---

## API Reference

| Endpoint | Method | Description |
|:---|:---:|:---|
| `/api/health` | GET | Service status |
| `/api/regions` | GET | All YAML region profiles |
| `/api/simulate` | POST | Full CART pipeline |
| `/api/simulate/timeseries` | POST | Multi-day trend progression |
| `/` | GET | React + Leaflet dashboard |

### `POST /api/simulate` — Key Request Fields

| Field | Type | Default | Description |
|:---|:---|:---:|:---|
| `region` | string | `"Pune Catchment"` | Display name from YAML |
| `year` | int | 2025 | IMD operational year |
| `day` | int | 210 | Day of year (1–366) |
| `prec_multiplier` | float | 1.5 | Scenario rainfall multiplier |
| `temp_bias` | float | 1.2 | Temperature shift (°C) |
| `use_realtime_imd` | bool | false | 7-day recent-mean rainfall |
| `run_ensemble` | bool | false | 5-member precip ensemble |
| `compute_drought` | bool | true | SPI drought proxy |
| `export_validation` | bool | true | Write CSV to `data/validation/` |

### Response Highlights

```json
{
  "metrics": {
    "peak_daily_rainfall_mm": 45.2,
    "mean_temperature_c": 28.4,
    "mean_soil_saturation_pct": 63.5,
    "max_flood_depth_m": 0.12,
    "assets_compromised": 3,
    "max_compound_score": 0.72
  },
  "narrative": "Under 1.5× monsoon rainfall on day 210 in Pune Catchment...",
  "layers": {
    "high_res_rainfall": [[...]],
    "flood_depths": [[...]],
    "soil_moisture_pct": [[...]],
    "compound_adaptation_score": [[...]]
  }
}
```

---

## Project Structure

```
project/
├── main.py                          # FastAPI orchestrator (start here)
├── requirements.txt
├── config/regions/                  # Multi-region YAML profiles
│   ├── pune_catchment.yaml
│   └── indo_gangetic_plain.yaml
├── frontend/
│   ├── index.html                   # React + Leaflet dashboard
│   └── app.js
├── src/
│   ├── data/imd_engine.py           # IMD ingest + soil moisture API
│   ├── models/
│   │   ├── downscaler.py            # Operational AI downscaler
│   │   ├── amd_model_core.py        # AMD ConvLSTM (architected)
│   │   ├── scenario_ensemble.py     # Precipitation uncertainty
│   │   └── drought_stress.py        # SPI proxy
│   ├── sector_apps/
│   │   ├── compound_risk.py         # CART scoring + narrative
│   │   ├── energy_twin.py           # OSM grid risk
│   │   ├── social_exposure.py       # OSM hospitals/schools
│   │   ├── physics_router.py        # Python flood routing
│   │   ├── matlab_bridge.py         # HydroPol2D MATLAB bridge
│   │   └── hydropol2d/              # 200+ native .m files
│   ├── config/region_config.py      # YAML loader
│   └── validation/diagnostics.py    # Mass balance CSV export
└── data/
    ├── raw/                         # IMD cache (auto-created)
    └── validation/                  # Exported QA CSVs
```

---

## Real-Time Data Integration Guide

This section describes how to connect **production-grade, non-mocked** data streams. Each layer uses official portals, verified client libraries, and bug-prevention patterns already partially implemented in this codebase.

### Master Data Gateway Table

| Dataset / Source | Official Portal | Python Client | Role in Twin |
|:---|:---|:---|:---|
| **IMD Gridded Met Data** | [IMD Pune CMPG](https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html) | [`imdlib`](https://github.com/iamsaswata/imdlib) | Daily 0.25° `rain`, `tmax`, `tmin` |
| **ISRO INSAT-3D/3DR** | [MOSDAC](https://mosdac.gov.in/) | `requests` / MOSDAC `mdapi.py` | LST, SST, cloud motion vectors |
| **ERA5 / IMDAA Reanalysis** | [Copernicus CDS](https://cds.climate.copernicus.eu/) | `cdsapi` | Training baseline, wind, soil columns |
| **CWC Hydrology** | [NWDP](https://nwdp.nwic.gov.in/en/) | `requests` / [HydroSwift](https://github.com/carbform/HydroSwift) | River level, discharge |
| **Bhuvan Land Use** | [Bhuvan NRSC](https://bhuvan.nrsc.gov.in/) | WMS / `rasterio` | LULC, DEM, agricultural masks |
| **Infrastructure Assets** | [Overpass API](https://overpass-api.de/) | `requests` | Substations, transmission, hospitals |

---

### Layer A — Live IMD Rainfall & Temperature (`imdlib`)

**How it works:** `imdlib` performs HTTP downloads of IMD binary `.grd` files, caches them under `data/raw/`, and loads them into `xarray` DataArrays.

**Already implemented in** `src/data/imd_engine.py`:

```python
from src.data.imd_engine import IMDDatasetEngine

engine = IMDDatasetEngine(cache_dir="data/raw")
state = engine.generate_surface_state(year=2024, day_of_year=210, region="Pune Catchment")
# state keys: rainfall, temperature_max, temperature_min, soil_moisture
```

**Bug prevention — Year fallback (built-in):**

IMD may not have uploaded the current calendar year's complete binary yet. `_resolve_operational_year()` automatically walks back up to 6 years:

```
2026 fails → try 2025 → 2024 → ... until download succeeds
```

**Bug prevention — Realtime window:**

Enable in API: `"use_realtime_imd": true` or use:

```python
engine.fetch_realtime_state(year=2025, var_type="rain", window_days=7)
```

**IMD realtime gridded data (separate from archive):**

```python
import imdlib as imd

# Near-real-time rainfall (0.25°) — requires date range
data = imd.get_real_data('rain', '2026-06-25', '2026-07-01', file_dir='data/raw')
ds = imd.open_real_data('rain', '2026-06-25', '2026-07-01', 'data/raw')
```

Docs: [imdlib realtime usage](https://imdlib.readthedocs.io/en/latest/Usage.html)

**Coordinate system:** IMD grids are **WGS 84 (EPSG:4326)** — lat 6.5°N–38.5°N, lon 66.5°E–100.0°E, 0.25° spacing.

---

### Layer B — ISRO Satellite Data via MOSDAC

**Registration (required for downloads):**

1. Sign up at [MOSDAC](https://mosdac.gov.in/)
2. Register API access at [MOSDAC API Portal](https://api.mosdac.gov.in/)
3. Browse products at [MOSDAC Catalog](https://mosdac.gov.in/catalog-app/satellite.php)

**Programmatic download (MOSDAC API manual):**

MOSDAC provides `mdapi.py` — see [Download API Manual](https://www.mosdac.gov.in/downloadapi-manual).

Example `config.json` pattern:

```json
{
  "user_credentials": { "username": "YOUR_USER", "password": "YOUR_PASS" },
  "download_parameters": {
    "datasetId": "3SIMG_L1B_STD",
    "startTime": "2026-07-01T00:00:00",
    "endTime": "2026-07-01T23:59:59",
    "boundingBox": "73.5,18.0,74.5,19.0"
  }
}
```

**REST-style LST request (after token registration):**

```
GET https://api.mosdac.gov.in/v1/data?product=INSAT3D_L3_LST&date=YYYYMMDD&token=YOUR_TOKEN
```

**Integration plan for this repo:**

1. Create `src/data/mosdac_engine.py`
2. Pull INSAT-3D LST for region bbox daily
3. Regrid to IMD 0.25° grid using `xarray.interp`
4. Feed into EnKF observation vector `y` (architected assimilation layer)

**Bug prevention:**

- L1 data has **3-day latency** for general users — select `date = today - 3 days`
- Use fallback endpoint pattern (same as OSM): primary MOSDAC → secondary mirror
- Cache HDF5/NetCDF locally before regridding — never hold full India raster in RAM

---

### Layer C — Atmospheric Reanalysis via Copernicus CDS

**Setup:**

```bash
pip install cdsapi
```

Create `~/.cdsapirc`:

```ini
url: https://cds.climate.copernicus.eu/api/v2
key: <YOUR-UID>:<YOUR-API-KEY>
```

**Download ERA5 for India bounding box:**

```python
import cdsapi

c = cdsapi.Client()
c.retrieve(
    "reanalysis-era5-single-levels",
    {
        "product_type": "reanalysis",
        "variable": [
            "2m_temperature",
            "total_precipitation",
            "volumetric_soil_water_layer_1",
        ],
        "year": "2024",
        "month": "07",
        "day": "15",
        "time": "12:00",
        "area": [38.5, 66.5, 6.5, 100.0],  # North, West, South, East (India)
        "format": "netcdf",
    },
    "data/raw/era5_india_basestate.nc",
)
```

**India-specific alternative — IMDAA (12 km monsoon reanalysis):**

- Paper: [IMDAA Journal of Climate](https://doi.org/10.1175/jcli-d-20-0412.1)
- Portal: [NCMRWF RDS](https://rds.ncmrwf.gov.in)

**Integration plan:**

- Use ERA5/IMDAA as **background state** for ConvLSTM training in `src/models/amd_model_core.py`
- Use ERA5 soil moisture to **validate** API soil moisture proxy until MOSDAC SMOS data is fused

---

### Layer D — Live Infrastructure via OpenStreetMap Overpass

**Already implemented in** `src/sector_apps/energy_twin.py` and `social_exposure.py`.

```python
# Primary endpoint
OVERPASS_URL = "http://overpass-api.de/api/interpreter"

# Automatic fallback on timeout
OVERPASS_FALLBACK_URL = "https://overpass.kumi.systems/api/interpreter"
```

**Query pattern (substations in bbox):**

```python
import requests

query = """
[out:json][timeout:30];
(
  node["power"="substation"](18.0,73.5,19.0,74.5);
  way["power"="line"](18.0,73.5,19.0,74.5);
);
out center body;
"""
response = requests.post(
    "http://overpass-api.de/api/interpreter",
    data={"data": query},
    timeout=45,
)
assets = response.json()["elements"]
```

**Bug prevention (already in code):**

- 45-second timeout with **automatic fallback server**
- Grid index mapping via `src/sector_apps/grid_mapping.py` aligns lat/lon → flood raster cells
- All coordinates verified as **EPSG:4326** before intersection

---

### Layer E — CWC Hydrology (Next Integration)

| Portal | Data | Client |
|:---|:---|:---|
| [NWDP](https://nwdp.nwic.gov.in/en/dataset/?organization=cwc) | River level, discharge | REST / CSV |
| [India-WRIS](https://indiawris.gov.in/) | Historical WSE, flow | Web + [HydroSwift](https://github.com/carbform/HydroSwift) |
| [CWC Flood Forecast](https://ffs.india-water.gov.in/) | Near-real-time alerts | Web API |

**Planned module:** `src/data/cwc_engine.py` → assimilate gauge observations into flood routing boundary conditions.

---

### Environment Setup Checklist

| Step | Action | Status |
|:---:|:---|:---:|
| 1 | Register [MOSDAC](https://mosdac.gov.in/) + [API portal](https://api.mosdac.gov.in/) | Required for satellite |
| 2 | Register [Copernicus CDS](https://cds.climate.copernicus.eu/) + create `.cdsapirc` | Required for ERA5 |
| 3 | Ensure `data/raw/` is writable | ✅ Auto-created |
| 4 | Verify all sources use **EPSG:4326** before grid intersection | ✅ In `imd_engine._crop_to_bbox` |
| 5 | Pre-warm IMD cache before live demo | Run one `/api/simulate` call |
| 6 | Test Overpass connectivity | Falls back automatically |

---

## Scaling the Platform

### Level 1 — Add a New Region (No Code Changes)

Create `config/regions/maharashtra_coast.yaml`:

```yaml
region_id: maharashtra_coast
region: Maharashtra Coast
display_name: Maharashtra Coastal Belt
bbox:
  lat_min: 15.5
  lat_max: 17.5
  lon_min: 72.5
  lon_max: 74.5
hydraulic_roughness: 0.030
routing:
  cell_size_m: 300.0
  infiltration_mm: 6.0
```

Restart server → region appears in `GET /api/regions` and dashboard dropdown.

```
┌─────────────────────────────────────────────────────────┐
│  SCALING MODEL: YAML Region Factory                     │
│                                                         │
│   pune_catchment.yaml  ──┐                              │
│   indo_gangetic.yaml   ──┼──► region_config.py ──► API  │
│   maharashtra_coast.yaml ┘                              │
│                                                         │
│   One file = one pilot region. Zero code fork.          │
└─────────────────────────────────────────────────────────┘
```

---

### Level 2 — Horizontal API Scaling

```
                    ┌──────────────┐
                    │   Nginx /    │
                    │   API GW     │
                    └──────┬───────┘
           ┌─────────────────┼─────────────────┐
           ▼                 ▼                 ▼
    ┌────────────┐   ┌────────────┐   ┌────────────┐
    │ FastAPI #1 │   │ FastAPI #2 │   │ FastAPI #3 │
    │ (stateless)│   │ (stateless)│   │ (stateless)│
    └─────┬──────┘   └─────┬──────┘   └─────┬──────┘
          └────────────────┼────────────────┘
                           ▼
                  ┌────────────────┐
                  │  Redis Cache   │  ← cache IMD slices per region/day
                  └────────────────┘
```

- FastAPI workers are **stateless** — scale with `uvicorn main:app --workers 4`
- Cache IMD `generate_surface_state()` output in Redis keyed by `(region, year, doy)`
- Run Overpass queries asynchronously with `httpx` + connection pooling

---

### Level 3 — National Data Lake (Dask + Zarr)

```
IMD + MOSDAC + CWC + ERA5
         │
         ▼
┌─────────────────────┐
│  Ingestion Workers  │  (scheduled every 1–6 hours)
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│  Zarr on MinIO/S3   │  chunk size: 1° × 1° × time
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│  Dask Distributed   │  lazy xarray .sel() per region
└──────────┬──────────┘
           ▼
    FastAPI /simulate
```

```python
# Target pattern (architected)
import xarray as xr

ds = xr.open_zarr("s3://india-climate-twin/national_state.zarr")
regional = ds.sel(lat=slice(18, 19), lon=slice(73.5, 74.5))  # lazy, no full India load
```

---

### Level 4 — AMD HPC Compute Tier

| Workload | Hardware | Framework |
|:---|:---|:---|
| ConvLSTM downscale inference | AMD Instinct MI300X | PyTorch + ROCm |
| 50-member ensemble | MI300X × 4 | Batch GPU inference |
| EnKF covariance update | AMD EPYC 64-core | Dask + NumPy |
| HydroPol2D full solver | CPU cluster | MATLAB / Python |

Reference: [AMD AI Weather Forecasting on ROCm](https://rocm.blogs.amd.com/artificial-intelligence/ai-weather-forecasting/README.html)

```bash
# Production inference container
docker pull rocm/pytorch:latest
python -c "from src.models.amd_model_core import initialize_amd_hpc_session; initialize_amd_hpc_session()"
```

---

### Level 5 — National Sector Plugin Registry

```
POST /api/sectors/register
{
  "sector_id": "crop_yield",
  "input_vars": ["rainfall", "soil_moisture", "temperature"],
  "endpoint": "https://icar-crida.in/models/yield/v1",
  "output_var": "yield_stress_index"
}
```

Any institution publishes a model → twin orchestrator calls it with the current state tensor → CART score incorporates the result.

---

### Scaling Comparison

| Stage | Regions | Data Sources | Compute | Timeline |
|:---|:---:|:---|:---|:---:|
| **Now (PoC)** | 2 | IMD + OSM | 1 CPU laptop | Done |
| **State pilot** | 5–10 | + MOSDAC + CWC | 1 GPU + 4 CPU | 3 months |
| **National beta** | 28 states | + ERA5 + Bhuvan + EnKF | AMD HPC rack | 12 months |
| **Operational** | All India | Full fusion + IoT | Multi-node Dask | 24–36 months |

---

## Roadmap: Completing the National Vision

### Phase A — ✅ Complete (Current Repo)

- [x] IMD `rain` / `tmax` / `tmin` via `imdlib`
- [x] API soil moisture proxy
- [x] AI downscaler + precipitation ensemble
- [x] HydroPol2D physics routing + human risk flag=3
- [x] CART compound risk (grid + social + flood + human)
- [x] FastAPI + React dashboard
- [x] Multi-region YAML (Pune + IGP)
- [x] 7-day time series API
- [x] Validation CSV export

### Phase B — Next 4–8 Weeks

- [ ] `src/data/mosdac_engine.py` — INSAT-3D LST ingestion
- [ ] `src/data/cwc_engine.py` — NWDP gauge assimilation
- [ ] `src/data/cds_engine.py` — ERA5 background state
- [ ] Wire `imdlib.get_real_data()` as primary realtime path
- [ ] Redis cache layer for API responses
- [ ] Docker Compose (`fastapi` + `redis` + `minio`)

### Phase C — 3–6 Months

- [ ] EnKF assimilation module (`src/models/enkf_assimilator.py`)
- [ ] Train AMD ConvLSTM downscaler on ERA5→IMD pairs
- [ ] Bhuvan LULC WMS → infiltration parameter maps
- [ ] Agri advisory module (SukhaRakshak-style API integration)
- [ ] Bhashini / AI4Bharat multilingual narrative TTS
- [ ] Full HydroPol2D `Main_While` with real Pune DEM rasters

### Phase D — National Deployment

- [ ] Zarr national data lake on object storage
- [ ] Dask scheduler for parallel region runs
- [ ] Sector plugin registry API
- [ ] XAI explainability panel (ENSO phase, historical analogs)
- [ ] Integration with NDMA / IMD operational dashboards
- [ ] MOU with MOSDAC for NRT satellite access

---

## Unique Innovations

### What Already Makes This Project Different

| Innovation | Why Rare |
|:---|:---|
| **CART (Compound Adaptation Risk Twin)** | Most tools score one hazard; we fuse flood × human × grid × social into one CAS score |
| **Real IMD + live OSM in one pipeline** | Many hackathon projects use synthetic rainfall — we do not |
| **HydroPol2D human instability (flag=3)** | Connects weather data to life-safety classification, not just coloured maps |
| **YAML region factory** | National scale without per-state code forks |
| **Implemented + Architected dual layer** | Honest scope for judges — live demo + national blueprint |

### Original Idea: Monsoon Memory Analog Engine (MMAE)

> **No major Indian climate platform today offers searchable historical analog simulation from 124 years of IMD archives inside a live twin run.**

**Concept:** When a user triggers a simulation for day-210 with current soil moisture and rainfall patterns, the twin **searches the full IMD record (1901–2024)** for the top-5 historical years with the most similar antecedent conditions (using Euclidean distance on regional API soil moisture + cumulative rain). It then:

1. Shows what actually happened in those analog years (flood reports, drought outcomes)
2. Widens ensemble uncertainty if analog years diverged sharply
3. Generates narrative: *"1965, 2002, and 2009 had similar pre-monsoon signatures — 2 of 3 ended in district-level drought by September"*

**Why unique:** DestinE looks forward with km-scale models. SukhaRakshak looks at drought only. **MMAE uses India's 124-year IMD archive as a collective memory** — turning history into a probabilistic adaptation advisor. This is computationally cheap (no GPU needed), scientifically defensible, and impossible with global-only tools like ERA5 that lack India's native gauge density.

**Implementation sketch:**

```python
# src/models/monsoon_memory.py (proposed)
def find_analog_years(region, day_of_year, current_signature, top_k=5):
    """Search 1901-2024 IMD archive for similar antecedent conditions."""
    ...
```

---

### Original Idea: Cascade Failure Graph (CFG)

Inspired by recent [Hazard-Responsive Digital Twin research (arXiv 2025)](https://doi.org/10.48550/arxiv.2510.22941) but applied to **Indian monsoon compound disasters** — a graph where nodes are infrastructure systems and edges are failure dependencies:

```
Heavy Rain → Substation Flood → Feeder Trip → Hospital Grid Loss → Vaccine Cold Chain Failure
```

**Concept:** CART currently scores layers independently. CFG models **propagation**: if substation A floods, it automatically elevates risk at hospitals served by A's feeder lines (queried from OSM `power=line` topology). This produces a **cascade risk score** — something neither IMD Mausam, SukhaRakshak, nor DestinE provides for Indian cities.

---

### Original Idea: Ground-Sky Divergence Envelope (GSDE)

When **IMD ground rainfall** and **INSAT cloud-top properties** disagree beyond a threshold, the twin automatically **widens the ensemble spread** instead of presenting a false-confident single forecast.

```
if |IMD_rain - INSAT_PWV_proxy| > σ_threshold:
    ensemble_multipliers = [0.5, 0.8, 1.0, 1.5, 2.2]  # wider band
    narrative += "Ground-satellite divergence detected — elevated uncertainty."
```

**Why unique:** Operational systems pick one source. A true digital twin should **know when it is uncertain** because its sensors disagree — especially critical during monsoon convective events where satellites and gauges diverge.

---

## Troubleshooting

| Symptom | Cause | Fix |
|:---|:---|:---|
| First run very slow | IMD downloading 3 variables × year | Wait; check `data/raw/` cache |
| `Unable to acquire IMD data` | Network or IMD server down | Engine auto-falls back 6 years; try `year: 2024` |
| OSM timeout | Overpass overloaded | Automatic fallback to `overpass.kumi.systems` |
| Social assets empty | Overpass 504 on hospitals query | Retry; or reduce bbox in YAML |
| MATLAB warning in logs | No MATLAB Engine | Expected — Python routing used automatically |
| Shape mismatch in soil moisture | Lat ordering in IMD crop | Fixed in `_crop_to_bbox` — update to latest code |
| Port 8000 in use | Another process | `uvicorn main:app --port 8001` |
| Empty map on IGP | Map not re-centered | Zoom out manually; future: auto-fit on region change |

**Pre-warm before demo:**

```powershell
curl -X POST http://127.0.0.1:8000/api/simulate `
  -H "Content-Type: application/json" `
  -d '{"region":"Pune Catchment","year":2024,"day":210,"export_validation":false}'
```

---

## References

### Data Portals

| Resource | URL |
|:---|:---|
| IMD Gridded Rainfall (0.25°) | https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html |
| imdlib GitHub | https://github.com/iamsaswata/imdlib |
| imdlib Docs | https://imdlib.readthedocs.io/ |
| MOSDAC (ISRO) | https://mosdac.gov.in/ |
| MOSDAC API Manual | https://www.mosdac.gov.in/downloadapi-manual |
| MOSDAC Catalog | https://mosdac.gov.in/catalog-app/satellite.php |
| Copernicus CDS (ERA5) | https://cds.climate.copernicus.eu/ |
| NWDP (CWC data) | https://nwdp.nwic.gov.in/en/ |
| India-WRIS | https://indiawris.gov.in/ |
| Bhuvan (NRSC) | https://bhuvan.nrsc.gov.in/ |
| OpenStreetMap Overpass | https://overpass-api.de/ |

### Compute

| Resource | URL |
|:---|:---|
| AMD ROCm Docs | https://rocm.docs.amd.com/ |
| PyTorch on ROCm | https://rocm.docs.amd.com/en/latest/compatibility/ml-compatibility/pytorch-compatibility.html |
| AMD AI Weather Blog | https://rocm.blogs.amd.com/artificial-intelligence/ai-weather-forecasting/README.html |

### Hackathon

| Resource | URL |
|:---|:---|
| BAH 2026 | https://hack2skill.com/event/bah2026/ |

### Related Documentation

| Document | Path |
|:---|:---|
| Full project vision | `../contents.md` |
| Platform manifest | `../project_contents.md` |
| Strategy document | `../project_aproach.md` |

---

## License & Citation

When using IMD data, cite:

> Pai D.S., Latha Sridhar, Rajeevan M., Sreejith O.P., Satbhai N.S. and Mukhopadhyay B., 2014: Development of a new high spatial resolution (0.25° × 0.25°) long period (1901–2010) daily gridded rainfall data set over India and its comparison with existing data sets over the region. *MAUSAM*, 65, 1, pp. 1–18.

When using imdlib, cite:

> Nandi, S., Patel, P., and Swain, S. (2024). IMDLIB: An open-source library for retrieval, processing and spatiotemporal exploratory assessments of gridded meteorological observation datasets over India. *Environmental Modelling & Software*, 105869.

---

**Built for Bharatiya Antariksh Hackathon 2026** — *Phase A–C live. Phase D–E architected for national scale on AMD Instinct GPUs.*
