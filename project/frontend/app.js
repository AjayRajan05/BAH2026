const { useState, useEffect, useRef, useCallback } = React;

const HUMAN_CLASS_COLORS = {
  STABLE: null,
  SLIDING: "rgba(251,191,36,0.55)",
  TOPPLING: "rgba(249,115,22,0.6)",
  DROWNING: "rgba(168,85,247,0.65)",
};

function rainColor(value, maxVal) {
  const t = Math.min(value / Math.max(maxVal, 1), 1);
  const r = Math.round(30 + t * 180);
  const g = Math.round(80 + (1 - t) * 100);
  const b = Math.round(200 - t * 160);
  return `rgba(${r},${g},${b},0.45)`;
}

function floodColor(depth, maxDepth) {
  const t = Math.min(depth / Math.max(maxDepth, 0.01), 1);
  return `rgba(${Math.round(20 + t * 40)},${Math.round(60 + t * 40)},${Math.round(200 - t * 80)},${0.35 + t * 0.35})`;
}

function casColor(score) {
  const t = Math.min(score, 1);
  return `rgba(${Math.round(220 * t)},${Math.round(40 + 60 * (1 - t))},${Math.round(180 * (1 - t))},${0.25 + t * 0.45})`;
}

function uncertaintyColor(value, maxVal) {
  const t = Math.min(value / Math.max(maxVal, 0.01), 1);
  return `rgba(100,180,255,${0.15 + t * 0.35})`;
}

function ClimateTwinDashboard() {
  const [regions, setRegions] = useState(["Pune Catchment", "Indo-Gangetic Plain"]);
  const [region, setRegion] = useState("Pune Catchment");
  const [year, setYear] = useState(2024);
  const [day, setDay] = useState(210);
  const [precMultiplier, setPrecMultiplier] = useState(1.5);
  const [tempBias, setTempBias] = useState(1.2);
  const [useRealtime, setUseRealtime] = useState(false);
  const [runEnsemble, setRunEnsemble] = useState(false);
  const [loading, setLoading] = useState(false);
  const [tsLoading, setTsLoading] = useState(false);
  const [status, setStatus] = useState("Ready — configure parameters and trigger pipeline.");
  const [metrics, setMetrics] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [timeline, setTimeline] = useState(null);

  const mapInstance = useRef(null);
  const layerGroupRef = useRef(null);

  useEffect(() => {
    fetch("/api/regions")
      .then((r) => r.json())
      .then((data) => {
        const names = (data.regions || []).map((p) => p.display_name);
        if (names.length) setRegions(names);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (mapInstance.current) return;
    const map = L.map("map", { zoomControl: true }).setView([18.5, 74.0], 10);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://openstreetmap.org">OpenStreetMap</a>',
      maxZoom: 18,
    }).addTo(map);
    layerGroupRef.current = L.layerGroup().addTo(map);
    mapInstance.current = map;
  }, []);

  const clearMapLayers = useCallback(() => {
    if (layerGroupRef.current) layerGroupRef.current.clearLayers();
  }, []);

  const renderGridLayer = useCallback((grid, bbox, colorFn, maxVal, minVal = 0) => {
    const latMin = bbox.lat_min, latMax = bbox.lat_max;
    const lonMin = bbox.lon_min, lonMax = bbox.lon_max;
    const rows = grid.length;
    const cols = grid[0]?.length || 0;
    const dLat = (latMax - latMin) / rows;
    const dLon = (lonMax - lonMin) / cols;

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const val = grid[r][c];
        if (val <= minVal) continue;
        const south = latMin + r * dLat;
        const north = south + dLat;
        const west = lonMin + c * dLon;
        const east = west + dLon;
        L.rectangle([[south, west], [north, east]], {
          color: "transparent",
          fillColor: colorFn(val, maxVal),
          fillOpacity: 0.7,
          weight: 0,
          interactive: false,
        }).addTo(layerGroupRef.current);
      }
    }
  }, []);

  const renderHumanRiskLayer = useCallback((classGrid, bbox) => {
    const latMin = bbox.lat_min, latMax = bbox.lat_max;
    const lonMin = bbox.lon_min, lonMax = bbox.lon_max;
    const rows = classGrid.length;
    const cols = classGrid[0]?.length || 0;
    const dLat = (latMax - latMin) / rows;
    const dLon = (lonMax - lonMin) / cols;

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const cls = classGrid[r][c];
        const fill = HUMAN_CLASS_COLORS[cls];
        if (!fill) continue;
        const south = latMin + r * dLat;
        const north = south + dLat;
        const west = lonMin + c * dLon;
        const east = west + dLon;
        L.rectangle([[south, west], [north, east]], {
          color: "transparent",
          fillColor: fill,
          fillOpacity: 0.75,
          weight: 0,
          interactive: false,
        }).addTo(layerGroupRef.current);
      }
    }
  }, []);

  const renderInfrastructure = useCallback((assets) => {
    assets.forEach((asset) => {
      const color = asset.risk_status === "CRITICAL" ? "#ef4444" : "#22c55e";
      L.circleMarker([asset.lat, asset.lon], {
        radius: 7,
        color: "#fff",
        weight: 1,
        fillColor: color,
        fillOpacity: 0.9,
      })
        .bindPopup(
          `<strong>${asset.name}</strong><br/>` +
          `Type: ${asset.power_type}<br/>` +
          `Flood: ${asset.flood_depth_m} m<br/>` +
          `<b>${asset.risk_status}</b>`
        )
        .addTo(layerGroupRef.current);
    });
  }, []);

  const renderSocialAssets = useCallback((assets) => {
    assets.forEach((asset) => {
      const colors = { HIGH: "#f97316", MODERATE: "#eab308", LOW: "#38bdf8" };
      const color = colors[asset.exposure_level] || "#38bdf8";
      L.circleMarker([asset.lat, asset.lon], {
        radius: 6,
        color: "#fff",
        weight: 1,
        fillColor: color,
        fillOpacity: 0.95,
      })
        .bindPopup(
          `<strong>${asset.name}</strong><br/>` +
          `${asset.facility_type}<br/>` +
          `Exposure: <b>${asset.exposure_level}</b><br/>` +
          `Human class: ${asset.human_risk_class}`
        )
        .addTo(layerGroupRef.current);
    });
  }, []);

  const triggerPipeline = async () => {
    setLoading(true);
    setStatus("⚡ CART pipeline: IMD → Downscale → HydroPol2D → Human Risk → OSM...");
    clearMapLayers();
    setNarrative(null);

    try {
      const response = await fetch("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          region,
          year: Number(year),
          day: Number(day),
          prec_multiplier: precMultiplier,
          temp_bias: tempBias,
          use_realtime_imd: useRealtime,
          run_ensemble: runEnsemble,
          compute_drought: true,
          export_validation: true,
        }),
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      setMetrics(data.metrics);
      setNarrative(data.narrative);

      const bbox = data.metadata.bbox;
      const rainMax = data.metrics.peak_daily_rainfall_mm;
      const floodMax = data.metrics.max_flood_depth_m;
      const casMax = data.metrics.max_compound_score || 1;

      renderGridLayer(data.layers.high_res_rainfall, bbox, rainColor, rainMax);
      renderGridLayer(data.layers.flood_depths, bbox, floodColor, floodMax);
      if (data.layers.flood_depth_p10 && data.layers.flood_depth_p90) {
        const uMax = Math.max(
          ...data.layers.flood_depth_std.flat().map(Math.abs), 0.01
        );
        renderGridLayer(
          data.layers.flood_depth_std, bbox, uncertaintyColor, uMax, 0.001
        );
      }
      if (data.layers.velocity_m_s) {
        const velMax = data.human_risk?.summary?.max_velocity_m_s || 1;
        renderGridLayer(
          data.layers.velocity_m_s, bbox,
          (v, mx) => `rgba(180,60,220,${0.2 + 0.6 * Math.min(v / Math.max(mx, 0.01), 1)})`,
          velMax, 0.01
        );
      }
      renderHumanRiskLayer(data.layers.human_risk_classes, bbox);
      if (data.layers.compound_adaptation_score) {
        renderGridLayer(
          data.layers.compound_adaptation_score, bbox, casColor, casMax, 0.35
        );
      }
      renderInfrastructure(data.infrastructure);
      renderSocialAssets(data.social_exposure || []);

      if (mapInstance.current) {
        mapInstance.current.fitBounds([
          [bbox.lat_min, bbox.lon_min],
          [bbox.lat_max, bbox.lon_max],
        ]);
      }

      setStatus(
        `✅ CART complete — CAS ${data.metrics.max_compound_score}, ` +
        `${data.metrics.unsafe_human_cells} unsafe cells, ` +
        `${data.social_exposure?.length || 0} social facilities scanned.`
      );
    } catch (err) {
      setStatus(`❌ Pipeline error: ${err.message}`);
      setMetrics(null);
      setNarrative(null);
    } finally {
      setLoading(false);
    }
  };

  const triggerTimeSeries = async () => {
    setTsLoading(true);
    setTimeline(null);
    setStatus("📈 Running 7-day time series twin progression…");

    try {
      const response = await fetch("/api/simulate/timeseries", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          region,
          year: Number(year),
          day: Number(day),
          window_days: 7,
          prec_multiplier: precMultiplier,
          temp_bias: tempBias,
        }),
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      setTimeline(data.timeline);
      setStatus(`📈 Time series complete — ${data.timeline.length} days for ${data.region}.`);
    } catch (err) {
      setStatus(`❌ Time series error: ${err.message}`);
    } finally {
      setTsLoading(false);
    }
  };

  const tsMaxRain = timeline
    ? Math.max(...timeline.map((t) => t.peak_rainfall_mm), 1)
    : 1;

  return (
    <>
      <aside id="sidebar">
        <div>
          <h1>🌏 India Climate Digital Twin</h1>
          <p className="subtitle">
            CART: Compound Adaptation Risk Twin — IMD · HydroPol2D · Human · Grid · Social
          </p>
        </div>

        <div className="panel">
          <h2>Simulation Parameters</h2>
          <label htmlFor="region">Target Indian Region</label>
          <select id="region" value={region} onChange={(e) => setRegion(e.target.value)}>
            {regions.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>

          <div className="slider-row" style={{ marginTop: "0.75rem" }}>
            <label>Year <span className="slider-value">{year}</span></label>
            <input type="range" min="2018" max="2025" value={year}
              onChange={(e) => setYear(e.target.value)} />
          </div>

          <div className="slider-row">
            <label>Day of Year <span className="slider-value">{day}</span></label>
            <input type="range" min="1" max="365" value={day}
              onChange={(e) => setDay(e.target.value)} />
          </div>

          <div className="slider-row">
            <label>Precipitation Multiplier <span className="slider-value">{precMultiplier.toFixed(1)}×</span></label>
            <input type="range" min="0.5" max="2.5" step="0.1" value={precMultiplier}
              onChange={(e) => setPrecMultiplier(parseFloat(e.target.value))} />
          </div>

          <div className="slider-row">
            <label>Temperature Shift <span className="slider-value">{tempBias >= 0 ? "+" : ""}{tempBias.toFixed(1)}°C</span></label>
            <input type="range" min="-1" max="4" step="0.1" value={tempBias}
              onChange={(e) => setTempBias(parseFloat(e.target.value))} />
          </div>

          <label className="checkbox-row">
            <input type="checkbox" checked={useRealtime} onChange={(e) => setUseRealtime(e.target.checked)} />
            Use IMD realtime window (last 7 days mean)
          </label>
          <label className="checkbox-row">
            <input type="checkbox" checked={runEnsemble} onChange={(e) => setRunEnsemble(e.target.checked)} />
            Run precipitation ensemble (5 members, uncertainty bands)
          </label>

          <button className="trigger" onClick={triggerPipeline} disabled={loading}>
            {loading ? "Running CART Pipeline…" : "⚡ Trigger Digital Twin Pipeline"}
          </button>
          <button
            className="trigger secondary"
            style={{ marginTop: "0.5rem", background: "linear-gradient(135deg, #6366f1, #4f46e5)" }}
            onClick={triggerTimeSeries}
            disabled={tsLoading || loading}
          >
            {tsLoading ? "Running Time Series…" : "📈 7-Day Time Series"}
          </button>
        </div>

        <div className="panel">
          <h2>CART Metrics</h2>
          {metrics ? (
            <div className="metrics-grid">
              <div className="metric-card">
                <div className="metric-label">Mean Temp (IMD)</div>
                <div className="metric-value">{metrics.mean_temperature_c}°C</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Soil Saturation</div>
                <div className="metric-value">{metrics.mean_soil_saturation_pct}%</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Peak Rainfall</div>
                <div className="metric-value">{metrics.peak_daily_rainfall_mm} mm</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Max Flood Depth</div>
                <div className="metric-value">{metrics.max_flood_depth_m} m</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Unsafe Human Cells</div>
                <div className={`metric-value ${metrics.unsafe_human_cells > 0 ? "purple" : "ok"}`}>
                  {metrics.unsafe_human_cells}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Max CAS Score</div>
                <div className={`metric-value ${metrics.max_compound_score >= 0.65 ? "critical" : "warn"}`}>
                  {metrics.max_compound_score}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Grid Critical</div>
                <div className={`metric-value ${metrics.assets_compromised > 0 ? "critical" : "ok"}`}>
                  {metrics.assets_compromised}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Social HIGH</div>
                <div className={`metric-value ${metrics.social_high_exposure > 0 ? "warn" : "ok"}`}>
                  {metrics.social_high_exposure}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Max Velocity</div>
                <div className="metric-value">{metrics.max_velocity_m_s} m/s</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Drought SPI</div>
                <div className={`metric-value ${metrics.drought_spi < -1 ? "critical" : "ok"}`}>
                  {metrics.drought_spi}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Drought Level</div>
                <div className="metric-value" style={{ fontSize: "0.72rem" }}>
                  {metrics.drought_stress_level}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">IMD Mode</div>
                <div className="metric-value" style={{ fontSize: "0.68rem" }}>
                  {metrics.imd_data_mode}
                </div>
              </div>
            </div>
          ) : (
            <p className="subtitle">Run the pipeline to populate CART metrics.</p>
          )}
        </div>

        {timeline && timeline.length > 0 && (
          <div className="panel">
            <h2>7-Day Trend</h2>
            <div className="timeseries-chart">
              {timeline.map((pt) => (
                <div key={pt.day} className="ts-bar-group" title={`DOY ${pt.day}`}>
                  <div
                    className="ts-bar rain"
                    style={{ height: `${(pt.peak_rainfall_mm / tsMaxRain) * 72}px` }}
                  />
                  <div className="ts-label">{pt.day}</div>
                </div>
              ))}
            </div>
            <div className="ts-legend">
              <span>Rain peak (mm)</span>
              <span>Soil: {timeline[timeline.length - 1].mean_soil_saturation_pct}%</span>
              <span>Flood: {timeline[timeline.length - 1].max_flood_depth_m} m</span>
            </div>
          </div>
        )}

        {narrative && (
          <div className="panel">
            <h2>Adaptation Narrative</h2>
            <div className="narrative-box">{narrative}</div>
          </div>
        )}

        <p className="status-bar">{status}</p>
      </aside>

      <main id="map-pane">
        <div id="map"></div>
        <div className="legend">
          <div className="legend-item"><span className="dot" style={{ background: "#22c55e" }} /> Grid OPERATIONAL</div>
          <div className="legend-item"><span className="dot" style={{ background: "#ef4444" }} /> Grid CRITICAL</div>
          <div className="legend-item"><span className="dot" style={{ background: "#a855f7" }} /> Velocity / Human risk</div>
          <div className="legend-item"><span className="dot" style={{ background: "#38bdf8" }} /> School/Hospital</div>
          <div className="legend-item"><span style={{ width: 10, height: 10, background: "rgba(220,60,60,0.5)", display: "inline-block" }} /> CAS high-risk</div>
        </div>
      </main>
    </>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<ClimateTwinDashboard />);
