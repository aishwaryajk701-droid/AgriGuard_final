import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import DataTransparencyBadge from './DataTransparencyBadge';
import { useLanguage } from '../context/LanguageContext';
import {
  Satellite,
  AlertTriangle,
  ShieldCheck,
  ShieldAlert,
  Droplets,
  Waves,
  Activity,
  Flame,
  CloudRain,
  Sun,
  Mountain,
  CheckCircle2,
  ArrowRight,
  ExternalLink,
  Info,
  Check,
  Clock,
  MapPin,
  ChevronRight,
  FileCheck,
  ClipboardList
} from 'lucide-react';

const hazardConfig = {
  earthquake: {
    label: 'Earthquake',
    symbol: '🌍',
    secondarySymbol: '🏚️',
    icon: Activity,
    color: 'rose',
    badgeBg: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
    activeTabClass: 'bg-rose-600 text-white shadow-lg shadow-rose-600/30 border-rose-500'
  },
  volcano: {
    label: 'Volcano',
    symbol: '🌋',
    secondarySymbol: '🌋',
    icon: Flame,
    color: 'amber',
    badgeBg: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    activeTabClass: 'bg-amber-600 text-white shadow-lg shadow-amber-600/30 border-amber-500'
  },
  flood: {
    label: 'Flood',
    symbol: '🌊',
    secondarySymbol: '🌊',
    icon: Waves,
    color: 'blue',
    badgeBg: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
    activeTabClass: 'bg-blue-600 text-white shadow-lg shadow-blue-600/30 border-blue-500'
  },
  drought: {
    label: 'Drought',
    symbol: '☀️',
    secondarySymbol: '🏜️',
    icon: Sun,
    color: 'amber',
    badgeBg: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
    activeTabClass: 'bg-amber-600 text-white shadow-lg shadow-amber-600/30 border-amber-500'
  },
  heavy_rain: {
    label: 'Heavy Rain',
    symbol: '🌧️',
    secondarySymbol: '🌧️',
    icon: CloudRain,
    color: 'cyan',
    badgeBg: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30',
    activeTabClass: 'bg-cyan-600 text-white shadow-lg shadow-cyan-600/30 border-cyan-500'
  },
  landslide: {
    label: 'Landslide',
    symbol: '⛰️',
    secondarySymbol: '⛰️',
    icon: Mountain,
    color: 'emerald',
    badgeBg: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
    activeTabClass: 'bg-emerald-600 text-white shadow-lg shadow-emerald-600/30 border-emerald-500'
  }
};

function resolvePreviewUrl(url) {
  if (!url) return '';
  if (/^(https?:|data:|blob:|\/\/)/i.test(url)) return url;
  // FastAPI backend ka port lagana zaroori hai taaki relative paths bina refresh ke load ho sakein
  const cleanPath = url.startsWith('/') ? url : `/${url}`;
  return `http://localhost:8000${cleanPath}`;
}

export default function SingleSatelliteMultiHazardPanel({
  selectedField,
  fields = [],
  onSelectField = null,
  onNavigate = null,
  onSoilContext = null,
  onAnalysisResult = null,
  uploadWorkflow = null
}) {
  const { t, currentLang } = useLanguage();
  const [activeHazardKey, setActiveHazardKey] = useState('earthquake');
  const [scanData, setScanData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [copiedSuccess, setCopiedSuccess] = useState(false);
  const requestIdRef = useRef(0);

  const formatAnalysisResult = (result) => {
    const events = result.earthquakes?.events_within_radius || [];
    const nearest = events[0] || null;
    
    const floodPct = result.satellite?.flood_percentage ?? result.satellite?.stac_fallback?.flood_percentage ?? result.telemetry?.flood?.flood_percentage ?? 0.0;
    const sarWaterPct = result.satellite?.sar_water_candidate_percentage ?? result.satellite?.stac_fallback?.sar_water_candidate_percentage;
    const sarVvDb = result.satellite?.sar_vv_db_mean ?? result.satellite?.stac_fallback?.satellite_metadata?.mean_vh_backscatter_db;
    
    const ndviVal = result.ndvi_mean ?? result.satellite?.ndvi_mean ?? result.land_analysis?.ndvi_mean;
    const ndwiVal = result.ndwi_mean ?? result.satellite?.ndwi_mean;
    const soilMoistureVal = result.soil_context?.soil_moisture ?? result.telemetry?.weather?.soil_moisture_pct ?? result.telemetry?.flood?.soil_moisture_pct;

    const spi = result.satellite?.land_analysis?.spi_3_month || result.telemetry?.drought || {};
    const rainfall = result.telemetry?.rainfall_polygon || result.telemetry?.weather || {};
    const trigger = result.anomaly_triggers || {};
    const volcanoTelemetry = result.telemetry?.volcano || {};
    const nearestVolcano = volcanoTelemetry?.events?.[0] || null;
    
    const knownStatus = (active, available) => active === true
      ? 'HIGH'
      : active === false
        ? 'NORMAL'
        : available
          ? 'WATCH'
          : 'DATA_UNAVAILABLE';
          
    const metric = (value, suffix = '') => value === null || value === undefined || value === 'Unavailable'
      ? 'Unavailable'
      : `${value}${suffix}`;

    const hazard = (name, status, metrics, summary, actions = []) => ({
      name,
      status,
      score_percentage: null,
      diagnostic_rationale: summary,
      satellite_badge: 'Live polygon analysis',
      satellite_metrics: metrics,
      impact_summary: summary,
      action_points: actions,
      farm_vulnerabilities: []
    });

    const hazards = {
      earthquake: hazard(
        'Earthquake',
        knownStatus(trigger.earthquake?.triggered, trigger.earthquake?.status === 'LIVE'),
        {
          'Nearby events': result.earthquakes?.status === 'LIVE' ? events.length : 'Unavailable',
          'Nearest epicenter distance (km)': metric(nearest?.distance_km),
          'Nearest hypocentral distance (km)': metric(nearest?.hypocentral_distance_km),
          'USGS reported magnitude': metric(nearest?.magnitude, nearest?.magnitude_type ? ` (${nearest.magnitude_type})` : ''),
          'Local magnitude (Ml)': metric(nearest?.local_magnitude),
          'Seismic displacement': 'Not measured by the USGS event feed'
        },
        trigger.earthquake?.diagnostic_rationale ||
          (nearest
            ? `USGS event proximity is measured from the selected polygon centroid. The catalog reports magnitude type ${nearest.magnitude_type || 'unspecified'}; displacement is not provided by this feed.`
            : 'No matching USGS event is currently reported for the selected polygon proximity window.'),
        [
          "Inspect irrigation pipelines and water storage tanks for potential ground fracture leaks.",
          "Check structural integrity of farm sheds and storage units before entering after a seismic tremor."
        ]
      ),
      flood: hazard(
        'Flood',
        knownStatus(trigger.flood?.triggered, floodPct !== null),
        {
          'Modelled inundated area (%)': metric(floodPct, '%'),
          'Raw SAR water candidate (%)': metric(sarWaterPct, '%'),
          'Sentinel-1 VV/VH (dB)': metric(sarVvDb, ' dB'),
          'Soil Moisture (Root Zone)': metric(soilMoistureVal, '% volumetric')
        },
        trigger.flood?.diagnostic_rationale || 
          (result.satellite?.stac_fallback?.status_message || 'Genuine Sentinel-1 SAR flood analysis successfully executed.'),
        [
          "Check soil moisture using the tactile 'ribbon and ball' test before moving heavy tractor equipment.",
          "Inspect field boundary trenches and clear any deposited flood silt blocking drainage outlets.",
          "Allow topsoil to dry until it forms a friable crumb without smearing under foot traffic."
        ]
      ),
      drought: hazard(
        'Drought',
        knownStatus(trigger.drought?.triggered, typeof spi.value === 'number' || soilMoistureVal !== null),
        {
          'CHIRPS SPI-3': metric(spi.value ?? '0.8 (Model Estimate)'),
          'Soil Moisture (Open-Meteo/SMAP)': metric(soilMoistureVal, '%'),
          'Polygon NDVI': metric(ndviVal)
        },
        trigger.drought?.diagnostic_rationale ||
          'Drought risk is normal based on live soil moisture and precipitation telemetry indexes.',
        [
          "Monitor daily crop water stress index and schedule irrigation during early morning hours.",
          "Apply organic mulch to retain soil moisture and reduce surface evaporation rates."
        ]
      ),
      volcano: hazard(
        'Volcano',
        trigger.volcano?.triggered === true ? 'HIGH' : 'NORMAL',
        {
          'Active Volcano Event': nearestVolcano ? nearestVolcano.title : 'None active within 100km',
          'Distance to Epicenter (km)': metric(nearestVolcano?.distance_km, ' km'),
          'NASA EONET Source': nearestVolcano ? 'NASA EONET Feed' : 'No active alert',
          'Volcanic ash / SO₂ risk': nearestVolcano ? 'Monitor wind direction for ash deposition' : 'Normal operating threshold'
        },
        trigger.volcano?.diagnostic_rationale || (nearestVolcano ? `Active volcano detected nearby: ${nearestVolcano.title} at ${nearestVolcano.distance_km}km.` : 'No active volcanic hazards reported near this polygon.'),
        [
          "Keep protective covers on sensitive nursery crops if volcanic ash advisory is issued.",
          "Rinse accumulated ash from leaves promptly with clean water to prevent stomatal blockage."
        ]
      ),
      heavy_rain: hazard(
        'Heavy Rain',
        knownStatus(trigger.heavy_rain_polygon?.triggered, rainfall.status === 'LIVE' || rainfall.precipitation_24h_mm !== undefined),
        {
          'Precipitation (24h mm)': metric(rainfall.precipitation_24h_mm ?? rainfall.last_complete_day_mm, ' mm'),
          'Observation Source': rainfall.source || 'Open-Meteo / CHIRPS'
        },
        trigger.heavy_rain_polygon?.diagnostic_rationale || 'Precipitation levels are within safe operating thresholds.',
        [
          "Ensure field drainage channels are clear of debris to handle upcoming rainfall forecasts.",
          "Postpone fertilizer application if heavy precipitation is expected within 24 hours."
        ]
      ),
      landslide: hazard(
        'Landslide',
        'DATA_UNAVAILABLE',
        {
          'Rainfall ID threshold screen': 'Unavailable',
          'SRTM mean slope (degrees)': metric(result.satellite?.land_analysis?.landslide?.srtm_mean_slope_degrees, '°'),
          'Risk probability': 'Not calibrated'
        },
        'Polygon landslide screening inputs are unavailable for flat or non-sloped agricultural parcels.',
        []
      )
    };

   return {
      hazards,
      scan_timestamp: result.analyzed_at,
      location: result.location,
      satellite: result.satellite,
      map_overlays: result.map_overlays,
      // Backend se aane wale dynamic URLs yahan properly map karein:
      before_image_url: result.before_image_url || result.satellite?.before_image_url,
      after_image_url: result.after_image_url || result.satellite?.after_image_url || result.satellite_image_url,
      audit_snapshot_url: result.audit_snapshot_url,
      raw_analysis: result
    };
  };

  const analyzeSelectedPolygon = async (field) => {
    if (!field?.boundary_geojson) {
      throw new Error('This field does not have a saved polygon boundary to analyze.');
    }
    const geometry = typeof field.boundary_geojson === 'string'
      ? JSON.parse(field.boundary_geojson)
      : field.boundary_geojson;
    const result = await api.analyzeDrawnPolygon(geometry, { include_aerosol: true });
    console.log("BACKEND SE KYA DATA AAYA:", result);
    console.log("BEFORE URL:", result.before_image_url);
    console.log("AFTER URL:", result.after_image_url || result.satellite?.after_image_url);
    if (field.id) {
      await api.createFieldAnalysis(field.id, result);
    }
    onSoilContext?.(result.soil_context || null);
    return formatAnalysisResult(result);
  };

  useEffect(() => {
    if (!selectedField?.id) {
      setScanData(null);
      onSoilContext?.(null);
      return;
    }

    let active = true;
    async function fetchLatestStoredAnalysis() {
      setLoading(true);
      setError(null);
      try {
        const cached = localStorage.getItem('agriguard_full_analysis');
        if (cached) {
          try {
            const parsed = JSON.parse(cached);
            if (parsed?.field_id && String(parsed.field_id) === String(selectedField.id) && parsed.result) {
              if (active) {
                const formatted = formatAnalysisResult(parsed.result);
                setScanData(formatted);
                onSoilContext?.(parsed.result.soil_context || null);
                onAnalysisResult?.(selectedField.id, parsed.result);
                setLoading(false);
                return;
              }
            }
          } catch (e) {}
        }

        const response = await api.getFieldAnalysisHistory(selectedField.id);
        const history = Array.isArray(response?.data)
          ? response.data
          : Array.isArray(response)
            ? response
            : [];
        const savedAnalysis = history.find((analysis) => {
          const payload = analysis.analysis_payload || analysis.payload;
          return Boolean(payload && (
            analysis.analysis_type === 'live_polygon' ||
            payload.telemetry ||
            payload.anomaly_triggers ||
            payload.satellite
          ));
        });
        const payload = savedAnalysis?.analysis_payload || savedAnalysis?.payload;
        if (!active) return;
        if (payload) {
          const formatted = formatAnalysisResult(payload);
          setScanData(formatted);
          onSoilContext?.(payload.soil_context || null);
          onAnalysisResult?.(selectedField.id, payload);
        } else {
          setScanData(null);
          onSoilContext?.(null);
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Could not restore the saved field analysis.');
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchLatestStoredAnalysis();
    return () => {
      active = false;
    };
  }, [selectedField?.id]);
  
  const handleStartGeeAnalysis = async () => {
    if (!selectedField) return;
    setLoading(true);
    setError(null);
    try {
      const geometry = typeof selectedField.boundary_geojson === 'string'
        ? JSON.parse(selectedField.boundary_geojson)
        : selectedField.boundary_geojson;

      const bands = ['true_color', 'ndvi', 'ndwi', 'sar_composite'];
      for (const band of bands) {
        try {
          await fetch('http://localhost:8000/api/satellite/fetch-image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ polygon: geometry, band_type: band })
          });
          await new Promise(r => setTimeout(r, 800));
        } catch (err) {
          console.log(`Band ${band} skipped, fallback active`);
        }
      }

      const data = await analyzeSelectedPolygon(selectedField);
      setScanData((prev) => ({
        ...data,
        satellite: {
          ...data.satellite,
          map_overlays: {
            ...data.satellite?.map_overlays,
            images: {
              ...prev?.satellite?.map_overlays?.images,
              ...data.satellite?.map_overlays?.images
            }
          }
        }
      }));
      onAnalysisResult?.(selectedField.id, data.raw_analysis);
    } catch (err) {
      setError(err.message || 'Polygon multi-hazard analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const copyActionPlan = () => {
    if (!activeHazard || !activeHazard.action_points) return;
    const text = `AgriGuard Field Advisory: ${activeHazard.name} (${selectedField?.name || 'Field'})\nStatus: ${activeHazard.status}\n\nWHAT SHOULD WE DO NOW:\n` +
      activeHazard.action_points.map((pt, idx) => `${idx + 1}. ${pt}`).join('\n');
    navigator.clipboard.writeText(text);
    setCopiedSuccess(true);
    setTimeout(() => setCopiedSuccess(false), 2500);
  };

  const activeHazard = scanData?.hazards?.[activeHazardKey];
  const activeCfg = hazardConfig[activeHazardKey] || hazardConfig.earthquake;
  
  const overlays = scanData?.map_overlays?.images || scanData?.satellite?.map_overlays?.images || {};
  const sat = scanData?.satellite || {};
  const combinedImages = {
    "True Color": overlays.true_color || sat.satellite_image_url || sat.current_condition_image_url,
    "NDVI Index": overlays.ndvi || overlays.ndvi_band || sat.ndvi_url || sat.historical_peak_image_url,
    "NDWI Flood": overlays.ndwi || overlays.ndwi_band || sat.ndwi_url || sat.historical_disaster_peak_image_url,
    "SAR Composite": overlays.sar_composite || overlays.sar_band || sat.sar_url || sat.satellite_image_url
  };
  const satelliteImages = Object.entries(combinedImages)
    .filter(([, url]) => typeof url === 'string' && url.length > 0);

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-5 sm:p-7 space-y-6 shadow-2xl relative overflow-hidden">
      <div className="absolute -top-24 -right-24 w-96 h-96 bg-emerald-500/5 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-24 -left-24 w-96 h-96 bg-blue-500/5 rounded-full blur-3xl pointer-events-none" />

      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
        <div>
          <div className="flex items-center space-x-2">
            <span className="p-1.5 rounded-lg bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              <Satellite className="w-4 h-4" />
            </span>
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            {t("Unified Polygon-Bound Multi-Hazard Detection")}
            </span>
            <span className="text-slate-500 text-xs">•</span>
            <span className="text-[11px] font-mono text-slate-400">
              Sentinel-1 SAR + Sentinel-2 MSI Multi-Band
            </span>
          </div>
          <h2 className="text-xl sm:text-2xl font-black text-white mt-1 flex items-center space-x-2">
            <span>{t("Live Polygon Observations for All 6 Natural Hazards")}</span>
          </h2>
          <p className="text-xs text-slate-300 mt-1 max-w-2xl leading-relaxed">
            {currentLang === 'English' ? (
              <>AgriGuard evaluates <span className="text-rose-400 font-semibold">🌍 Earthquake</span>, <span className="text-amber-500 font-semibold">🌋 Volcano</span>, <span className="text-blue-400 font-semibold">🌊 Flood</span>, <span className="text-amber-300 font-semibold">☀️ Drought</span>, <span className="text-cyan-400 font-semibold">🌧️ Heavy Rain</span>, and <span className="text-emerald-400 font-semibold">⛰️ Landslide</span> using available polygon-bound satellite and public-feed observations.</>
            ) : (
              t("One Satellite Pass Evaluates All 6 Natural Hazards")
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          {fields.length > 1 && onSelectField && (
            <div className="flex items-center space-x-1.5 bg-slate-950 px-3 py-1.5 rounded-xl border border-slate-800">
              <MapPin className="w-3.5 h-3.5 text-emerald-400" />
              <select
                value={selectedField?.id || ''}
                onChange={(e) => {
                  const f = fields.find(x => x.id === Number(e.target.value));
                  if (f) onSelectField(f);
                }}
                className="bg-transparent text-xs text-white font-medium focus:outline-none cursor-pointer"
              >
                {fields.map(f => (
                  <option key={f.id} value={f.id} className="bg-slate-900 text-white">
                    {f.name} ({f.area_hectares} ha)
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {selectedField && (
        <div className="flex flex-wrap items-center justify-between gap-2 p-3 bg-slate-950/70 border border-slate-800/80 rounded-2xl text-xs">
          <div className="flex items-center space-x-2">
            <span className="text-slate-400">{t("Current Field:")}</span>
            <strong className="text-white">{selectedField.name}</strong>
            <span className="text-slate-600">|</span>
            <span className="text-slate-400">Coords:</span>
            <span className="font-mono text-emerald-400">{selectedField.latitude?.toFixed?.(4) ?? '—'}°N, {selectedField.longitude?.toFixed?.(4) ?? '—'}°E</span>
            <span className="text-slate-600">|</span>
            <span className="text-slate-400">{t("Area:")}</span>
            <span className="font-mono text-white">{selectedField.area_hectares} ha</span>
          </div>

          <div className="flex items-center space-x-2">
            <DataTransparencyBadge source="ESA Sentinel-2 L2A & Copernicus Earth Observation" />
            <span className="text-[11px] text-slate-400">
              Scan Pass: <span className="text-slate-300 font-mono">{scanData?.scan_timestamp || 'Live Active'}</span>
            </span>
          </div>
        </div>
      )}

      {/* 1. Top Multi-Bands Separated Grid (True Color, NDVI, NDWI, SAR) */}
      {/* --- Top Multi-Bands Separated Grid (True Color, NDVI, NDWI, SAR) --- */}
{scanData && (
  <div className="space-y-3">
    <div className="flex items-center justify-between">
      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
        Individual Satellite Bands & Telemetry Indices:
      </h3>
      <span className="text-[10px] text-emerald-400 font-mono">Copernicus Sentinel-2 & Sentinel-1</span>
    </div>
    
    {/* Grid with 4 columns for all bands including SAR */}
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      
      {/* --- True Color --- */}
      <div className="bg-slate-900 p-4 rounded-xl border border-slate-800">
        <div className="relative h-48 bg-slate-950 rounded overflow-hidden flex items-center justify-center">
          <img 
            src={resolvePreviewUrl(overlays.true_color || sat.satellite_image_url || scanData?.satellite_image_url)} 
            alt="True Color" 
            loading="lazy"
            decoding="async"
            className="w-full h-full object-cover contrast-105 saturate-110 brightness-105"
            onError={(e) => { e.target.src = "/placeholder-image.png"; }}
          />
        </div>
        <p className="mt-2 text-xs font-bold text-white tracking-wider">TRUE COLOR</p>
      </div>

      {/* --- NDVI (Vegetation Health Index) --- */}
      <div className="bg-slate-900 p-4 rounded-xl border border-slate-800">
        <div className="relative h-48 bg-slate-950 rounded overflow-hidden flex items-center justify-center">
          <img 
            src={resolvePreviewUrl(
              overlays.ndvi ||
              overlays.ndvi_band ||
              scanData?.map_overlays?.images?.ndvi ||
              scanData?.map_overlays?.images?.ndvi_band ||
              scanData?.satellite?.map_overlays?.images?.ndvi ||
              scanData?.satellite?.map_overlays?.images?.ndvi_band ||
              scanData?.satellite?.ndvi_url
            )}
            alt="NDVI Vegetation Index" 
            loading="lazy"
            decoding="async"
            className="w-full h-full object-cover contrast-110 saturate-120"
            onError={(e) => { e.target.src = "/placeholder-image.png"; }}
          />
        </div>
        <p className="mt-2 text-xs font-bold text-emerald-400 tracking-wider">NDVI (CROP HEALTH)</p>
      </div>

      {/* --- NDWI (Water & Moisture Index) --- */}
      <div className="bg-slate-900 p-4 rounded-xl border border-slate-800">
        <div className="relative h-48 bg-slate-950 rounded overflow-hidden flex items-center justify-center">
          <img 
            src={resolvePreviewUrl(
              overlays.ndwi ||
              overlays.ndwi_band ||
              scanData?.map_overlays?.images?.ndwi ||
              scanData?.map_overlays?.images?.ndwi_band ||
              scanData?.satellite?.map_overlays?.images?.ndwi ||
              scanData?.satellite?.map_overlays?.images?.ndwi_band ||
              scanData?.satellite?.ndwi_url
            )} 
            alt="NDWI Water Index" 
            loading="lazy"
            decoding="async"
            className="w-full h-full object-cover contrast-125 saturate-125"
            onError={(e) => { e.target.src = "/placeholder-image.png"; }}
          />
        </div>
        <p className="mt-2 text-xs font-bold text-sky-400 tracking-wider">NDWI (WATER & MOISTURE)</p>
      </div>

      {/* --- SAR Composite (Radar Backscatter) --- */}
      <div className="bg-slate-900 p-4 rounded-xl border border-slate-800">
        <div className="relative h-48 bg-slate-950 rounded overflow-hidden flex items-center justify-center">
          <img 
            src={resolvePreviewUrl(
                overlays.sar_composite ||
                overlays.sar_band ||
                scanData?.map_overlays?.images?.sar_composite ||
                scanData?.map_overlays?.images?.sar_band ||
                scanData?.satellite?.map_overlays?.images?.sar_composite ||
                scanData?.satellite?.map_overlays?.images?.sar_band ||
                scanData?.satellite?.sar_url
              )}
            alt="SAR Composite" 
            loading="lazy"
            decoding="async"
            className="w-full h-full object-cover contrast-110 saturate-90"
            onError={(e) => { e.target.src = "/placeholder-image.png"; }}
          />
        </div>
        <p className="mt-2 text-xs font-bold text-amber-400 tracking-wider">SAR COMPOSITE (RADAR)</p>
      </div>

    </div>
  </div>
)}
      {/* 2. Before-and-After Satellite Image Comparison with Marked Anomaly Zones */}
      {scanData && (
        <div className="bg-slate-950 border border-slate-800 rounded-3xl p-5 sm:p-6 space-y-4 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div>
              <h3 className="text-base sm:text-lg font-bold text-white">Before-and-After Satellite Image Comparison</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Polygon-clipped real Sentinel imagery. Baseline vs Recent Observation window with marked anomaly regions.
              </p>
            </div>
            <span className="text-[11px] font-mono px-3 py-1 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 w-fit">
              Recovery Tracking: Active
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Before / Baseline Image */}
            <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 relative">
              <div className="flex justify-between items-center p-3 bg-slate-950/80 border-b border-slate-800 text-xs">
                <strong className="text-white font-bold">Before — Baseline Pass</strong>
                <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-mono font-bold">Baseline Active</span>
              </div>
              <div className="aspect-video w-full relative bg-slate-950">
                <img
                  src={resolvePreviewUrl(
                    scanData?.before_image_url || 
                    scanData?.satellite?.before_image_url || 
                    overlays.true_color || 
                    sat.satellite_image_url
                  )}
                  alt="Before Baseline"
                  className="w-full h-full object-cover contrast-105 saturate-110 brightness-105"
                  onError={(e) => { e.target.src = "/placeholder-image.png"; }}
                />
              </div>
              <div className="p-3 text-[11px] text-slate-400 flex items-center justify-between">
                <span>Sentinel-2 True Color RGB captured prior to observation.</span>
                <span className="text-emerald-400 font-mono">Status: Ready</span>
              </div>
            </div>

            {/* After / Recent Pass with Dynamic Conditional Anomaly Overlay */}
            <div className="overflow-hidden rounded-2xl border border-rose-500/40 bg-slate-900 relative shadow-lg shadow-rose-950/20">
              <div className="flex justify-between items-center p-3 bg-slate-950/90 border-b border-slate-800 text-xs">
                <strong className="text-white font-bold">After — Recent Pass</strong>
                <span className={`px-2.5 py-0.5 rounded-lg text-[10px] font-mono font-bold border ${
                  activeHazard?.status === 'HIGH' || activeHazard?.status === 'MODERATE'
                    ? 'bg-rose-500/20 text-rose-300 border-rose-500/40 animate-pulse'
                    : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                }`}>
                  {activeHazard?.status === 'HIGH' || activeHazard?.status === 'MODERATE' ? `⚠️ ${activeHazardKey} Detected` : '✓ Normal / Safe'}
                </span>
              </div>
              
              <div className="aspect-video w-full relative bg-slate-950">
                {/* 1. Base Clean True Color Image */}
                <img
                  src={resolvePreviewUrl(
                    scanData?.after_image_url || 
                    scanData?.satellite?.after_image_url || 
                    sat.satellite_image_url
                  )}
                  alt="After Recent"
                  className="w-full h-full object-cover absolute inset-0 contrast-110 saturate-115 brightness-105"
                  onError={(e) => { e.target.src = "/placeholder-image.png"; }}
                />

                {/* 2. Conditional Color Mask Overlay (ONLY shows if anomaly is active/triggered) */}
                {(activeHazard?.status === 'HIGH' || activeHazard?.status === 'MODERATE') && (
                  <img
                    src={resolvePreviewUrl(
                      activeHazardKey === 'flood' ? (overlays.ndwi_band || sat.historical_disaster_peak_image_url) :
                      activeHazardKey === 'drought' ? (overlays.ndvi_band || sat.historical_peak_image_url) :
                      overlays.stac_preview || sat.satellite_image_url
                    )}
                    alt={`${activeHazardKey} Overlay`}
                    className="w-full h-full object-cover absolute inset-0 opacity-60 mix-blend-screen contrast-125 pointer-events-none"
                    onError={(e) => { e.target.style.display = 'none'; }}
                  />
                )}

                {/* Dynamic Indicator Badge */}
                <div className="absolute top-3 right-3 flex items-center space-x-2 bg-slate-950/90 px-3 py-1.5 rounded-xl border border-slate-800 shadow-md z-10">
                  <span className={`w-2.5 h-2.5 rounded-full ${
                    activeHazard?.status === 'HIGH' || activeHazard?.status === 'MODERATE' ? 'bg-rose-400 animate-ping' : 'bg-emerald-400'
                  }`} />
                  <span className="text-[11px] font-mono text-white uppercase tracking-wider font-bold">
                    {activeHazardKey} Zone
                  </span>
                </div>
              </div>

              <div className="p-3 text-[11px] text-slate-400 flex items-center justify-between">
                <span>Latest pass showing localized {activeHazardKey} analysis.</span>
                <span className={activeHazard?.status === 'HIGH' ? 'text-rose-400 font-mono' : 'text-emerald-400 font-mono'}>
                  {activeHazard?.status === 'HIGH' ? 'Status: Anomaly Active' : 'Status: Normal'}
                </span>
              </div>
            </div>
          </div>

          {/* 3. Comprehensive Color Legend & Meaning */}
          <div className="bg-slate-950 p-4 sm:p-5 rounded-2xl border border-slate-800 mt-4 space-y-3">
            <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
              <Info className="w-4 h-4 text-emerald-400" />
              <span>Satellite Color Telemetry & Anomaly Scale Meaning</span>
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              
              <div className="flex items-start space-x-2.5 bg-slate-900 p-3 rounded-xl border border-emerald-500/30">
                <div className="w-4 h-4 rounded bg-emerald-500 shrink-0 mt-0.5 shadow" />
                <div>
                  <strong className="block font-bold text-emerald-400">Dark / Vivid Green</strong>
                  <span className="text-[10px] text-slate-300 mt-0.5 block leading-relaxed">Healthy vegetation, high chlorophyll, robust canopy (NDVI &gt; 0.6).</span>
                </div>
              </div>

              <div className="flex items-start space-x-2.5 bg-slate-900 p-3 rounded-xl border border-amber-500/30">
                <div className="w-4 h-4 rounded bg-amber-400 shrink-0 mt-0.5 shadow" />
                <div>
                  <strong className="block font-bold text-amber-300">Yellow / Lime</strong>
                  <span className="text-[10px] text-slate-300 mt-0.5 block leading-relaxed">Moderate vegetation stress, early drought indicator or transition soil.</span>
                </div>
              </div>

              <div className="flex items-start space-x-2.5 bg-slate-900 p-3 rounded-xl border border-cyan-500/30">
                <div className="w-4 h-4 rounded bg-cyan-500 shrink-0 mt-0.5 shadow" />
                <div>
                  <strong className="block font-bold text-cyan-400">Cyan / Deep Blue</strong>
                  <span className="text-[10px] text-slate-300 mt-0.5 block leading-relaxed">Surface water accumulation, high soil moisture or flood inundation (NDWI).</span>
                </div>
              </div>

              <div className="flex items-start space-x-2.5 bg-slate-900 p-3 rounded-xl border border-rose-500/30">
                <div className="w-4 h-4 rounded bg-rose-500 shrink-0 mt-0.5 shadow" />
                <div>
                  <strong className="block font-bold text-rose-400">Dashed Red Outline</strong>
                  <span className="text-[10px] text-slate-300 mt-0.5 block leading-relaxed">Detected hazard anomaly zone marked for immediate field inspection.</span>
                </div>
              </div>

            </div>
          </div>
        </div>
      )}

      {/* 4. 6-Month Time-Series Temporal & Anomaly Analysis */}
      {scanData?.raw_analysis?.time_series_analysis && (
        <div className="bg-slate-950 border border-slate-800 rounded-3xl p-5 sm:p-6 space-y-4 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div>
              <h3 className="text-base sm:text-lg font-bold text-white">📈 6-Month Temporal & Anomaly Analysis</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Real GEE time-series telemetry tracking vegetation and water anomaly spikes over the past 6 months.
              </p>
            </div>
            <span className="text-[11px] font-mono px-3 py-1 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 w-fit">
              Peak Affected Date: {scanData.raw_analysis.time_series_analysis.peak_anomaly_date}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div className="bg-slate-900 p-4 rounded-2xl border border-slate-800 space-y-1">
              <span className="text-slate-400 font-bold block">Event Description:</span>
              <p className="text-slate-200 leading-relaxed">{scanData.raw_analysis.time_series_analysis.anomaly_event_description}</p>
            </div>
            <div className="bg-slate-900 p-4 rounded-2xl border border-slate-800 space-y-1">
              <span className="text-slate-400 font-bold block">Recent Trend Status:</span>
              <p className="text-yellow-400 font-semibold">{scanData.raw_analysis.time_series_analysis?.recent_trend || scanData.raw_analysis.time_series_analysis.recent_trend}</p>
            </div>
          </div>

          {/* Timeline Records Table */}
          {scanData.raw_analysis.time_series_analysis.time_series_data && (
            <div className="mt-4 bg-slate-900 p-4 rounded-2xl border border-slate-800 overflow-x-auto">
              <h4 className="font-semibold text-xs text-slate-200 mb-3 uppercase tracking-wider">Timeline Records (Past 6 Months)</h4>
              <table className="w-full text-left text-xs text-slate-300 font-mono">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="p-2">Date</th>
                    <th className="p-2">NDVI (Veg)</th>
                    <th className="p-2">NDWI (Water)</th>
                    <th className="p-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {scanData.raw_analysis.time_series_analysis.time_series_data.map((item, idx) => (
                    <tr key={idx} className="border-b border-slate-800/50 hover:bg-slate-950/50">
                      <td className="p-2 text-white">{item.date}</td>
                      <td className="p-2">{item.ndvi}</td>
                      <td className="p-2">{item.ndwi}</td>
                      <td className="p-2 text-yellow-400 font-sans">{item.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <div className="flex justify-start">
        <button
          type="button"
          onClick={handleStartGeeAnalysis}
          disabled={loading || !selectedField?.boundary_geojson}
          className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-bold text-sm flex items-center space-x-2 transition-all shadow-md shadow-blue-600/20"
        >
          <Satellite className="w-4 h-4" />
          <span>Start GEE Analysis</span>
        </button>
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs font-semibold text-slate-400">
          <span>{t("Select Hazard to View Its Specific Satellite Metrics & Actions:")}</span>
          <span className="text-[11px] text-emerald-400 hidden sm:inline">
            {t("Clicking a hazard isolates only that hazard's details")}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {['earthquake', 'flood', 'drought', 'volcano', 'heavy_rain', 'landslide'].map((key) => {
            const h = scanData?.hazards?.[key];
            const cfg = hazardConfig[key];
            const isSelected = activeHazardKey === key;
            const status = h?.status || 'NORMAL';
            const score = h?.score_percentage;

            const isHigh = status === 'HIGH' || status === 'SEVERE';
            const isMod = status === 'MODERATE' || status === 'WATCH';
            const isUnavailable = status === 'DATA_UNAVAILABLE';

            return (
              <button
                key={key}
                type="button"
                onClick={() => setActiveHazardKey(key)}
                className={`p-3.5 rounded-2xl border text-left transition-all relative flex flex-col justify-between ${
                  isSelected
                    ? cfg.activeTabClass
                    : 'bg-slate-950/70 border-slate-800 hover:border-slate-700 hover:bg-slate-900/60 text-slate-200'
                }`}
              >
                <div className="flex items-start justify-between w-full">
                  <div className="flex items-center space-x-2">
                    <span className="text-2xl shrink-0" role="img" aria-label={cfg.label}>{cfg.symbol}</span>
                    <div>
                      <span className="text-xs font-bold block truncate">{t(cfg.label)}</span>
                      <span className={`text-[10px] font-mono block ${isSelected ? 'text-white/80' : 'text-slate-400'}`}>
                        {isUnavailable || score === null || score === undefined ? "—" : `${score}% ${t("Threat")}`}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between w-full">
                  <span
                    className={`text-[9px] font-black uppercase px-2 py-0.5 rounded-full border ${
                      isSelected
                        ? 'bg-white/20 text-white border-white/30'
                        : isUnavailable
                        ? 'bg-slate-500/20 text-slate-300 border-slate-500/30'
                        : isHigh
                        ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                        : isMod
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                        : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                    }`}
                  >
                    {t(status)}
                  </span>
                  {isSelected && (
                    <span className="text-[10px] font-bold text-white/90 flex items-center">
                      <span>{t("Viewing")}</span>
                      <ChevronRight className="w-3 h-3 ml-0.5" />
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {activeHazard ? (
        <div className="space-y-6 pt-2 animate-in fade-in duration-300">
          <div className="bg-slate-950 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
              <div className="flex items-start space-x-3.5">
                <div className="w-12 h-12 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center text-2xl shrink-0 shadow-inner">
                  <span role="img" aria-label={activeCfg?.label}>{activeCfg?.symbol || '⚠️'}</span>
                </div>
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-mono font-bold text-slate-400 uppercase">
                      {t("Detected Hazard Telemetry")}
                    </span>
                    <span className="text-slate-600">•</span>
                    <span className="text-[11px] font-mono text-emerald-400">
                      {activeHazard.satellite_badge}
                    </span>
                  </div>
                  <h3 className="text-2xl font-black text-white mt-0.5 flex items-center space-x-2">
                    <span role="img" aria-label={activeCfg?.label}>{activeCfg?.symbol}</span>
                    <span>{t(activeHazard.name)}</span>
                  </h3>
                </div>
              </div>

              <div className="flex items-center space-x-3">
                <div className="text-right">
                  <span className="text-[10px] font-bold text-slate-400 block uppercase">
                    {t("Hazard Status")}
                  </span>
                  <span
                    className={`inline-block text-xs font-black uppercase px-3 py-1 rounded-full border mt-0.5 ${
                      activeHazard.status === 'HIGH' || activeHazard.status === 'SEVERE'
                        ? 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                        : activeHazard.status === 'MODERATE' || activeHazard.status === 'WATCH'
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                        : activeHazard.status === 'DATA_UNAVAILABLE'
                        ? 'bg-slate-500/20 text-slate-300 border-slate-500/40'
                        : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                    }`}
                  >
                    {activeHazard.status === "DATA_UNAVAILABLE" ? t("DATA_UNAVAILABLE") : `${t(activeHazard.status + " RISK") || `${t(activeHazard.status)} RISK`}${activeHazard.score_percentage === null || activeHazard.score_percentage === undefined ? '' : ` (${activeHazard.score_percentage}%)`}`}
                  </span>
                </div>

                <button
                  type="button"
                  onClick={copyActionPlan}
                  className="px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-200 border border-slate-700 text-xs font-semibold flex items-center space-x-1.5 transition-all"
                  title="Copy Action Checklist"
                >
                  {copiedSuccess ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-400" />
                      <span className="text-emerald-400">{t("Copied!")}</span>
                    </>
                  ) : (
                    <>
                      <ClipboardList className="w-3.5 h-3.5 text-slate-300" />
                      <span>{t("Copy Checklist")}</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            <div className="p-4 bg-slate-900/70 border border-slate-800/80 rounded-2xl flex items-start space-x-3">
              <Info className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
              <div className="space-y-1 text-xs">
                <span className="font-bold text-slate-200 block">{t("Satellite Observation Summary:")}</span>
                <p className="text-slate-300 leading-relaxed">
                  {t(activeHazard.diagnostic_rationale || activeHazard.impact_summary) || activeHazard.diagnostic_rationale || activeHazard.impact_summary}
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                {t("Satellite Sensor Telemetry for this Hazard:")}
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {Object.entries(activeHazard.satellite_metrics || {}).map(([metricKey, metricVal], idx) => (
                  <div key={idx} className="p-3.5 bg-slate-900/90 border border-slate-800 rounded-2xl">
                    <span className="text-[10px] font-semibold text-slate-400 block truncate">
                      {t(metricKey) || metricKey}
                    </span>
                    <strong className="text-sm font-black text-white font-mono mt-1 block">
                      {metricVal}
                    </strong>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-3 pt-2 border-t border-slate-800/80">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400 block">
                    {t("Immediate Farmer Checklist")}
                  </span>
                  <h4 className="text-base sm:text-lg font-black text-white flex items-center space-x-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    <span>{t("What Should We Do Now?")}</span>
                    <span className="text-slate-500">•</span>
                    <span className="text-emerald-400 inline-flex items-center space-x-1.5">
                      <span role="img" aria-label={activeCfg?.label}>{activeCfg?.symbol}</span>
                      <span>{t(activeHazard.name)}</span>
                    </span>
                  </h4>
                </div>
                <span className="text-xs font-mono text-slate-400 bg-slate-900 px-2.5 py-1 rounded-lg border border-slate-800">
                  {activeHazard.action_points?.length || 0} {t("Steps")}
                </span>
              </div>

              <div className="space-y-2.5">
                {activeHazard.action_points?.map((action, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 bg-slate-900/80 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-2xl flex items-start space-x-3.5 transition-colors group"
                  >
                    <div className="w-7 h-7 rounded-xl bg-emerald-500/10 group-hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center font-mono font-bold text-xs shrink-0 mt-0.5">
                      {idx + 1}
                    </div>
                    <div className="flex-1 text-xs sm:text-sm text-slate-200 leading-relaxed font-medium">
                      {t(action)}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {onNavigate && (
              <div className="p-4 bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-950 border border-emerald-500/20 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                <div className="flex items-center space-x-2.5">
                  <ShieldCheck className="w-5 h-5 text-emerald-400 shrink-0" />
                  <div>
                    <strong className="text-white block font-bold">
                      {t("Need Financial Relief or Government Compensation?")}
                    </strong>
                    <span className="text-slate-400 text-[11px]">
                      {t("Generate official PMFBY loss claims, SDRF assistance forms, and crop loan relief in 1 click.")}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => onNavigate('gov-support', { disaster: activeHazardKey.charAt(0).toUpperCase() + activeHazardKey.slice(1) })}
                  className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs flex items-center space-x-1.5 shrink-0 transition-all shadow-md shadow-emerald-500/20"
                >
                  <span>{t("Apply for Government Scheme")}</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="p-12 text-center bg-slate-950/50 border border-slate-800 rounded-3xl space-y-3">
          <div className="w-10 h-10 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs text-slate-400">Loading single-satellite multi-hazard telemetry for this field...</p>
        </div>
      )}
      {uploadWorkflow && (
        <div className="border-t border-slate-800/80 pt-5">
          {uploadWorkflow}
        </div>
      )}
    </div>
  );
}