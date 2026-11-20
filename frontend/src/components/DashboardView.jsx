import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import AnalysisReportView from './AnalysisReportView';
import MultiHazardMap from './MultiHazardMap';
import DisasterDamageReportModal from './DisasterDamageReportModal';
import SingleSatelliteMultiHazardPanel from './SingleSatelliteMultiHazardPanel';
import { useLanguage } from '../context/LanguageContext';
import {
  LayoutDashboard,
  MapPin,
  Satellite,
  Droplets,
  Sprout,
  Activity,
  Calendar,
  ArrowRight,
  TrendingUp,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  Plus,
  Sparkles,
  Image as ImageIcon,
  Flame,
  CloudRain,
  Sun,
  Mountain,
  Building,
  CheckCircle2,
  Sliders,
  RotateCcw,
  FileText,
  ChevronRight
} from 'lucide-react';

function toSatelliteDisplayAnalysis(live) {
  const satellite = live?.satellite || {};
  const imageryRetrieved = Boolean(satellite.satellite_image_url);
  const analysisStatus = satellite.status === 'SUCCESS' ? 'SUCCESS' : 'DATA_UNAVAILABLE';
  return {
    analysis_status: analysisStatus,
    status_code: analysisStatus,
    status_message: satellite.message || live?.telemetry?.landslide?.message || null,
    satellite_data_available: analysisStatus === 'SUCCESS',
    imagery_retrieved: imageryRetrieved,
    satellite_image_url: satellite.satellite_image_url || null,
    flood_percentage: live?.telemetry?.flood?.flood_percentage,
    flood_status: live?.anomaly_triggers?.flood?.triggered === true
      ? 'Flood Detected'
      : live?.anomaly_triggers?.flood?.triggered === false
        ? 'No Threshold Exceeded'
        : 'Data Unavailable',
    ndvi: satellite.ndvi_mean,
    ndwi: satellite.ndwi_mean,
    satellite_metadata: {
      collection: satellite.provider || 'Copernicus Sentinel via STAC',
      datetime: live?.analyzed_at,
      window: satellite.window,
      location: live?.location
    },
    live_analysis: live
  };
}

const FULL_ANALYSIS_STORAGE_KEY = 'agriguard_full_analysis';

function readCachedFullAnalysis(fieldId = null) {
  try {
    const stored = JSON.parse(localStorage.getItem(FULL_ANALYSIS_STORAGE_KEY) || 'null');
    if (!stored?.result || !stored.field_id) return null;
    if (fieldId != null && String(stored.field_id) !== String(fieldId)) return null;
    return stored;
  } catch (storageError) {
    console.warn('Could not restore cached dashboard analysis:', storageError);
    return null;
  }
}

function cacheFieldAnalysis(fieldId, analysis) {
  if (!fieldId || !analysis || typeof analysis !== 'object') return;
  try {
    const existing = readCachedFullAnalysis(fieldId);
    const previous = existing?.result || {};
    const incoming = analysis.analysis_payload && typeof analysis.analysis_payload === 'object'
      ? analysis.analysis_payload
      : analysis;
    const result = { ...previous, ...incoming };
    for (const key of ['recommended_crops', 'crops_to_avoid']) {
      if (!incoming[key]?.length && previous[key]?.length) {
        result[key] = previous[key];
      }
    }
    if (!incoming.nutrients && previous.nutrients) result.nutrients = previous.nutrients;
    if (!incoming.soil_context && previous.soil_context) result.soil_context = previous.soil_context;
    if (incoming.telemetry || incoming.anomaly_triggers) {
      result.live_polygon_analysis = incoming;
    } else if (previous.live_polygon_analysis) {
      result.live_polygon_analysis = previous.live_polygon_analysis;
    }
    localStorage.setItem(FULL_ANALYSIS_STORAGE_KEY, JSON.stringify({
      field_id: String(fieldId),
      result
    }));
  } catch (storageError) {
    console.warn('Could not cache dashboard analysis:', storageError);
  }
}

function getCachedLiveAnalysis(cached) {
  const result = cached?.result;
  return result?.live_polygon_analysis || (
    result?.telemetry || result?.anomaly_triggers ? result : null
  );
}

function hasSoilTelemetry(analysis) {
  if (!analysis || analysis.soil_data_available === false) return false;
  const soil = analysis.soil_context || {};
  const values = [
    analysis.nutrients?.ph?.value,
    analysis.nutrients?.nitrogen?.value,
    analysis.nutrients?.moisture?.value,
    analysis.soil_ph,
    analysis.soil_moisture,
    analysis.nitrogen,
    soil.soil_moisture,
    soil.soil_ph,
    soil.nitrogen,
    soil.phosphorus,
    soil.potassium,
    soil.organic_matter,
    analysis.telemetry?.flood?.soil_moisture_m3_m3,
    analysis.telemetry?.flood?.soil_moisture_pct,
    analysis.telemetry?.drought?.soil_moisture_m3_m3
  ];
  return values.some((value) => typeof value === 'number' && Number.isFinite(value));
}

export default function DashboardView({ onNavigate }) {
  const { t } = useLanguage();
  const [summary, setSummary] = useState(null);
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [disasters, setDisasters] = useState([]);
  const [loading, setLoading] = useState(() => {
    const cached = readCachedFullAnalysis();
    const selectedId = sessionStorage.getItem('agriguard_selected_field_id');
    return !(cached && (!selectedId || String(cached.field_id) === selectedId));
  });
  const [error, setError] = useState(null);
  const [viewingAnalysis, setViewingAnalysis] = useState(null);

  // Disaster Analysis State
  const [runningAnalysis, setRunningAnalysis] = useState(false);
  const [impactReport, setImpactReport] = useState(null);

  // Simulation / Demo Mode State

  // Printable Damage Report Modal
  const [damageReportModalData, setDamageReportModalData] = useState(null);

  // Field-Level Satellite Analysis State
  const [fieldLatestAnalysis, setFieldLatestAnalysis] = useState(null);
  const [livePolygonAnalysis, setLivePolygonAnalysis] = useState(() => {
    const cached = readCachedFullAnalysis();
    const selectedId = sessionStorage.getItem('agriguard_selected_field_id');
    return cached && (!selectedId || String(cached.field_id) === selectedId)
      ? getCachedLiveAnalysis(cached)
      : null;
  });
  const polygonAnalysisRequestRef = useRef(0);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      const [sumRes, fldsRes] = await Promise.all([
        api.getDashboardSummary(),
        api.getFields()
      ]);
      setSummary(sumRes);
      setFields(fldsRes || []);

      const cachedAnalysis = readCachedFullAnalysis();
      const savedFieldId = sessionStorage.getItem('agriguard_selected_field_id') || cachedAnalysis?.field_id;
      const activeF = fldsRes && fldsRes.length > 0
        ? fldsRes.find((field) => String(field.id) === String(savedFieldId)) || fldsRes[0]
        : null;
      setSelectedField(activeF);

      if (activeF) {
        sessionStorage.setItem('agriguard_selected_field_id', String(activeF.id));
        const fieldCache = readCachedFullAnalysis(activeF.id);
        setLivePolygonAnalysis(getCachedLiveAnalysis(fieldCache));
        await loadFieldTelemetry(activeF.id, activeF);
      } else {
        setLivePolygonAnalysis(null);
        setDisasters([]);
      }
    } catch (err) {
      setError(err.message || "Failed to load dashboard telemetry");
    } finally {
      setLoading(false);
    }
  };

  const loadFieldTelemetry = async (fieldId, field = fields.find((item) => item.id === fieldId)) => {
    const requestId = ++polygonAnalysisRequestRef.current;
    let liveAnalysisCompleted = false;
    if (field?.boundary_geojson) {
      try {
        const geometry = typeof field.boundary_geojson === 'string'
          ? JSON.parse(field.boundary_geojson)
          : field.boundary_geojson;
        api.analyzeDrawnPolygon(geometry)
          .then(async (analysis) => {
            if (requestId !== polygonAnalysisRequestRef.current) return;
            await api.createFieldAnalysis(fieldId, analysis);
            if (requestId !== polygonAnalysisRequestRef.current) return;
            cacheFieldAnalysis(fieldId, analysis);
            liveAnalysisCompleted = true;
            setLivePolygonAnalysis(analysis);
            setFieldLatestAnalysis(toSatelliteDisplayAnalysis(analysis));
            setDisasters(analysis.earthquakes?.events_within_radius || []);
          })
          .catch((err) => {
            if (requestId === polygonAnalysisRequestRef.current) {
              setLivePolygonAnalysis(getCachedLiveAnalysis(readCachedFullAnalysis(fieldId)) || {
                status: 'UNAVAILABLE',
                error: err.message || 'Polygon analysis failed'
              });
            }
          });
      } catch (err) {
        if (requestId === polygonAnalysisRequestRef.current) {
          setLivePolygonAnalysis(getCachedLiveAnalysis(readCachedFullAnalysis(fieldId)) || {
            status: 'UNAVAILABLE',
            error: err.message || 'Saved polygon is invalid'
          });
        }
      }
    } else {
      if (!readCachedFullAnalysis(fieldId)) setLivePolygonAnalysis(null);
      setDisasters([]);
    }
    try {
      try {
        const latest = await api.getFieldLatestAnalysis(fieldId);
        if (requestId === polygonAnalysisRequestRef.current && !liveAnalysisCompleted) {
          setFieldLatestAnalysis(latest);
          if (latest) cacheFieldAnalysis(fieldId, latest);
        }
      } catch {
        setFieldLatestAnalysis({
          status_code: 'MISSING_ANALYSIS',
          analysis_status: 'MISSING_ANALYSIS',
          status_message: 'No satellite analysis has been recorded for this field yet.'
        });
      }
    } catch (e) {
      console.warn("Field telemetry load warning:", e);
    }
  };

  const handleSelectField = (f) => {
    if (!f) return;
    setSelectedField(f);
    sessionStorage.setItem('agriguard_selected_field_id', String(f.id));
    setLivePolygonAnalysis(getCachedLiveAnalysis(readCachedFullAnalysis(f.id)));
    setImpactReport(null);
    loadFieldTelemetry(f.id, f);
  };


  const handleRunDisasterAnalysis = async () => {
    if (!selectedField) {
      onNavigate('fields');
      return;
    }
    if (!selectedField.boundary_geojson) {
      alert("A saved polygon boundary is required for polygon-specific hazard analysis.");
      return;
    }
    const requestId = ++polygonAnalysisRequestRef.current;
    setRunningAnalysis(true);
    try {
      const geometry = typeof selectedField.boundary_geojson === 'string'
        ? JSON.parse(selectedField.boundary_geojson)
        : selectedField.boundary_geojson;
      const analysis = await api.analyzeDrawnPolygon(geometry);
      if (selectedField?.id) {
        await api.createFieldAnalysis(selectedField.id, analysis);
      }
      if (requestId !== polygonAnalysisRequestRef.current) return;
      cacheFieldAnalysis(selectedField.id, analysis);
      setLivePolygonAnalysis(analysis);
      setDisasters(analysis.earthquakes?.events_within_radius || []);
      setFieldLatestAnalysis(toSatelliteDisplayAnalysis(analysis));
      setImpactReport(null);
    } catch (err) {
      alert("Polygon hazard analysis failed: " + err.message);
    } finally {
      setRunningAnalysis(false);
    }
  };

  const handleOpenDamageReport = async () => {
    if (!selectedField) return;
    try {
      const report = await api.getDamageReport(selectedField.id, impactReport?.disaster_type || "Flood");
      setDamageReportModalData(report);
    } catch (err) {
      alert("Could not load damage report: " + err.message);
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-16 text-center text-slate-400 text-sm">
        <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <p>Initializing AgriGuard Multi-Hazard Early Warning Telemetry...</p>
      </div>
    );
  }

  if (viewingAnalysis) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8 space-y-4">
        <button
          onClick={() => setViewingAnalysis(null)}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold transition-colors flex items-center space-x-2"
        >
          <span>← Back to Dashboard Overview</span>
        </button>
        <AnalysisReportView
          analysis={viewingAnalysis}
          onClose={() => setViewingAnalysis(null)}
          fieldName={selectedField?.name || summary?.latest_field?.name || "Field"}
        />
      </div>
    );
  }

  const eqEvent = livePolygonAnalysis?.earthquakes?.events_within_radius?.[0];
  const liveFlood = livePolygonAnalysis?.telemetry?.flood;
  const liveCrop = livePolygonAnalysis?.telemetry?.crop_health;
  const liveDrought = livePolygonAnalysis?.telemetry?.drought;
  const liveVolcano = livePolygonAnalysis?.telemetry?.volcano;
  const liveLandslide = livePolygonAnalysis?.telemetry?.landslide;
  const floodTrigger = livePolygonAnalysis?.anomaly_triggers?.flood;
  const rainTrigger = livePolygonAnalysis?.anomaly_triggers?.heavy_rain_forecast;
  const earthquakeTrigger = livePolygonAnalysis?.anomaly_triggers?.earthquake;
  const droughtTrigger = livePolygonAnalysis?.anomaly_triggers?.drought;
  const volcanoTrigger = livePolygonAnalysis?.anomaly_triggers?.volcano;
  const displayedFloodScore = liveFlood?.flood_percentage;
  const cachedFieldAnalysis = selectedField
    ? readCachedFullAnalysis(selectedField.id)?.result
    : null;
  const soilTelemetryAvailable = livePolygonAnalysis?.soil_data_available !== false &&
    (hasSoilTelemetry(livePolygonAnalysis) || hasSoilTelemetry(cachedFieldAnalysis));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-10">
      {/* Platform Title, Tagline & Demo Controls */}
      <div className="bg-gradient-to-r from-emerald-950/70 via-slate-900 to-slate-900 border border-emerald-500/30 rounded-3xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <span className="text-xs font-black tracking-widest text-emerald-400 uppercase block mb-1">
              Detect • Assess • Alert • Assist • Recover
            </span>
            <h1 className="text-3xl sm:text-4xl font-black text-white tracking-tight">
              Agri<span className="text-emerald-400">Guard</span> Multi-Hazard AI Platform
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 leading-relaxed">
              AI-powered multi-hazard agricultural early warning, damage assessment, government assistance & disaster recovery intelligence.
            </p>
          </div>

          {/* Quick Action & Simulation Buttons */}
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => onNavigate('fields')}
              className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-lg shadow-blue-500/25 flex items-center space-x-2 transition-all"
            >
              <Satellite className="w-4 h-4" />
              <span>🛰️ Satellite Multi-Hazard</span>
            </button>
            <button
              onClick={() => onNavigate('fields')}
              className="px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs shadow-lg shadow-emerald-500/25 flex items-center space-x-2 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>Select Field</span>
            </button>
            <button
              onClick={() => onNavigate('gov-support')}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-emerald-400 border border-slate-700 font-bold text-xs flex items-center space-x-2 transition-all"
            >
              <Building className="w-4 h-4" />
              <span>Gov Schemes</span>
            </button>
          </div>
        </div>

      </div>

      {/* 🚨 AGRIGUARD LIVE RISK CENTER */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-rose-400 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
              <span>{t("Real-Time Environmental Monitoring")}</span>
            </span>
            <h2 className="text-xl font-black text-white mt-0.5">
              {t("🚨 AGRIGUARD LIVE RISK CENTER")}
            </h2>
          </div>
          <div className="flex items-center space-x-3 text-xs text-slate-400 font-mono">
            <span>Location: <strong className="text-slate-200">{selectedField?.location_name || selectedField?.name || "Location unavailable"}</strong></span>
            <span>•</span>
            <span className="text-emerald-400 font-bold">
              ● {livePolygonAnalysis?.status === 'success' ? 'POLYGON TELEMETRY LIVE' : 'POLYGON TELEMETRY UNAVAILABLE'}
            </span>
          </div>
        </div>

        {livePolygonAnalysis && !soilTelemetryAvailable && (
          <div className="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
            Soil data is unavailable for this location. Select an adjacent agricultural field to retrieve soil telemetry; no soil metrics or crop scores are inferred.
          </div>
        )}

        {/* Hazard Cards Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
          {/* 1. Flood Card */}
          <div onClick={() => onNavigate('flood-map')} className="cursor-pointer bg-slate-900/90 border border-slate-800 hover:border-blue-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Droplets className="w-4 h-4 text-blue-400" />
                <span>🌊 {t("Flood")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">Copernicus</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30 inline-block font-mono">
                {floodTrigger?.triggered === true
                  ? t("HIGH RISK")
                  : floodTrigger?.triggered === false
                    ? t("BELOW THRESHOLD")
                    : t("DATA_UNAVAILABLE")}
              </span>
              <span className="text-2xl font-black text-white font-mono block mt-1">
                {typeof liveFlood?.flood_percentage === 'number' ? `${liveFlood.flood_percentage}%` : "—"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {typeof livePolygonAnalysis?.satellite?.land_analysis?.flood_model?.inundated_percentage === 'number'
                  ? `${livePolygonAnalysis.satellite.land_analysis.flood_model.inundated_percentage}% modelled inundation`
                  : "Modelled area unavailable"}
              </span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block">
              {livePolygonAnalysis?.analyzed_at
                ? `Updated: ${new Date(livePolygonAnalysis.analyzed_at).toLocaleString()}`
                : "Updated: unavailable"}
            </span>
          </div>

          {/* 2. Earthquake Card */}
          <div onClick={() => onNavigate('earthquake-map')} className="cursor-pointer bg-slate-900/90 border border-slate-800 hover:border-rose-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Activity className="w-4 h-4 text-rose-400" />
                <span>🌎 {t("Earthquake")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">USGS</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30 inline-block font-mono">
                {earthquakeTrigger?.status !== 'LIVE'
                  ? t("DATA_UNAVAILABLE")
                  : earthquakeTrigger.triggered
                    ? t("HIGH RISK")
                    : t("NO ALERT")}
              </span>
              <span className="text-2xl font-black text-white font-mono block mt-1">
                {typeof eqEvent?.magnitude === 'number'
                  ? `M ${eqEvent.magnitude.toFixed(1)}${eqEvent.magnitude_type ? ` (${eqEvent.magnitude_type})` : ''}`
                  : "—"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {typeof eqEvent?.distance_km === 'number' ? `${eqEvent.distance_km.toFixed(1)} km from polygon centroid` : earthquakeTrigger?.status === 'LIVE' ? "No nearby event" : "Feed unavailable"}
              </span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block truncate">
              {eqEvent?.timestamp || (earthquakeTrigger?.status === 'LIVE' ? "No nearby event" : "Feed unavailable")}
            </span>
          </div>

          {/* 3. Volcano Card */}
          <div onClick={() => onNavigate('volcano-map')} className="cursor-pointer bg-slate-900/90 border border-slate-800 hover:border-amber-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Flame className="w-4 h-4 text-amber-400" />
                <span>🌋 {t("Volcano")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">NASA EONET</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 inline-block font-mono">
                {volcanoTrigger?.status === 'LIVE_EVENT'
                  ? "ACTIVE EVENT"
                  : volcanoTrigger?.status === 'NO_ACTIVE_EVENT'
                    ? "NO ACTIVE EVENT"
                    : t("DATA_UNAVAILABLE")}
              </span>
              <span className="text-base font-black text-white block mt-1 truncate">
                {liveVolcano?.events?.[0]?.title || "No active volcanic event"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">Active event feed; not an eruption forecast</span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block truncate">
              {liveVolcano?.source || "NASA EONET unavailable"}
            </span>
          </div>

          {/* 4. Rainfall Card */}
          <div onClick={() => onNavigate('rainfall-map')} className="cursor-pointer bg-slate-900/90 border border-slate-800 hover:border-cyan-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <CloudRain className="w-4 h-4 text-cyan-400" />
                <span>🌧️ {t("Heavy Rain")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">Open-Meteo</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30 inline-block font-mono">
                {rainTrigger?.triggered === true
                  ? "HEAVY RAIN FORECAST"
                  : rainTrigger?.triggered === false
                    ? "BELOW THRESHOLD"
                    : "DATA_UNAVAILABLE"}
              </span>
              <span className="text-2xl font-black text-white font-mono block mt-1">
                {typeof rainTrigger?.forecast_24h_mm === 'number'
                  ? `${rainTrigger.forecast_24h_mm} mm`
                  : "—"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {typeof rainTrigger?.forecast_24h_mm === 'number'
                  ? `24-hour forecast: ${rainTrigger.forecast_24h_mm} mm`
                  : "24-hour rainfall forecast unavailable"}
              </span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block">
              {typeof liveDrought?.soil_moisture_pct === 'number'
                ? `Open-Meteo soil moisture: ${liveDrought.soil_moisture_pct}%`
                : "Open-Meteo soil moisture unavailable"}
            </span>
          </div>

          {/* 5. Crop Risk Card */}
          <div className="bg-slate-900/90 border border-slate-800 hover:border-emerald-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Sprout className="w-4 h-4 text-emerald-400" />
                <span>🌾 {t("Crop Risk") || "Crop Risk"}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">Sentinel-2</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30 inline-block font-mono">
                {liveCrop?.ndvi_mean == null
                  ? t("DATA_UNAVAILABLE")
                  : liveCrop.ndvi_mean < 0.25
                    ? t("LOW VEGETATION INDEX")
                    : t("SCREENING AVAILABLE")}
              </span>
              <span className="text-2xl font-black text-rose-400 font-mono block mt-1">
                {typeof liveCrop?.ndvi_mean === 'number'
                  ? `NDVI ${liveCrop.ndvi_mean.toFixed(2)}`
                  : "—"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">Vegetation-index screen only</span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block">
              No recovery estimate
            </span>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 hover:border-amber-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Sun className="w-4 h-4 text-amber-400" />
                <span>☀️ {t("Drought")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">Sentinel-2 / Open-Meteo</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30 inline-block font-mono">
                {droughtTrigger?.status === 'DATA_UNAVAILABLE' || droughtTrigger?.triggered == null
                  ? t("DATA_UNAVAILABLE")
                  : droughtTrigger.triggered
                    ? "DROUGHT STRESS SCREEN"
                    : "BELOW SCREENING THRESHOLDS"}
              </span>
              <span className="text-2xl font-black text-white font-mono block mt-1">
                {typeof liveDrought?.ndvi_mean === 'number'
                  ? `NDVI ${liveDrought.ndvi_mean.toFixed(2)}`
                  : "—"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {typeof liveDrought?.soil_moisture_pct === 'number'
                  ? `Open-Meteo soil moisture ${liveDrought.soil_moisture_pct}%`
                  : "Polygon soil moisture unavailable"}
              </span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block">
              {liveDrought?.diagnostic_rationale || "Sentinel-2 NDVI and Open-Meteo moisture unavailable"}
            </span>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 hover:border-emerald-500/40 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                <Mountain className="w-4 h-4 text-emerald-400" />
                <span>⛰️ {t("Landslide")}</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">Live event feed</span>
            </div>
            <div>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-300 border border-slate-500/30 inline-block font-mono">
                {liveLandslide?.status === 'LIVE_EVENT'
                  ? "ACTIVE EVENT"
                  : liveLandslide?.status === 'NO_ACTIVE_EVENT'
                    ? "NO ACTIVE EVENT"
                    : t("DATA_UNAVAILABLE")}
              </span>
              <span className="text-base font-black text-white block mt-1 truncate">
                {liveLandslide?.events?.[0]?.title || "No active landslide event"}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {liveLandslide?.diagnostic_rationale || "NASA EONET unavailable"}
              </span>
            </div>
            <span className="text-[10px] text-slate-500 pt-2 border-t border-slate-800/80 block">
              No event is inferred from terrain or vegetation alone.
            </span>
          </div>
        </div>
      </div>

      {/* 🚨 DEDICATED DISASTER MANAGEMENT MAP MODULES (EARTHQUAKE • FLOOD • VOLCANO • LANDSLIDE) */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-rose-400">
              Independent Disaster GIS Modules
            </span>
            <h2 className="text-2xl font-black text-white mt-0.5 flex items-center space-x-2">
              <ShieldAlert className="w-6 h-6 text-rose-500" />
              <span>{t("Disaster Management Dashboard")}</span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              {t("Dedicated interactive maps for each major disaster category with specialized layers, risk zones & telemetry.")}
            </p>
          </div>
          <button
            onClick={() => onNavigate('disasters')}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold transition-colors self-start md:self-auto flex items-center space-x-1"
          >
            <span>{t("Open Full Disaster Hub")} →</span>
          </button>
        </div>

        {/* 4 Disaster Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Card 1: 🌍 Earthquake */}
          <div className="bg-slate-950/80 border border-slate-800 hover:border-amber-500/50 rounded-2xl p-5 flex flex-col justify-between space-y-4 transition-all group">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-2xl">🌍</span>
                <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/30">
                  {earthquakeTrigger?.status === 'LIVE'
                    ? t(earthquakeTrigger.triggered ? "HIGH RISK" : "NO ALERT")
                    : t("DATA_UNAVAILABLE")}
                </span>
              </div>
              <strong className="text-base font-bold text-white block group-hover:text-amber-400 transition-colors">
                {t("Earthquake Detection")}
              </strong>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Current USGS events near this field polygon centroid; measured displacement is not included in the feed.
              </p>
            </div>
            <button
              onClick={() => onNavigate('earthquake-map')}
              className="w-full py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-black text-xs shadow-md transition-all flex items-center justify-center space-x-1"
            >
              <span>{t("Open Earthquake Map")}</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Card 2: 🌊 Flood */}
          <div className="bg-slate-950/80 border border-slate-800 hover:border-blue-500/50 rounded-2xl p-5 flex flex-col justify-between space-y-4 transition-all group">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-2xl">🌊</span>
                <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/30">
                  {floodTrigger?.triggered == null
                    ? t("DATA_UNAVAILABLE")
                    : t(floodTrigger.triggered ? "HIGH RISK" : "BELOW THRESHOLD")}
                </span>
              </div>
              <strong className="text-base font-bold text-white block group-hover:text-blue-400 transition-colors">
                {t("Flood Detection")}
              </strong>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Polygon-clipped Sentinel-1 VV/VH flood-model output when imagery and model weights are available.
              </p>
            </div>
            <button
              onClick={() => onNavigate('flood-map')}
              className="w-full py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs shadow-md transition-all flex items-center justify-center space-x-1"
            >
              <span>{t("Open Flood Map")}</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Card 3: 🌋 Volcano */}
          <div className="bg-slate-950/80 border border-slate-800 hover:border-rose-500/50 rounded-2xl p-5 flex flex-col justify-between space-y-4 transition-all group">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-2xl">🌋</span>
                <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/30">
                  {volcanoTrigger?.status === 'LIVE_EVENT'
                    ? "ACTIVE EVENT"
                    : volcanoTrigger?.status === 'NO_ACTIVE_EVENT'
                      ? "NO ACTIVE EVENT"
                      : t("DATA_UNAVAILABLE")}
                </span>
              </div>
              <strong className="text-base font-bold text-white block group-hover:text-rose-400 transition-colors">
                {t("Volcano Detection")}
              </strong>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Active volcanic events from NASA EONET; this feed is not an eruption forecast.
              </p>
            </div>
            <button
              onClick={() => onNavigate('volcano-map')}
              className="w-full py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black text-xs shadow-md transition-all flex items-center justify-center space-x-1"
            >
              <span>{t("Open Volcano Map")}</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Card 4: ⛰️ Landslide */}
          <div className="bg-slate-950/80 border border-slate-800 hover:border-emerald-500/50 rounded-2xl p-5 flex flex-col justify-between space-y-4 transition-all group">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-2xl">⛰️</span>
                <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                  {liveLandslide?.status === 'LIVE_EVENT'
                    ? "ACTIVE EVENT"
                    : liveLandslide?.status === 'NO_ACTIVE_EVENT'
                      ? "NO ACTIVE EVENT"
                      : t("DATA_UNAVAILABLE")}
                </span>
              </div>
              <strong className="text-base font-bold text-white block group-hover:text-emerald-400 transition-colors">
                {t("Landslide Detection")}
              </strong>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                {liveLandslide?.events?.[0]?.title ||
                  liveLandslide?.diagnostic_rationale ||
                  "NASA EONET landslide events are unavailable."}
              </p>
            </div>
            <button
              onClick={() => onNavigate('landslide-map')}
              className="w-full py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs shadow-md transition-all flex items-center justify-center space-x-1"
            >
              <span>{t("Open Landslide Map")}</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* 🗺️ LIVE MULTI-HAZARD MAP SECTION */}
      <MultiHazardMap
        fields={fields}
        events={disasters}
        onSelectField={handleSelectField}
      />

      {/* 🛰️ SINGLE-SATELLITE MULTI-HAZARD DETECTOR & ACTION ENGINE */}
      {selectedField && (
        <SingleSatelliteMultiHazardPanel
          selectedField={selectedField}
          fields={fields}
          onSelectField={handleSelectField}
          onNavigate={onNavigate}
        />
      )}

      {/* 🌾 MY FIELD – MULTI-HAZARD RISK PROFILE & IMPACT REPORT */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              Parcel Risk Telemetry
            </span>
            <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
              <MapPin className="w-5 h-5 text-emerald-400" />
              <span>FIELD RISK PROFILE: {selectedField?.name || "Registered Farm Field"}</span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Location: <strong>{selectedField?.location_name || selectedField?.name || "Location unavailable"}</strong> • Area: <strong>{selectedField?.area_hectares ?? "—"} ha</strong>
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handleRunDisasterAnalysis}
              disabled={runningAnalysis}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-bold text-xs shadow-lg shadow-emerald-500/25 flex items-center space-x-2 transition-all"
            >
              <Sparkles className="w-4 h-4" />
              <span>{runningAnalysis ? "Analyzing Telemetry..." : "[ RUN DISASTER ANALYSIS ]"}</span>
            </button>
          </div>
        </div>

        {/* Hazard Exposure Progress Bars */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-3 bg-slate-950/60 p-5 rounded-2xl border border-slate-800">
            <div>
              <div className="flex justify-between text-xs font-bold mb-1">
                <span className="text-slate-300">Flood Inundation Risk</span>
                <span className="font-mono text-blue-400">
                  {typeof displayedFloodScore === 'number' ? `${displayedFloodScore}%` : "—"}
                </span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-blue-500 h-full rounded-full" style={{ width: `${typeof displayedFloodScore === 'number' ? displayedFloodScore : 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-bold mb-1">
                <span className="text-slate-300">Nearest epicenter from centroid</span>
                <span className="font-mono text-rose-400">
                  {typeof eqEvent?.distance_km === 'number' ? `${eqEvent.distance_km.toFixed(1)} km` : "Unavailable"}
                </span>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-bold mb-1">
                <span className="text-slate-300">NASA EONET volcano event</span>
                <span className="font-mono text-amber-400">—</span>
              </div>
              <span className="font-mono text-amber-400">
                {liveVolcano?.events?.[0]?.title || (volcanoTrigger?.status === 'NO_ACTIVE_EVENT' ? "No active event" : "Unavailable")}
              </span>
            </div>
          </div>

          <div className="space-y-3 bg-slate-950/60 p-5 rounded-2xl border border-slate-800 flex flex-col justify-between">
            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs font-bold mb-1">
                  <span className="text-slate-300">Extreme Rainfall Runoff Risk</span>
                  <span className="font-mono text-cyan-400">
                    {typeof rainTrigger?.forecast_24h_mm === 'number'
                      ? `${rainTrigger.forecast_24h_mm} mm`
                      : "—"}
                  </span>
                </div>
                <span className="text-[10px] text-slate-500">
                  {typeof rainTrigger?.forecast_24h_mm === 'number'
                    ? `24-hour forecast: ${rainTrigger.forecast_24h_mm} mm`
                    : "Open-Meteo forecast unavailable"}
                </span>
              </div>

              <div>
                <div className="flex justify-between text-xs font-bold mb-1">
                  <span className="text-slate-300">Sentinel-2 NDVI</span>
                  <span className="font-mono text-teal-400">
                    {typeof liveDrought?.ndvi_mean === 'number' ? liveDrought.ndvi_mean.toFixed(2) : "Unavailable"}
                  </span>
                </div>
                <span className="text-[10px] text-slate-500">
                  Open-Meteo soil moisture: {typeof liveDrought?.soil_moisture_pct === 'number' ? `${liveDrought.soil_moisture_pct}%` : "Unavailable"}
                </span>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-xs">
              <span className="text-slate-400">Overall Hazard Exposure:</span>
              <span className="px-3 py-1 rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/30 font-bold font-mono">
                {livePolygonAnalysis?.status === 'success'
                  ? `${Object.values(livePolygonAnalysis.anomaly_triggers || {}).filter((trigger) => trigger.triggered === true).length} confirmed threshold(s)`
                  : "DATA_UNAVAILABLE"}
              </span>
            </div>
          </div>
        </div>

        {/* Dynamic Disaster Impact Report (when analysis is run or simulation is triggered) */}
        {impactReport && (
          <div className="bg-slate-950 border border-rose-500/40 rounded-3xl p-6 sm:p-7 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-4">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/30 font-mono">
                    DISASTER IMPACT REPORT
                  </span>
                </div>
                <h3 className="text-xl font-black text-white mt-1">
                  {impactReport.disaster_type} Impact Assessment: {impactReport.field_name}
                </h3>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={handleOpenDamageReport}
                  className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs flex items-center space-x-1.5 shadow-md shadow-emerald-500/20"
                >
                  <FileText className="w-3.5 h-3.5" />
                  <span>Generate Damage Report PDF</span>
                </button>
              </div>
            </div>

            {/* Impact 4-Metric Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-2xl">
                <span className="text-[10px] text-slate-400 block">Affected Field Area</span>
                <span className="text-xl font-black text-rose-400 font-mono mt-0.5 block">
                  {impactReport.affected_area_percentage}%
                </span>
                <span className="text-[10px] text-slate-500">Surface Submergence</span>
              </div>
              <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-2xl">
                <span className="text-[10px] text-slate-400 block">Crop Damage Severity</span>
                <span className="text-xl font-black text-amber-400 font-mono mt-0.5 block">
                  {impactReport.crop_damage_level}
                </span>
                <span className="text-[10px] text-slate-500">{impactReport.crop_damage_percentage}% Yield Loss</span>
              </div>
              <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-2xl">
                <span className="text-[10px] text-slate-400 block">Soil Condition</span>
                <span className="text-xl font-black text-teal-400 font-mono mt-0.5 block">
                  {impactReport.soil_damage_level}
                </span>
                <span className="text-[10px] text-slate-500">Silt & Drainage Status</span>
              </div>
              <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-2xl">
                <span className="text-[10px] text-slate-400 block">Estimated Recovery Window</span>
                <span className="text-xl font-black text-emerald-400 font-mono mt-0.5 block">
                  {impactReport.estimated_recovery_days} Days
                </span>
                <span className="text-[10px] text-slate-500">Phase 1-4 Protocol</span>
              </div>
            </div>

            {/* Field Recovery Score Breakdown */}
            {impactReport.recovery_score_breakdown && (
              <div className="p-5 bg-slate-900/90 border border-slate-800 rounded-2xl space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-xs font-bold text-white flex items-center space-x-1.5">
                      <ShieldCheck className="w-4 h-4 text-emerald-400" />
                      <span>🌾 Field Recovery Score</span>
                    </span>
                    <span className="text-[11px] text-slate-400">Comprehensive index based on waterlogging, crop vigor, and soil aeration.</span>
                  </div>
                  <span className="text-2xl font-black text-emerald-400 font-mono">
                    {impactReport.recovery_score_breakdown.overall_score} / 100
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-slate-800 text-xs">
                  <div>
                    <span className="text-slate-400 text-[10px] block">Crop Health</span>
                    <span className="font-bold text-white font-mono">{impactReport.recovery_score_breakdown.crop_health_pct}%</span>
                  </div>
                  <div>
                    <span className="text-slate-400 text-[10px] block">Soil Health</span>
                    <span className="font-bold text-white font-mono">{impactReport.recovery_score_breakdown.soil_health_pct}%</span>
                  </div>
                  <div>
                    <span className="text-slate-400 text-[10px] block">Waterlogging Stress</span>
                    <span className="font-bold text-rose-400 font-mono">{impactReport.recovery_score_breakdown.waterlogging_stress_pct}%</span>
                  </div>
                  <div>
                    <span className="text-slate-400 text-[10px] block">Vegetation Integrity</span>
                    <span className="font-bold text-teal-400 font-mono">{impactReport.recovery_score_breakdown.vegetation_integrity_pct}%</span>
                  </div>
                </div>
              </div>
            )}

            {/* AI 4-Phase Recovery Plan */}
            {impactReport.recovery_plan && (
              <div className="space-y-3">
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-400 block">
                  🌱 AI Recovery Plan (4-Phase Protocol)
                </span>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {impactReport.recovery_plan.map((phase, idx) => (
                    <div key={idx} className="p-4 bg-slate-900/80 border border-slate-800 rounded-2xl text-xs space-y-2">
                      <span className="font-bold text-white block">{phase.title}</span>
                      <ul className="space-y-1 text-slate-300">
                        {phase.actions.map((act, i) => (
                          <li key={i} className="flex items-start space-x-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                            <span>{act}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* 🏛 GOVERNMENT SUPPORT PREVIEW */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              Institutional Safety Nets
            </span>
            <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
              <Building className="w-5 h-5 text-emerald-400" />
              <span>Potentially Applicable Government Support Schemes</span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Automated matching with PMFBY crop insurance, SDRF input subsidy, and KCC loan restructuring.
            </p>
          </div>
          <button
            onClick={() => onNavigate('gov-support')}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-emerald-400 text-xs font-bold flex items-center space-x-1.5 self-start sm:self-auto"
          >
            <span>Open Scheme Decision Flow</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl space-y-2 text-xs">
            <span className="font-bold text-white block">PMFBY – Crop Insurance</span>
            <p className="text-slate-400 text-[11px]">Covers post-harvest losses and localized flood inundation. Mandatory 72h loss intimation.</p>
            <span className="text-[10px] text-emerald-400 font-bold block">Toll-Free: 14447</span>
          </div>
          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl space-y-2 text-xs">
            <span className="font-bold text-white block">SDRF – State Disaster Relief</span>
            <p className="text-slate-400 text-[11px]">Direct ex-gratia input subsidy for notified calamities where crop loss exceeds 33%.</p>
            <span className="text-[10px] text-emerald-400 font-bold block">Revenue Department</span>
          </div>
          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl space-y-2 text-xs">
            <span className="font-bold text-white block">Soil Health Card Scheme</span>
            <p className="text-slate-400 text-[11px]">Free composite soil nutrient card to evaluate post-flood nutrient leaching and salinity shifts.</p>
            <span className="text-[10px] text-emerald-400 font-bold block">KVK Diagnostic Lab</span>
          </div>
        </div>
      </div>

      {/* WHY AGRIGUARD? VALUE PROPOSITION CARDS */}
      <div className="bg-slate-900/60 border border-slate-800/80 rounded-3xl p-6 sm:p-8 space-y-5">
        <div className="text-center max-w-xl mx-auto space-y-1">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            Why AgriGuard?
          </span>
          <h2 className="text-xl font-black text-white">
            AI-Powered Multi-Hazard Agricultural Resilience
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 pt-2">
          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>🚨 Early Warning</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Identifies potential flood, seismic, and meteorological risks early using authoritative environmental feeds.
            </p>
          </div>

          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>🛰️ Smart Monitoring</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Consumes Sentinel-2 STAC 10m multispectral imagery to track field NDVI canopy loss and waterlogging.
            </p>
          </div>

          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>🤖 AI Assessment</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Converts complex multi-hazard parameters into plain language damage estimates and recovery scores.
            </p>
          </div>

          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>🌾 Crop Recovery</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Recommends soil remediation amendments and flood-resilient crop varieties for quick economic recovery.
            </p>
          </div>

          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>🏛 Government Assistance</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Empowers farmers to discover potentially relevant support schemes based on damage and insurance status.
            </p>
          </div>

          <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1.5">
            <span className="font-bold text-white flex items-center space-x-1.5">
              <span>📄 Digital Evidence</span>
            </span>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Creates structured, timestamped disaster damage dockets ready for insurance verification.
            </p>
          </div>
        </div>
      </div>

      {/* Printable Damage Report Modal */}
      {damageReportModalData && (
        <DisasterDamageReportModal
          report={damageReportModalData}
          onClose={() => setDamageReportModalData(null)}
        />
      )}
    </div>
  );
}
