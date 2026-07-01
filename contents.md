# AI-Powered Digital Twin of India's Climate
### Bharatiya Antariksh Hackathon 2026 — Complete Project Vision Document

> **Hackathon:** [Bharatiya Antariksh Hackathon 2026](https://hack2skill.com/event/bah2026/) (ISRO × Hack2Skill)  
> **Problem Statement:** AI-Powered Digital Twin of India's Climate using National Datasets  
> **Tagline:** *"Destination Earth for India — but wired to IMD, ISRO, and CWC, with compound adaptation risk at district scale."*

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Inspiration](#2-inspiration)
3. [How It Differs from Existing Solutions](#3-how-it-differs-from-existing-solutions)
4. [How It Solves the Problem](#4-how-it-solves-the-problem)
5. [Unique Selling Proposition (USP)](#5-unique-selling-proposition-usp)
6. [Benefits](#6-benefits)
7. [Features](#7-features)
8. [Process Flow](#8-process-flow)
9. [Use Cases](#9-use-cases)
10. [Architecture & Mock Diagrams](#10-architecture--mock-diagrams)
11. [Prototype Status](#11-prototype-status)
12. [Technology Stack (Top to Bottom)](#12-technology-stack-top-to-bottom)
13. [Implementation Cost (Honest Breakdown)](#13-implementation-cost-honest-breakdown)
14. [Benefits by Stakeholder](#14-benefits-by-stakeholder)
15. [Unique Innovations (Our Original Contributions)](#15-unique-innovations-our-original-contributions)
16. [References & Data Sources](#16-references--data-sources)

---

## 1. Introduction

India is among the most climate-vulnerable nations on Earth. More than **120 million smallholder farmers** depend on monsoon timing; **1543+ river monitoring stations** (CWC) guard against floods; and **heatwaves, droughts, and urban flooding** now arrive as compound events rather than isolated hazards. National agencies — IMD, ISRO, CWC, NDMA — produce world-class data, but that data lives in **separate silos**, at **different resolutions**, with **no unified simulation environment** that lets a decision-maker ask: *"If rainfall increases 40% over Pune while soil is already saturated, which hospitals, substations, and agricultural blocks fail first — and what should we do today?"*

**Our solution** is an **AI-Powered Digital Twin of India's Climate**: a high-fidelity, continuously updating virtual replica of India's atmosphere–land–water system that:

- Ingests **national datasets** (IMD gridded rainfall/temperature, INSAT/Oceansat via MOSDAC, CWC hydrology, Bhuvan land-use, ERA5/IMDAA reanalysis)
- Fuses observations through **data assimilation** (Ensemble Kalman Filter) and **AI downscaling** (ConvLSTM/ViT on AMD Instinct GPUs)
- Runs **physics-based hydrology** (HydroPol2D local-inertial routing with human-instability classification)
- Exposes **sector applications** directly coupled to the twin state (agriculture, energy grid, water reservoirs, urban heat, social exposure)
- Delivers **uncertainty-aware, narrative-driven** outputs via API and multilingual dashboard

This is **not a weather app**. It is a **national climate simulation infrastructure** — India's answer to the EU's [Destination Earth](https://destination-earth.eu/destination-earth/) initiative, built on Indian institutions, Indian data sovereignty, and Indian adaptation priorities.

### Problem Statement Alignment (BAH 2026)

| Evaluator Expectation | Our Response |
|:---|:---|
| Use national datasets | IMD (`imdlib`), MOSDAC/INSAT, CWC/NWDP, Bhuvan LULC, IMDAA/ERA5 |
| Integrate models with uncertainty | Physics routing + AI ensemble + EnKF assimilation |
| Sector apps connected to climate models | CART (Compound Adaptation Risk Twin) + agri/water/energy modules |
| Configurable interfaces | YAML region profiles, FastAPI, scenario sliders, pluggable sector registry |
| AI + geospatial analytics | ConvLSTM downscaler, API soil moisture, adaptation narratives |
| Scalable national framework | Dask/Zarr data lake, AMD ROCm HPC path, multi-region YAML rollout |

---

## 2. Inspiration

### From ISRO's Earth Observation Legacy

ISRO's decades of investment in **INSAT meteorological satellites**, **Oceansat ocean colour**, **Resourcesat land monitoring**, and portals like **[MOSDAC](https://mosdac.gov.in/)** and **[Bhuvan](https://bhuvan.nrsc.gov.in/)** created the raw material for a national climate intelligence system. Yet most of this data is accessed as **static downloads** or **single-purpose applications** — not as a living simulation that updates hourly and answers *what-if* questions.

### From Global Digital Twin Movements

- **[Destination Earth (DestinE)](https://destination-earth.eu/destination-earth/)** — EU's km-scale Climate DT and Extremes DT on EuroHPC supercomputers ([GMD paper, 2026](https://gmd.copernicus.org/articles/19/2821/2026/))
- **IBM PAIRS / NVIDIA Earth-2** — enterprise geospatial AI platforms (global, commercial)
- **ECMWF AI weather models** (Aurora, GraphCast) — forecast skill without sector coupling

**Our insight:** India does not need a copy of DestinE. It needs **DestinE's architecture** with **India's data sovereignty**, **monsoon-specific physics**, and **decision workflows** for farmers, DISCOMs, and disaster managers.

### From Indian Ground Realities

| Crisis | Data Exists? | Integrated Twin? |
|:---|:---:|:---:|
| Delayed monsoon → sowing failure | IMD rainfall grids ✅ | Fragmented agri apps only |
| Urban flood + grid outage | OSM + IMD + CWC ✅ | No compound risk scoring |
| Heatwave + hospital surge | IMD tmax + health GIS ❌ partial | No coupled simulation |
| Reservoir release during cyclone | CWC telemetry ✅ | Manual, not scenario-driven |

**Inspiration statement:** *Build the simulation layer India is missing — the glue between satellites, gauges, models, and decisions.*

---

## 3. How It Differs from Existing Solutions

### Competitor Landscape

| Initiative | Scope | Strength | Gap vs. Our Twin |
|:---|:---|:---|:---|
| [Destination Earth Climate DT](https://destine.ecmwf.int/climate-change-adaptation-digital-twin-climate-dt/) | Global, EU governance | km-scale multi-decadal climate | Not tuned to IMD/INSAT streams; no Indian sector apps |
| [SukhaRakshak AI](https://www.iwmi.org/blogs/india-to-get-its-first-ai-based-chatbot-to-tackle-drought/) | India drought advisories | 22-language RAG chatbot, SADMS | Drought-only; no flood/energy/human compound risk |
| [IMD Mausam / Meghdoot](https://mausam.imd.gov.in/) | National forecasts | Operational authority, farmer reach | Forecast-centric; no physics routing or infrastructure coupling |
| Delhi AQ Digital Twin (research) | Single-city air quality | High-res PM2.5 ML | Single hazard; not national or multi-sector |
| AI monsoon forecast papers ([Nature ecosystem](https://www.nature.com/)) | Forecast skill | SOTA ML weather models | No digital twin state, assimilation, or sector APIs |
| Open HF prototypes | Maharashtra 0.25° pilot | Dask/Zarr + ConvLSTM concept | Research-grade; limited sector integration |

### Differentiation Matrix

```
┌─────────────────────┬──────────┬──────────┬──────────┬──────────────┐
│ Capability          │ DestinE  │ SukhaRak │ IMD Apps │ OUR TWIN     │
├─────────────────────┼──────────┼──────────┼──────────┼──────────────┤
│ National IMD ingest │    ○     │    ●     │    ●     │      ●       │
│ ISRO satellite fuse │    ○     │    ●     │    ○     │      ●       │
│ Physics flood route │    ●     │    ○     │    ○     │      ●       │
│ Multi-sector CART   │    ●     │    ○     │    ○     │      ●       │
│ EnKF assimilation   │    ●     │    ○     │    ○     │   ● (arch)   │
│ India YAML regions  │    ○     │    ○     │    ○     │      ●       │
│ AMD ROCm HPC path   │    ●     │    ○     │    ○     │      ●       │
│ Live infra (OSM)    │    ○     │    ○     │    ○     │      ●       │
└─────────────────────┴──────────┴──────────┴──────────┴──────────────┘
● = strong   ○ = weak/absent
```

### Five Structural Differences

1. **Platform, not product** — Pluggable sector-model registry; any lab can register a crop-yield or reservoir model consuming twin state.
2. **Compound risk, not single hazard** — CART scores flood × human instability × grid × social exposure simultaneously.
3. **Physics + AI co-design** — AI downscales; HydroPol2D routes; EnKF corrects — no black-box-only pipeline.
4. **Config-driven national scale** — One YAML file activates a new state/basin; no code fork per region.
5. **Honest dual-layer delivery** — Live demo (Phase A–C) + architected national blueprint (Phase D–E) for evaluator clarity.

---

## 4. How It Solves the Problem

### The Core Problem

> *How do we convert India's rich national datasets + AI + climate models into a unified, interactive, uncertainty-aware digital twin that directly supports adaptation decisions?*

### Solution Mechanism

```mermaid
flowchart LR
    subgraph INGEST["① National Data Ingestion"]
        IMD["IMD Gridded<br/>rain/tmin/tmax"]
        MOSDAC["INSAT/Oceansat<br/>MOSDAC"]
        CWC["CWC/NWDP<br/>Hydrology"]
        BHUVAN["Bhuvan LULC"]
    end

    subgraph TWIN["② Digital Twin Engine"]
        LAKE["Zarr Data Lake<br/>(Dask)"]
        ENKF["EnKF Assimilation"]
        AI["AI Downscaler<br/>AMD ConvLSTM"]
        PHYS["HydroPol2D<br/>Physics Router"]
        STATE["Twin State Tensor<br/>at t₀"]
    end

    subgraph SCENARIO["③ Scenario Engine"]
        SLIDER["What-If Sliders<br/>prec×, temp+, LULC"]
        ENS["5–50 Member<br/>Ensemble"]
    end

    subgraph SECTORS["④ Sector Applications"]
        CART["CART Compound Risk"]
        AGRI["Agri Advisories"]
        WATER["Reservoir Ops"]
        URBAN["Urban Heat/AQ"]
        ENERGY["Grid Stress"]
    end

    subgraph USERS["⑤ Decision Interfaces"]
        API["FastAPI"]
        DASH["React + Leaflet"]
        BHASHINI["Multilingual TTS"]
    end

    INGEST --> LAKE --> ENKF --> STATE
    STATE --> AI --> PHYS --> STATE
    STATE --> SCENARIO --> SECTORS
    SECTORS --> USERS
```

### Problem → Solution Mapping

| Current Inefficiency | How Our Twin Fixes It |
|:---|:---|
| Data in silos (IMD, MOSDAC, CWC separate portals) | Unified Zarr data lake with lazy `xarray` slicing |
| Forecasts don't reach sector decisions | Sector apps read the **same** twin state tensor |
| No uncertainty in dashboards | p10/p50/p90 ensemble + EnKF covariance |
| Expert-only tools (NetCDF, MATLAB CLI) | Narrative adaptation briefs + Leaflet maps + REST API |
| Reactive disaster response | Antecedent soil moisture + 7-day time-series progression |
| Coarse 0.25° unusable for urban flood | AI super-resolution to ~1 km + physics routing |

---

## 5. Unique Selling Proposition (USP)

### Primary USP

> **India's first Compound Adaptation Risk Twin (CART)** — a national-scale climate simulation platform that fuses IMD + ISRO data with physics-based flood routing and live infrastructure exposure (grid, hospitals, schools) to produce **actionable adaptation narratives**, not just weather maps.

### Secondary USPs

| USP | Why It Matters |
|:---|:---|
| **"Implemented + Architected" honesty** | Judges see live Pune/IGP demo AND national EnKF/AMD blueprint |
| **YAML region activation** | Maharashtra Monday, Assam Tuesday — no redeploy |
| **HydroPol2D-native human risk** | STABLE → DROWNING classification from peer-reviewed hydrology |
| **API soil moisture from IMD** | Temperature-driven antecedent precipitation index — no fake sliders |
| **AMD ROCm-first AI stack** | ConvLSTM on MI300X — compute story aligned with BAH hardware narrative |
| **Open sector plugin API** | National digital public good, not a closed SaaS |

### Elevator Pitch (30 seconds)

*"We built a live climate digital twin for India that pulls real IMD rainfall and temperature, routes floods through HydroPol2D physics, and scores compound risk to power grids and hospitals — all on an interactive map. It's running today for Pune and the Indo-Gangetic Plain. The national layer — INSAT fusion, EnKF assimilation, AMD GPU inference — is architected and ready to scale."*

---

## 6. Benefits

### System-Level Benefits

- **Self-reliant climate intelligence** aligned with Atmanirbhar Bharat and national data sovereignty
- **Hours-to-minutes** decision support vs. manual Excel + siloed portal workflows
- **Uncertainty-aware planning** — policy tested against ensembles before real-world commitment
- **Reduced disaster economic loss** — pre-positioning resources using compound risk maps
- **Research acceleration** — students access one API instead of ten portals
- **Interoperability** — feeds Meghdoot, Kisan Suvidha, NDMA dashboards via REST

### Quantified Impact Targets (National Deployment)

| Metric | Target (Year 3) |
|:---|:---|
| Regions covered | 28 states + 50 river basins |
| Forecast/planning horizon | 1–14 days (weather) + seasonal (monsoon) |
| Infrastructure assets monitored | 50,000+ (OSM + utility GIS) |
| Farmer advisories reached | 10M+ via API to state agri portals |
| Ensemble members (AMD cluster) | 50 members in < 10 min |

---

## 7. Features

### Layer 1 — Data & Ingestion

| Feature | Description | Status |
|:---|:---|:---:|
| IMD rainfall (`rain`) 0.25° daily 1901–present | via `imdlib` + [IMD CMPG portal](https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html) | ✅ Live |
| IMD `tmin` / `tmax` gridded temperature | Antecedent soil moisture driver | ✅ Live |
| IMD realtime window (7-day mean) | Near-operational state | ✅ Live |
| API soil moisture proxy | Temperature-decay antecedent precipitation index | ✅ Live |
| INSAT-3D LST / cloud imagery | [MOSDAC catalog](https://mosdac.gov.in/catalog-app/satellite.php) | 📐 Architected |
| Oceansat SST / chlorophyll | MOSDAC API (`mdapi.py`) | 📐 Architected |
| CWC river level & discharge | [NWDP](https://nwdp.nwic.gov.in/en/) + [India-WRIS](https://indiawris.gov.in/) | 📐 Architected |
| Bhuvan LULC 250K/50K | [NRSC LULC services](https://www.nrsc.gov.in/nrscnew/Apps_LULC.php) | 📐 Architected |
| ERA5 / IMDAA reanalysis background | [CDS ERA5](https://cds.climate.copernicus.eu/) + [IMDAA paper](https://doi.org/10.1175/jcli-d-20-0412.1) | 📐 Architected |
| Zarr national data lake | Dask-chunked lazy arrays | 📐 Architected |

### Layer 2 — Digital Twin Engine

| Feature | Description | Status |
|:---|:---|:---:|
| AI spatial downscaler | 0.25° → ~1 km bicubic (operational) / ConvLSTM (AMD) | ✅ / 📐 |
| Precipitation ensemble | 5-member p10/p50/p90 uncertainty bands | ✅ Live |
| EnKF data assimilation | Observation → analyzed state update | 📐 Architected |
| HydroPol2D physics routing | Local-inertial flood depth + Manning velocity | ✅ Live |
| Human instability classifier | Flag=3: STABLE/SLIDING/TOPPLING/DROWNING | ✅ Live |
| Soil-moisture-modulated infiltration | Saturated soil → increased runoff | ✅ Live |
| Drought SPI proxy | Multi-year IMD climatology comparison | ✅ Live |
| State manager | Persistent 4D tensor (lat, lon, var, time) | 📐 Architected |

### Layer 3 — Sector Applications (CART + Modules)

| Module | Capability | Status |
|:---|:---|:---:|
| **CART** — Compound Adaptation Risk Twin | Weighted flood+human+grid+social score | ✅ Live |
| Energy grid stress | OSM substations/transmission + flood depth | ✅ Live |
| Social exposure | Hospitals, schools, clinics via Overpass | ✅ Live |
| Adaptation narrative generator | Plain-language decision brief | ✅ Live |
| Agri advisory (SukhaRakshak-style) | Sowing window, irrigation, contingency | 📐 Planned |
| Urban heat + AQ | LST + emissions scenario | 📐 Planned |
| Reservoir operations | CWC inflow → release optimization | 📐 Planned |
| Sector plugin registry | `POST /api/sectors/register` | 📐 Planned |

### Layer 4 — Interfaces & UX

| Feature | Description | Status |
|:---|:---|:---:|
| FastAPI REST (`/api/simulate`) | Full pipeline JSON response | ✅ Live |
| Time series API (`/api/simulate/timeseries`) | 7-day trend progression | ✅ Live |
| Multi-region selector | YAML-driven Pune + IGP | ✅ Live |
| React + Leaflet dashboard | Zero-compile, offline-capable | ✅ Live |
| Scenario sliders | `prec_multiplier`, `temp_bias` | ✅ Live |
| HydroPol2D validation CSV export | Mass balance + pass/fail | ✅ Live |
| Multilingual (Bhashini / AI4Bharat) | Voice + text advisories | 📐 Planned |
| XAI explainability panel | ENSO attribution, historical analogs | 📐 Planned |

---

## 8. Process Flow

### End-to-End Operational Pipeline (Current — Phase A–C)

```mermaid
sequenceDiagram
    participant User as Evaluator / User
    participant UI as React Dashboard
    participant API as FastAPI (main.py)
    participant IMD as IMD Engine (imdlib)
    participant AI as AI Downscaler
    participant HYD as HydroPol2D Router
    participant OSM as OSM Overpass
    participant CART as CART Scorer

    User->>UI: Select region, date, scenario
    UI->>API: POST /api/simulate
    API->>IMD: generate_surface_state(year, doy, region)
    IMD-->>API: rainfall, tmax, tmin, soil_moisture
    API->>AI: execute_ai_downscale(rain, prec×, temp_bias)
    AI-->>API: high_res_rainfall, uncertainty_map
    API->>HYD: compute_physics_routing(rain, soil_moisture)
    HYD-->>API: flood_depth, velocity, human_classes
    API->>OSM: fetch infrastructure + social assets
    OSM-->>API: substations, hospitals, schools
    API->>CART: compute_compound_scores(all layers)
    CART-->>API: CAS grid, narrative, metrics
    API-->>UI: JSON (layers + maps + narrative)
    UI-->>User: Interactive Leaflet map + metrics
```

### National Pipeline (Complete Vision — Phase D–E)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     NATIONAL CLIMATE DIGITAL TWIN — BATCH CYCLE             │
│                          (every 1–6 hours operational)                      │
└─────────────────────────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│ 1. INGEST     │───►│ 2. NORMALIZE  │───►│ 3. ASSIMILATE │───►│ 4. FORECAST   │
│ IMD+MOSDAC+   │    │ CF-compliant  │    │ EnKF update   │    │ AI+Physics    │
│ CWC+Bhuvan    │    │ Zarr chunks   │    │ xᵃ = xᶠ+K(y-Hxᶠ)│    │ ensemble N=50 │
└───────────────┘    └───────────────┘    └───────────────┘    └───────────────┘
        │                                                              │
        ▼                                                              ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│ 8. FEEDBACK   │◄───│ 7. PUBLISH    │◄───│ 6. NARRATE    │◄───│ 5. SECTOR     │
│ Validate vs   │    │ API+Dashboard │    │ XAI+Adaptation│    │ CART+Agri+    │
│ IMD/CWC obs   │    │ +Bhashini TTS │    │ briefs        │    │ Water+Urban   │
└───────────────┘    └───────────────┘    └───────────────┘    └───────────────┘
```

### Data Assimilation Loop (EnKF — Architected)

```
Forecast ensemble {xᶠ₁…xᶠₙ}
         │
         ▼
   Observation y (INSAT LST, CWC gauge, IMD rain)
         │
         ▼
   K = PᶠHᵀ(HPᶠHᵀ + R)⁻¹
         │
         ▼
   xᵃᵢ = xᶠᵢ + K(y − Hxᶠᵢ)    for each member i
         │
         ▼
   Updated twin state → downstream sectors
```

---

## 9. Use Cases

### UC-1: Monsoon Flood — Pune Catchment (Live Demo)

**Actor:** Pune Municipal Corporation Disaster Cell  
**Trigger:** IMD issues heavy rainfall warning; `prec_multiplier` set to 2.0×  
**Flow:** Twin ingests day-210 rainfall → routes flood → flags CRITICAL substations near Mula-Mutha → identifies hospitals in DROWNING cells  
**Output:** *"Under 2.0× rainfall, 12 grid assets and 3 health facilities require pre-emptive sandbagging. Recommend reservoir pre-release at Khadakwasla."*  
**API:** `POST /api/simulate` with `region: "Pune Catchment"`

### UC-2: Indo-Gangetic Agricultural Stress

**Actor:** Bihar Agriculture Department / KVK extension officer  
**Trigger:** SPI proxy < −1.0; soil saturation < 30%  
**Flow:** Twin computes drought stress from 5-year IMD climatology → projects 7-day time series → recommends delayed sowing window  
**Output:** District advisory pushed to Meghdoot API  
**API:** `POST /api/simulate/timeseries` with `region: "Indo-Gangetic Plain"`

### UC-3: Compound Grid Outage Prevention (National)

**Actor:** Maharashtra State DISCOM  
**Trigger:** Saturated soil + extreme rainfall ensemble p90  
**Flow:** CART highlights substations where flood depth > 0.3 m AND soil moisture > 80%  
**Output:** Pre-emptive feeder shutdown schedule to prevent transformer explosion  
**Status:** Architecture complete; requires utility GIS integration

### UC-4: Reservoir Release Optimization (National — Planned)

**Actor:** CWC Reservoir Operations Cell  
**Trigger:** Cyclone forecast + upstream gauge spike  
**Flow:** CWC telemetry assimilated into twin → scenario "release 500 cumec vs 200 cumec" → downstream flood comparison  
**Data:** [CWC Flood Forecasting System](https://ffs.india-water.gov.in/)

### UC-5: Urban Heat Action Plan — Delhi NCR (Planned)

**Actor:** NDMA / State Health Department  
**Trigger:** IMD heatwave alert + INSAT LST anomaly  
**Flow:** Urban heat module combines `tmax` bias + built-up fraction from Bhuvan → hospital surge risk map  
**Reference:** Delhi post-monsoon AQ digital twin research (single-city precedent)

### UC-6: Research & Education

**Actor:** IIT climate lab / undergraduate student  
**Trigger:** Course project on monsoon downscaling  
**Flow:** Student pulls `/api/simulate` JSON → compares AI downscale vs IMD coarse → exports validation CSV  
**Benefit:** One API replaces manual `imdlib` + MATLAB + QGIS toolchain

---

## 10. Architecture & Mock Diagrams

### System Architecture (Complete Vision)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           PRESENTATION LAYER                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐   │
│  │ React+Leaflet│  │ Bhashini TTS│  │ Mobile PWA  │  │ External Apps       │   │
│  │ Dashboard   │  │ (22 langs)  │  │ (low BW)    │  │ Meghdoot/Kisan API  │   │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘   │
└─────────┼────────────────┼────────────────┼────────────────────┼───────────────┘
          └────────────────┴────────────────┴────────────────────┘
                                    │
                          ┌─────────▼─────────┐
                          │   FastAPI Gateway  │
                          │ /simulate          │
                          │ /timeseries        │
                          │ /regions           │
                          │ /sectors (plugin)  │
                          └─────────┬─────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                           DIGITAL TWIN CORE ENGINE                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ State Manager│  │ EnKF Assim.  │  │ Scenario Eng.│  │ Validation Engine│   │
│  │ 4D tensor    │  │ K gain update│  │ ensembles    │  │ mass balance CSV │   │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────────────────┘   │
│         └─────────────────┴─────────────────┘                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                          │
│  │ AI Downscaler│  │ HydroPol2D   │  │ Drought SPI  │                          │
│  │ AMD ConvLSTM │  │ Physics Route│  │ Module       │                          │
│  └──────────────┘  └──────────────┘  └──────────────┘                          │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                           SECTOR APPLICATION LAYER (CART)                       │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────────────────┐  │
│  │ Energy │ │ Social │ │ Human  │ │  Agri  │ │ Water  │ │ Urban Heat/AQ     │  │
│  │ Grid   │ │Exposure│ │ Risk   │ │Advisor │ │Reservoir│ │ Module           │  │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘ └────────────────────┘  │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                           DATA LAKE (Dask + Zarr on MinIO/S3)                   │
│  IMD │ MOSDAC │ CWC/NWDP │ Bhuvan │ ERA5 │ IMDAA │ OSM │ DEM                   │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                           COMPUTE FABRIC                                        │
│  AMD Instinct MI300X (ROCm PyTorch inference) + AMD EPYC (Dask/EnKF)           │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### CART Compound Risk Scoring Flow

```mermaid
flowchart TD
    A["IMD Rainfall + Temperature"] --> B["Soil Moisture Proxy (API)"]
    B --> C["AI Downscale 0.25° → 1km"]
    C --> D["HydroPol2D Routing"]
    D --> E1["Flood Depth Grid"]
    D --> E2["Velocity Grid"]
    D --> E3["Human Class Grid"]
    E1 --> F["OSM Grid Assets"]
    E1 --> G["OSM Social Facilities"]
    E3 --> G
    E1 --> H["CART Scorer"]
    E3 --> H
    F --> H
    G --> H
    H --> I["CAS Grid + Narrative"]
    I --> J["Dashboard + API"]
```

### Deployment Topology (National Production)

```
                    ┌─────────────────────────────────┐
                    │     CDN / API Gateway (TLS)     │
                    └───────────────┬─────────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
     ┌────────────────┐  ┌────────────────┐  ┌────────────────┐
     │ FastAPI Pod ×3 │  │ FastAPI Pod ×3 │  │ FastAPI Pod ×3 │
     │ (stateless)    │  │ (zone B)       │  │ (zone C)       │
     └───────┬────────┘  └───────┬────────┘  └───────┬────────┘
             └─────────────────────┼─────────────────────┘
                                   ▼
                    ┌─────────────────────────────────┐
                    │ Dask Scheduler + 8 Worker Nodes │
                    │ (AMD EPYC 64-core)              │
                    └───────────────┬─────────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
     ┌────────────────┐  ┌────────────────┐  ┌────────────────┐
     │ MinIO / S3     │  │ MI300X GPU ×4  │  │ Redis Cache    │
     │ Zarr Data Lake │  │ ConvLSTM Inf.  │  │ (region state) │
     └────────────────┘  └────────────────┘  └────────────────┘
```

---

## 11. Prototype Status

### What Is Live Today (Demonstrable)

| Component | Evidence |
|:---|:---|
| Real IMD `rain` + `tmax` + `tmin` ingestion | `src/data/imd_engine.py` — no mock data |
| Soil moisture API proxy | Temperature-driven decay |
| Pune + Indo-Gangetic Plain regions | `config/regions/*.yaml` |
| AI downscaling + uncertainty map | `src/models/downscaler.py` |
| HydroPol2D routing + human risk | `src/sector_apps/physics_router.py` |
| CART compound scoring | `src/sector_apps/compound_risk.py` |
| OSM grid + social exposure | Live Overpass queries |
| FastAPI + React dashboard | http://127.0.0.1:8000 |
| 7-day time series API | `/api/simulate/timeseries` |
| Validation CSV export | HydroPol2D-schema mass balance |

### Run Command

```bash
cd project
pip install -r requirements.txt
uvicorn main:app --reload
# Open http://127.0.0.1:8000
```

---

## 12. Technology Stack (Top to Bottom)

| Layer | Technology | Where Used | Purpose |
|:---|:---|:---|:---|
| **Presentation** | React 18 (CDN) | `frontend/app.js` | Dashboard UI |
| | Leaflet 1.9 | `frontend/index.html` | Geospatial maps |
| | Bhashini / AI4Bharat (planned) | TTS advisory layer | Farmer reach |
| **API Gateway** | FastAPI 0.100+ | `main.py` | REST orchestration |
| | Uvicorn | ASGI server | Production deploy |
| | Pydantic v2 | Request schemas | Validation |
| **Sector Apps** | Custom Python modules | `src/sector_apps/` | CART, energy, social |
| | HydroPol2D MATLAB vault | `hydropol2d/*.m` | Native physics |
| | Overpass API | OSM queries | Infrastructure |
| **Twin Engine** | NumPy / SciPy | Arrays, interpolation | Core numerics |
| | xarray | `imd_engine.py` | Labeled climate grids |
| | imdlib | IMD download | National rainfall/temp |
| | PyTorch + ROCm (arch.) | `amd_model_core.py` | GPU downscaler |
| | Custom EnKF (arch.) | Assimilation module | State correction |
| **Data Lake** | Zarr + Dask (arch.) | National chunks | Petabyte-scale |
| | MinIO / AWS S3 | Object storage | Raw + processed |
| | NetCDF4 / rioxarray | Format I/O | ERA5, MOSDAC |
| **Config** | PyYAML | `config/regions/` | Region profiles |
| **Validation** | Pandas | CSV export | Mass balance QA |
| **Compute** | AMD Instinct MI300X | GPU inference | ConvLSTM ensemble |
| | AMD EPYC | CPU cluster | Dask + EnKF |
| | ROCm 6.x | [ROCm docs](https://rocm.docs.amd.com/) | GPU software stack |
| **DevOps** | Docker | Container images | Reproducible deploy |
| | GitHub Actions (planned) | CI/CD | Test + lint |

---

## 13. Implementation Cost (Honest Breakdown)

> **Assumption:** National deployment over 3 years, hybrid cloud + 1 on-prem AMD HPC rack.  
> **Currency:** INR (₹) at ~₹84/USD. Figures are order-of-magnitude for planning and pitch honesty.

### Phase 1 — Hackathon / PoC (Completed: ~₹2–5 Lakhs equivalent labour)

| Item | Cost | Notes |
|:---|---:|:---|
| Developer labour (3 months, 3 students) | ₹0 (academic) | Sweat equity |
| Cloud compute (CPU, IMD download) | ₹5,000–15,000 | AWS/GCP t3 instances |
| Domain + SSL | ₹1,500/yr | `.in` domain optional |
| MOSDAC registration | Free | [MOSDAC signup](https://mosdac.gov.in/) |
| IMD data | Free | Open gridded products |
| OSM Overpass | Free | Public API (rate limits) |
| MATLAB licence | ₹0–2,00,000 | Campus licence or Python fallback |
| **PoC Total** | **₹10,000–2,20,000** | Highly variable |

### Phase 2 — State Pilot (1 state, 12 months)

| Item | Annual Cost (INR) | Notes |
|:---|---:|:---|
| Engineering team (4 FTE) | ₹48,00,000–80,00,000 | ₹1–1.7L/month per engineer |
| AMD EPYC cloud (Dask cluster) | ₹6,00,000–12,00,000 | 8-node cluster |
| AMD MI300X GPU (1–2 cards cloud) | ₹12,00,000–24,00,000 | Inference + training |
| Object storage (10 TB Zarr) | ₹1,20,000–3,00,000 | S3/MinIO |
| MOSDAC data agreements | ₹0–50,000 | NRT access may need MOU |
| CWC/NWDP API integration | ₹0 | Government open data |
| CDN + API hosting | ₹60,000–2,00,000 | |
| Security audit | ₹3,00,000–8,00,000 | Required for govt deploy |
| **State Pilot Total** | **₹70–130 Lakhs/year** | |

### Phase 3 — National Scale (3 years)

| Item | 3-Year Cost (INR) | Notes |
|:---|---:|:---|
| Core platform team (12 FTE) | ₹3.6–6.0 Crore | Backend, ML, climate, UX |
| AMD HPC rack (on-prem MI300X ×8) | ₹2.5–4.0 Crore | Capex; or ₹80L/yr cloud |
| Data lake storage (500 TB) | ₹45–90 Lakhs | Zarr + backups |
| MOSDAC + NRSC + IMD MOUs | ₹10–30 Lakhs | Legal + NRT privileges |
| State rollout (28 states × ₹20L) | ₹5.6 Crore | Config + training |
| Bhashini multilingual integration | ₹30–60 Lakhs | TTS/STT API |
| Operations & maintenance (15%/yr) | ₹1.0–1.5 Crore | Monitoring, patches |
| **National 3-Year Total** | **₹13–20 Crore** | Comparable to mid-size govt IT project |

### Cost Honesty Statement for Judges

- **Hackathon demo:** essentially **free data + student labour** — highly cost-effective PoC
- **National twin:** **₹13–20 Crore over 3 years** is realistic and **orders of magnitude cheaper** than EU DestinE (€315M+ EU funding)
- **Primary cost driver:** GPU compute + skilled climate/ML engineers, not API fees
- **IMD/ISRO data:** largely **free**; MOSDAC NRT may need institutional agreement

---

## 14. Benefits by Stakeholder

| Stakeholder | Direct Benefit | How |
|:---|:---|:---|
| **Farmers & rural communities** | Timely sowing/irrigation advisories | Agri module + Bhashini voice in 22 languages |
| **State disaster managers (SDMA)** | Compound flood+grid+health risk map | CART dashboard per YAML region |
| **IMD / MOSDAC / CWC** | Operationalizes their open data | Twin becomes downstream consumer + validator |
| **NDMA / MoEFCC** | Scenario testing for heat/flood policy | What-if sliders before notification issuance |
| **DISCOMs / energy sector** | Pre-emptive asset protection | OSM substation flood scoring |
| **Health departments** | Hospital surge planning | Social exposure + human DROWNING class |
| **Insurance & agri-fintech** | Parametric risk indices | API CAS scores per grid cell |
| **Researchers** | Unified India climate API | Replaces 10-portal manual pipeline |
| **Students** | Open architecture to learn DT design | FastAPI + documented YAML configs |
| **ISRO / BAH evaluators** | Demonstrates space-data → decision chain | INSAT → twin → adaptation narrative |

---

## 15. Unique Innovations (Our Original Contributions)

These are **genuinely differentiated ideas** beyond a standard "climate dashboard":

### 1. Compound Adaptation Risk Twin (CART) — *Industry First for India*

Most systems score **one hazard at a time**. CART fuses **flood depth × human instability × grid criticality × social exposure** into a single **Compound Adaptation Score (CAS)** with a plain-language narrative. This mirrors how disasters actually kill people — compound failures, not single variables.

### 2. "Implemented vs Architected" Dual-Layer Engineering

Instead of over-promising a broken national system, we ship **live IMD + HydroPol2D + CART for Pune/IGP** while presenting **EnKF + MOSDAC + AMD** as a documented, equation-backed national layer. Evaluators get **honesty + depth** — a rare combination in hackathons.

### 3. YAML Region Activation (Config-as-Scale)

Adding Maharashtra or Assam is **one YAML file**, not a code fork. This mirrors Kubernetes/GitOps philosophy applied to climate simulation — a pattern not seen in DestinE or SukhaRakshak.

### 4. Physics-Informed Human Risk (HydroPol2D Flag=3)

We port **peer-reviewed hydrology human-instability classification** (STABLE → DROWNING) into the API response — connecting ISRO/IMD weather data to **life-safety outcomes**, not just coloured rainfall maps.

### 5. Temperature-Driven Soil Moisture Without Satellite SM

Before MOSDAC soil moisture is integrated, we derive **API soil moisture from real IMD `tmax`** — physically motivated, zero mock data, and it **feeds back into infiltration** in the physics router. This closes the land-atmosphere loop cheaply.

### 6. Sector Plugin Registry (Architected)

`POST /api/sectors/register` — any IIT lab publishes a `crop_yield_model(state_tensor) → risk_grid`. The twin becomes **national climate infrastructure**, not a monolith.

### 7. Time-Series Twin Progression

`/api/simulate/timeseries` runs **sequential daily state evolution** — the first step toward a true **4D twin** rather than a static snapshot.

### 8. AMD-First Climate AI (Not Generic Cloud)

Explicit [ROCm PyTorch path](https://rocm.blogs.amd.com/artificial-intelligence/ai-weather-forecasting/README.html) for ConvLSTM downscaling, citing AMD's own weather-forecasting blog — aligned with BAH hardware narrative.

---

## 16. References & Data Sources

### Hackathon & Institutional

| Resource | URL |
|:---|:---|
| Bharatiya Antariksh Hackathon 2026 | https://hack2skill.com/event/bah2026/ |
| ISRO | https://www.isro.gov.in/ |
| BAH Problem Statement Session (video summary) | https://youtubesummary.com/summary/zV7zBF0SHQo |

### Meteorological — IMD

| Dataset | Resolution | Period | URL |
|:---|:---|:---|:---|
| IMD 0.25° daily rainfall | 0.25° | 1901–present | https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html |
| IMD rainfall NetCDF | 0.25° | 1901–present | https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html |
| IMD gridded temperature | 0.5° (realtime) | Daily | via [imdlib docs](https://imdlib.readthedocs.io/) |
| IMDLIB Python package | — | — | https://github.com/iamsaswata/imdlib |
| IMDLIB documentation | — | — | https://imdlib.readthedocs.io/en/latest/ |
| IMD Mausam app | — | — | https://mausam.imd.gov.in/ |
| Pai et al. (2014) rainfall dataset citation | — | — | MAUSAM 65(1), IMD Pune |

### Satellite — ISRO / MOSDAC

| Dataset | Platform | URL |
|:---|:---|:---|
| MOSDAC home | INSAT, Oceansat | https://mosdac.gov.in/ |
| INSAT-3D products | Geostationary | https://mosdac.gov.in/insat-3d |
| MOSDAC catalog / API | Satellite search | https://mosdac.gov.in/catalog-app/satellite.php |
| MOSDAC download API manual | `mdapi.py` | https://www.mosdac.gov.in/downloadapi-manual |
| Bhuvan geoportal | LULC, DEM, thematic | https://bhuvan.nrsc.gov.in/ |
| NRSC LULC applications | 250K/50K/10K | https://www.nrsc.gov.in/nrscnew/Apps_LULC.php |

### Hydrological — CWC / Jal Shakti

| Dataset | URL |
|:---|:---|
| National Water Data Portal (NWDP) | https://nwdp.nwic.gov.in/en/ |
| CWC datasets on NWDP | https://nwdp.nwic.gov.in/en/dataset/?organization=cwc |
| India Water Resources Information System | https://indiawris.gov.in/ |
| CWC Flood Forecasting System | https://ffs.india-water.gov.in/ |
| HydroSwift (Python CWC client) | https://github.com/carbform/HydroSwift |
| GUARDIAN discharge dataset paper | https://www.nature.com/articles/s41597-024-03923-8 |

### Reanalysis & Background Climate

| Dataset | Resolution | URL |
|:---|:---|:---|
| ERA5 complete reanalysis | ~31 km / 0.25° | https://cds.climate.copernicus.eu/datasets/reanalysis-era5-complete |
| Copernicus Climate Data Store | — | https://cds.climate.copernicus.eu/ |
| IMDAA India monsoon reanalysis | 12 km | https://doi.org/10.1175/jcli-d-20-0412.1 |
| NCMRWF RDS portal | IMDAA access | https://rds.ncmrwf.gov.in |

### Competitor & Research References

| Topic | URL |
|:---|:---|
| Destination Earth overview | https://destination-earth.eu/destination-earth/ |
| DestinE Climate DT | https://destine.ecmwf.int/climate-change-adaptation-digital-twin-climate-dt/ |
| DestinE GMD paper (2026) | https://gmd.copernicus.org/articles/19/2821/2026/ |
| SukhaRakshak AI (IWMI) | https://www.iwmi.org/blogs/india-to-get-its-first-ai-based-chatbot-to-tackle-drought/ |
| SukhaRakshak policy brief (PDF) | https://reliefweb.int/attachments/f456130f-bd27-48d2-af63-db0b12e4791b/SukhaRakshak%20AI%20-%20FINAL%20-%202025%2012%2018%20%281%29%20%282%29.pdf |
| India Water Portal — SukhaRakshak | https://www.indiawaterportal.org/agriculture/ai-based-drought-advisory-tool-launched-in-india |

### Compute — AMD

| Resource | URL |
|:---|:---|
| ROCm documentation | https://rocm.docs.amd.com/ |
| PyTorch on ROCm compatibility | https://rocm.docs.amd.com/en/latest/compatibility/ml-compatibility/pytorch-compatibility.html |
| AMD AI weather forecasting blog | https://rocm.blogs.amd.com/artificial-intelligence/ai-weather-forecasting/README.html |
| AMD Instinct MI300X optimization | https://rocm.docs.amd.com/en/latest/how-to/rocm-for-ai/inference-optimization/workload.html |

### Infrastructure & Open Data

| Resource | URL |
|:---|:---|
| OpenStreetMap | https://www.openstreetmap.org/ |
| Overpass API | https://overpass-api.de/ |
| AI4Bharat (multilingual AI) | https://ai4bharat.iitm.ac.in/ |
| Bhashini (language translation) | https://bhashini.gov.in/ |

### Key Academic Citations

1. Pai, D.S., et al. (2014). *Development of a new high spatial resolution daily gridded rainfall data set over India.* MAUSAM, 65(1), 1–18.
2. Nandi, S., Patel, P., & Swain, S. (2024). *IMDLIB: An open-source library for retrieval, processing and spatiotemporal exploratory assessments of gridded meteorological observation datasets over India.* Environmental Modelling & Software, 105869.
3. Rao, S.A., et al. (2021). *IMDAA: High Resolution Satellite-era Reanalysis for the Indian Monsoon Region.* Journal of Climate. https://doi.org/10.1175/jcli-d-20-0412.1
4. Sandu, I., et al. (2026). *The Destination Earth digital twin for climate change adaptation.* Geoscientific Model Development, 19, 2821–2851.

---

## Appendix A — Implemented vs Architected Summary

| Layer | ✅ Live (Demo) | 📐 Architected (National) |
|:---|:---|:---|
| Data | IMD rain/tmin/tmax, OSM | MOSDAC, CWC, Bhuvan, ERA5, IMDAA, Zarr |
| AI | Bicubic downscaler + ensemble | AMD ConvLSTM/ViT on ROCm |
| Assimilation | Scenario ensemble | EnKF with INSAT/CWC observations |
| Physics | Python + HydroPol2D `.m` vault | Distributed HydroPol2D HPC |
| Sectors | CART (grid, social, human, drought) | Agri, water, urban heat, AQ |
| Regions | Pune, Indo-Gangetic Plain | 28 states via YAML |
| UX | React dashboard + time series | Bhashini multilingual + XAI |

---

## Appendix B — Judge Pitch (Closing Slide)

> **We did not build a chart dashboard. We built India's Compound Adaptation Risk Twin.**
>
> Phase A–C runs live on real IMD data for Pune and the Indo-Gangetic Plain — flood physics, human risk, grid exposure, and adaptation narratives.
>
> Phase D–E is the national blueprint — INSAT fusion, EnKF assimilation, and AMD Instinct GPU inference — **Destination Earth for India, on Indian data, for Indian decisions.**

---

*Document version: 1.0 | Project: AI-Powered Digital Twin of India's Climate | BAH 2026*
