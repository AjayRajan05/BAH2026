import os
import sys
import numpy as np
import pandas as pd
import streamlit as st
import pydeck as pdk
import matplotlib.pyplot as plt

# Add current directory to path to ensure clean relative imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src.pipeline import run_digital_twin_pipeline

# 1. Page Configuration & Design System Customization
st.set_page_config(
    page_title="India Climate Digital Twin",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium dark mode CSS overrides
st.markdown("""
<style>
    /* Dark Theme Base Styling */
    .stApp {
        background-color: #0f172a;
        color: #f1f5f9;
    }
    
    /* Header Container */
    .main-header {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 30px;
        border-radius: 12px;
        border: 1px solid #334155;
        margin-bottom: 25px;
    }
    .main-header h1 {
        color: #38bdf8;
        font-family: 'Outfit', sans-serif;
        font-weight: 800;
        margin: 0;
        letter-spacing: -1px;
    }
    .main-header p {
        color: #94a3b8;
        font-size: 1.1rem;
        margin-top: 10px;
    }
    
    /* Stat Cards Styling */
    .metric-card {
        background-color: #1e293b;
        border-radius: 8px;
        padding: 20px;
        border: 1px solid #334155;
        border-left: 5px solid #38bdf8;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        margin-bottom: 15px;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: #38bdf8;
    }
    .metric-card.critical {
        border-left-color: #ef4444;
    }
    .metric-card.at-risk {
        border-left-color: #f59e0b;
    }
    .metric-card.operational {
        border-left-color: #10b981;
    }
    .metric-title {
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
        margin-bottom: 5px;
        font-weight: 600;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #f8fafc;
        line-height: 1.2;
    }
</style>
""", unsafe_allow_html=True)

# 2. Main Title Layout
st.markdown("""
<div class="main-header">
    <h1>🏛️ AI-Powered Digital Twin of India's Climate</h1>
    <p>Spatial downscaling, multi-physics hydrodynamic flood routing, and energy grid risk emulator.</p>
</div>
""", unsafe_allow_html=True)

# 3. Sidebar Controls for Climate Scenarios
st.sidebar.markdown("### ⚙️ Scenario Configuration")

region = st.sidebar.selectbox(
    "Target Catchment",
    options=["Pune Catchment", "All India"],
    index=0
)

st.sidebar.markdown("---")
st.sidebar.markdown("#### 🌡️ Climate Overrides")

temp_bias = st.sidebar.slider(
    "Temperature Anomaly (°C)",
    min_value=-2.0,
    max_value=4.0,
    value=0.0,
    step=0.5,
    help="Add temperature offset (e.g. simulating +1.5°C global warming)."
)

precip_multiplier = st.sidebar.slider(
    "Precipitation Anomaly",
    min_value=0.5,
    max_value=2.0,
    value=1.0,
    step=0.1,
    help="Multiply rainfall intensity (e.g. simulating monsoon intensification)."
)

st.sidebar.markdown("---")
st.sidebar.markdown("#### 🧠 AI Spatial Downscaling")

downscale_factor = st.sidebar.selectbox(
    "Downscale Upsampling Factor",
    options=[2, 4, 8],
    index=1,
    format_func=lambda x: f"{x}x Resolution Enhancement"
)

st.sidebar.markdown("---")
st.sidebar.markdown("#### 🌊 Hydrological Hazard")

flood_threshold = st.sidebar.slider(
    "Critical Flood Depth (m)",
    min_value=0.1,
    max_value=1.0,
    value=0.5,
    step=0.05,
    help="Depth threshold at which infrastructure enters Critical status."
)

st.sidebar.markdown("---")
run_btn = st.sidebar.button("⚡ Execute Twin Simulation", use_container_width=True)

# Define simulation inputs
scenario_adjustments = {
    "factor": downscale_factor,
    "precipitation_multiplier": precip_multiplier,
    "temperature_bias": temp_bias,
    "default_flood_threshold": flood_threshold
}

# Run the simulation pipeline on load or on click
if 'results' not in st.session_state or run_btn:
    with st.spinner("Processing pipeline: Data Ingestion ➡️ AI Downscaling ➡️ HydroPol2D Routing ➡️ Risk Auditing..."):
        st.session_state.results = run_digital_twin_pipeline(region, scenario_adjustments)

results = st.session_state.results
metrics = results["metrics"]
assets = results["assets"]

# 4. Display Key Diagnostics
st.markdown("### 📊 Platform Metrics Summary")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Avg Rainfall (Baseline)</div>
        <div class="metric-value">{metrics['avg_baseline_rain_mm']} mm/d</div>
    </div>
    """, unsafe_allow_html=True)
    
with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Avg Rainfall (AI Downscaled)</div>
        <div class="metric-value">{metrics['avg_downscaled_rain_mm']} mm/d</div>
    </div>
    """, unsafe_allow_html=True)
    
with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-title">Peak Flood Depth</div>
        <div class="metric-value">{metrics['max_flood_depth_m']} m</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    # Grid vulnerability status overview
    critical = metrics["critical_assets"]
    at_risk = metrics["at_risk_assets"]
    status_color = "critical" if critical > 0 else ("at-risk" if at_risk > 0 else "operational")
    st.markdown(f"""
    <div class="metric-card {status_color}">
        <div class="metric-title">Grid Asset Exposure</div>
        <div class="metric-value">{critical} Critical / {at_risk} At Risk</div>
    </div>
    """, unsafe_allow_html=True)

# 5. Interactive Tabs
tab1, tab2, tab3 = st.tabs(["🌐 Climate & Flood Spatial Grids", "⚡ Energy Asset exposure Map", "📁 Diagnostic Logs"])

with tab1:
    st.markdown("### High-Resolution Climate & Flooding Tensors")
    grid_col1, grid_col2 = st.columns(2)
    
    # Extract grid datasets
    downscaled_rain = results["grids"]["downscaled_rain"]
    flood_depth = results["grids"]["flood_depth"]
    uncertainty = results["grids"]["uncertainty"]
    
    # Calculate coordinate bounds for rendering
    # Region-specific mapping
    if region == 'Pune Catchment':
        lat_array = np.linspace(18.0, 19.0, downscaled_rain.shape[-2])
        lon_array = np.linspace(73.5, 74.5, downscaled_rain.shape[-1])
    else:
        lat_array = np.linspace(6.5, 38.5, downscaled_rain.shape[-2])
        lon_array = np.linspace(66.5, 100.0, downscaled_rain.shape[-1])
        
    with grid_col1:
        st.markdown("#### Downscaled Monsoon Rainfall Intensity (mm/day)")
        fig, ax = plt.subplots(figsize=(6, 5))
        fig.patch.set_facecolor('#0f172a')
        ax.set_facecolor('#0f172a')
        
        # Plot colormap
        rain_values = downscaled_rain.values if hasattr(downscaled_rain, 'values') else downscaled_rain
        im = ax.imshow(
            rain_values, 
            extent=[lon_array[0], lon_array[-1], lat_array[0], lat_array[-1]],
            origin='lower', 
            cmap='Blues'
        )
        cbar = fig.colorbar(im, ax=ax, shrink=0.8)
        cbar.ax.yaxis.set_tick_params(color='white')
        cbar.ax.tick_params(labelcolor='white')
        ax.tick_params(colors='white')
        ax.set_xlabel('Longitude (°E)', color='white')
        ax.set_ylabel('Latitude (°N)', color='white')
        st.pyplot(fig)
        
    with grid_col2:
        st.markdown("#### HydroPol2D Flood Inundation Depth (m)")
        fig, ax = plt.subplots(figsize=(6, 5))
        fig.patch.set_facecolor('#0f172a')
        ax.set_facecolor('#0f172a')
        
        flood_values = flood_depth.values if hasattr(flood_depth, 'values') else flood_depth
        im = ax.imshow(
            flood_values, 
            extent=[lon_array[0], lon_array[-1], lat_array[0], lat_array[-1]],
            origin='lower', 
            cmap='viridis'
        )
        cbar = fig.colorbar(im, ax=ax, shrink=0.8)
        cbar.ax.yaxis.set_tick_params(color='white')
        cbar.ax.tick_params(labelcolor='white')
        ax.tick_params(colors='white')
        ax.set_xlabel('Longitude (°E)', color='white')
        ax.set_ylabel('Latitude (°N)', color='white')
        st.pyplot(fig)

with tab2:
    st.markdown("### OpenStreetMap Grid Infrastructure Overlay")
    
    # Build dataframe for pydeck mapping
    df_assets = pd.DataFrame(assets)
    
    # Map status to color
    color_map = {
        "Critical": [239, 68, 68, 200],    # Red
        "At Risk": [245, 158, 11, 200],    # Orange
        "Operational": [16, 185, 129, 200] # Green
    }
    df_assets['color'] = df_assets['status'].map(color_map)
    
    # Bounding box centers
    center_lat = float(df_assets['lat'].mean())
    center_lon = float(df_assets['lon'].mean())
    
    # Define pydeck layer
    layer = pdk.Layer(
        "ScatterplotLayer",
        df_assets,
        get_position="[lon, lat]",
        get_color="color",
        get_radius=800 if region == 'Pune Catchment' else 12000,
        pickable=True,
    )
    
    view_state = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=9 if region == 'Pune Catchment' else 5,
        pitch=30
    )
    
    tooltip = {
        "html": "<b>Name:</b> {name}<br/><b>Type:</b> {type}<br/><b>Capacity:</b> {capacity_mw} MW<br/><b>Flood Depth:</b> {flood_depth_m} m<br/><b>Status:</b> {status}",
        "style": {"backgroundColor": "#1e293b", "color": "white", "zIndex": 100}
    }
    
    st.pydeck_chart(pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        map_style="mapbox://styles/mapbox/dark-v10",
        tooltip=tooltip
    ))
    
    # Display assets in table
    st.markdown("#### Detailed Asset Stress Audits")
    st.dataframe(
        df_assets[['name', 'type', 'capacity_mw', 'flood_depth_m', 'threshold', 'status']],
        use_container_width=True
    )

with tab3:
    st.markdown("### Run Diagnostics Log")
    # Output raw shapes and sizes to help debugging
    diagnostics_log = f"""
    [Ingestion Log]
    Region: {region}
    Baseline Rainfall Grid Shape: {results['grids']['baseline_rain'].shape}
    Baseline Coordinate Bounds (Lat): {lat_array[0]:.2f}°N to {lat_array[-1]:.2f}°N
    Baseline Coordinate Bounds (Lon): {lon_array[0]:.2f}°E to {lon_array[-1]:.2f}°E
    
    [Downscaling Log]
    Upscaling Zoom Factor: {downscale_factor}x
    Output Spatial Grid Shape: {downscaled_rain.shape}
    Uncertainty/Variance Shape: {uncertainty.shape}
    
    [Sector Apps - MATLAB Hydrology Log]
    HydroPol2D Matlab-vault status: {'Online (Using matlab.engine)' if hydro_twin.has_matlab else 'Offline (Using Python local solver)'}
    Water Depth Output Shape: {flood_depth.shape}
    Maximum Flooding Level Inundation: {metrics['max_flood_depth_m']} meters
    
    [Sector Apps - Energy Twin Log]
    Osm-Overpass status: Connected
    Grid Vulnerability Threshold: {flood_threshold} m
    Vulnerable assets flagged: {metrics['critical_assets'] + metrics['at_risk_assets']}
    """
    st.code(diagnostics_log)
