import React, { useState } from 'react';
import {
  Satellite,
  Layers,
  Calendar,
  Eye,
  Sliders,
  AlertTriangle,
  Info,
  CheckCircle2,
  RefreshCw
} from 'lucide-react';

function resolveImageUrl(url) {
  if (!url) return null;
  if (/^(https?:|data:|blob:|\/\/)/i.test(url)) return url;
  const cleanUrl = url.startsWith('/') ? url : `/${url}`;
  // Point directly to your FastAPI backend running on port 8000
  return `http://localhost:8000${cleanUrl}`;
}

export default function SatelliteChangeSlider({
  fieldName = "Registered Field",
  initialDisaster = "Flood",
  realData = null,
  onRunAnalysis = null,
  isRunningAnalysis = false
}) {
  const [sliderPosition, setSliderPosition] = useState(50);
  const [activeViewMode, setActiveViewMode] = useState('slider'); // 'slider' | 'three_panel'

  // Backend analysis status & availability checks
  const analysisStatus = realData?.analysis_status || realData?.data_transparency?.analysis_status || null;
  const isAnalysisFailed = analysisStatus === 'PROCESSING_FAILED' || analysisStatus === 'DATA_UNAVAILABLE';
  const isAnalysisSuccess = analysisStatus === 'SUCCESS';

  // Determine canonical status code across 6 states (Task 9)
  const isSimulation = Boolean(realData?.is_simulation || realData?.data_transparency?.simulation_mode);
  let statusCode = realData?.status_code || realData?.data_transparency?.status_code || null;
  if (isSimulation) {
    statusCode = 'DEMO_MODE';
  } else if (!realData) {
    statusCode = 'MISSING_ANALYSIS';
  } else if (!statusCode) {
    if (analysisStatus === 'SUCCESS') statusCode = 'SUCCESS';
    else if (analysisStatus === 'MISSING_ANALYSIS') statusCode = 'MISSING_ANALYSIS';
    else if (analysisStatus === 'PROCESSING_FAILED' || analysisStatus === 'DATA_UNAVAILABLE') statusCode = 'NO_SUITABLE_IMAGERY';
    else statusCode = 'MISSING_ANALYSIS';
  }

  const statusMessage = realData?.status_message ||
    realData?.data_transparency?.status_message ||
    realData?.error_message ||
    realData?.data_transparency?.land_cover ||
    null;

  const isSatelliteDataAvailable = Boolean(
    !isAnalysisFailed &&
    (realData?.satellite_data_available || realData?.data_transparency?.satellite_data_available)
  );

  const isImageryRetrieved = Boolean(
    !isAnalysisFailed &&
    (realData?.imagery_retrieved || realData?.data_transparency?.imagery_retrieved)
  );

  // Event (During / After Disaster) Observation Details
  const eventMetadata = realData?.satellite_metadata || null;
  const eventItemId = eventMetadata?.item_id || null;
  const eventDate = eventMetadata?.datetime
    ? new Date(eventMetadata.datetime).toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' })
    : null;

  const floodPercentage = typeof realData?.flood_percentage === 'number' && !isNaN(realData.flood_percentage)
    ? realData.flood_percentage
    : null;

  const validAnalyzedArea = typeof realData?.valid_analyzed_area_hectares === 'number' && !isNaN(realData.valid_analyzed_area_hectares)
    ? realData.valid_analyzed_area_hectares
    : null;

  const floodStatus = realData?.flood_status || null;

  // Only render imagery returned by the backend; unavailable scenes stay empty.
  const rawEventImageUrl = resolveImageUrl(
    realData?.local_image_path || realData?.satellite_image_url || null
  );

  const hasRealEventImage = Boolean(isImageryRetrieved && rawEventImageUrl);
  const eventImageUrl = hasRealEventImage ? rawEventImageUrl : null;

  // Pre-event (Before Disaster) Observation Details
  const beforeComparison = realData?.before_flood_comparison || null;
  const preEventItemId = beforeComparison?.previous_item_id || null;
  const preEventDate = beforeComparison?.previous_date
    ? new Date(beforeComparison.previous_date).toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' })
    : null;
  const preEventStatus = beforeComparison?.status || null;
  const preEventMethod = beforeComparison?.comparison_method || null;

  const rawBeforeImageUrl = resolveImageUrl(beforeComparison?.image_url || null);
  const hasRealBeforeImage = Boolean(rawBeforeImageUrl);
  const beforeImageUrl = hasRealBeforeImage ? rawBeforeImageUrl : null;

  // Recovery (Current Recovery) Observation Details
  const recoveryPass = realData?.recovery_pass || null;
  const recoveryDate = recoveryPass?.date
    ? new Date(recoveryPass.date).toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' })
    : null;
  const recoveryPassId = recoveryPass?.item_id || recoveryPass?.pass_id || null;
  const recoveryFloodPct = typeof recoveryPass?.flood_percentage === 'number' && !isNaN(recoveryPass.flood_percentage)
    ? recoveryPass.flood_percentage
    : null;
  const recoveryStatusText = recoveryPass?.status || null;
  const hasRealRecoveryImage = Boolean(recoveryPass?.image_url);
  const recoveryImageUrl = hasRealRecoveryImage
    ? resolveImageUrl(recoveryPass.image_url)
    : null;

  // Optical NDVI values are only displayed if genuine satellite calculation is provided
  const realNdviBefore = typeof beforeComparison?.ndvi === 'number' ? beforeComparison.ndvi.toFixed(2) : null;
  const realNdviDuring = typeof realData?.ndvi === 'number' ? realData.ndvi.toFixed(2) : null;
  const realNdviRecovery = typeof recoveryPass?.ndvi === 'number' ? recoveryPass.ndvi.toFixed(2) : null;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              {eventMetadata?.collection || eventMetadata?.satellite_name || (isSatelliteDataAvailable ? "Satellite Observation Analysis" : "Satellite Change Analysis")}
            </span>
            {eventMetadata?.resolution_meters ? (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20 font-bold uppercase">
                {eventMetadata.resolution_meters}m Resolution
              </span>
            ) : (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700 font-bold uppercase">
                {eventItemId ? "Observed Pass" : "Observation Baseline"}
              </span>
            )}
          </div>
          <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
            <Satellite className="w-5 h-5 text-blue-400" />
            <span>🛰️ Satellite Change Analysis: Before vs After</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Bi-temporal satellite observation comparison and surface inundation assessment for field boundaries.
          </p>
        </div>

        {/* View Mode Toggle */}
        <div className="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800 self-start sm:self-auto">
          <button
            onClick={() => setActiveViewMode('slider')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center space-x-1.5 ${
              activeViewMode === 'slider'
                ? 'bg-emerald-500 text-white shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>Interactive Slider</span>
          </button>
          <button
            onClick={() => setActiveViewMode('three_panel')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center space-x-1.5 ${
              activeViewMode === 'three_panel'
                ? 'bg-emerald-500 text-white shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>3-Phase Timeline</span>
          </button>
        </div>
      </div>

      {/* 6 Canonical Status State Displays (Task 9) */}
      {statusCode === 'SUCCESS' && (
        <div className="flex items-start justify-between p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">Verified Satellite Radar (SAR) Analysis</span>
                <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono text-[10px] uppercase font-bold border border-emerald-500/30">SUCCESS</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || `Sentinel-1 SAR observation processed successfully. Physical surface inundation measured at ${floodPercentage !== null ? `${floodPercentage.toFixed(1)}%` : '0.0%'}.`}
              </p>
              <div className="flex flex-wrap gap-x-4 gap-y-1 mt-2 text-[11px] text-slate-400 font-mono">
                {eventItemId && <span>Pass: {eventItemId}</span>}
                {eventDate && <span>Acquired: {eventDate}</span>}
                {validAnalyzedArea !== null && <span>Area: {validAnalyzedArea.toFixed(2)} ha</span>}
              </div>
            </div>
          </div>
        </div>
      )}

      {statusCode === 'NO_SUITABLE_IMAGERY' && (
        <div className="flex items-start justify-between p-4 bg-amber-500/10 border border-amber-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">No Suitable Imagery Found</span>
                <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono text-[10px] uppercase font-bold border border-amber-500/30">NO_SUITABLE_IMAGERY</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || "The Copernicus Sentinel-1 STAC catalog returned no cloud-free or radar overpasses intersecting this field polygon within the requested observation window. Pixel inundation percentage is withheld."}
              </p>
            </div>
          </div>
          {onRunAnalysis && (
            <button
              onClick={onRunAnalysis}
              disabled={isRunningAnalysis}
              className="px-3 py-1.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs shrink-0 transition-all ml-3"
            >
              {isRunningAnalysis ? "Scanning..." : "Retry Scan"}
            </button>
          )}
        </div>
      )}

      {statusCode === 'MISSING_ANALYSIS' && (
        <div className="flex items-start justify-between p-4 bg-blue-500/10 border border-blue-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <Info className="w-5 h-5 text-blue-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">Satellite Flood Analysis Pending</span>
                <span className="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-mono text-[10px] uppercase font-bold border border-blue-500/30">MISSING_ANALYSIS</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || "This field parcel has not been scanned for flood inundation with Copernicus Sentinel-1 SAR yet. Trigger a live satellite scan to retrieve physical backscatter telemetry."}
              </p>
            </div>
          </div>
          {onRunAnalysis && (
            <button
              onClick={onRunAnalysis}
              disabled={isRunningAnalysis}
              className="px-3.5 py-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 font-black text-xs shrink-0 transition-all ml-3 shadow-md shadow-emerald-500/20 flex items-center space-x-1.5"
            >
              <Satellite className="w-3.5 h-3.5" />
              <span>{isRunningAnalysis ? "Querying STAC..." : "Run Satellite Scan"}</span>
            </button>
          )}
        </div>
      )}

      {statusCode === 'INVALID_FIELD_GEOMETRY' && (
        <div className="flex items-start justify-between p-4 bg-rose-500/10 border border-rose-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">Invalid Field Boundary Geometry</span>
                <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono text-[10px] uppercase font-bold border border-rose-500/30">INVALID_FIELD_GEOMETRY</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || "Field boundary coordinates are missing or invalid polygon coordinates. Please draw or verify the boundary in Field Manager before satellite analysis."}
              </p>
            </div>
          </div>
        </div>
      )}

      {statusCode === 'PROVIDER_FAILURE' && (
        <div className="flex items-start justify-between p-4 bg-rose-500/10 border border-rose-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">Satellite STAC Provider Unreachable</span>
                <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono text-[10px] uppercase font-bold border border-rose-500/30">PROVIDER_FAILURE</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || "External satellite STAC catalog (Planetary Computer / EarthSearch) could not be reached. Downstream regional hazard models remain active."}
              </p>
            </div>
          </div>
          {onRunAnalysis && (
            <button
              onClick={onRunAnalysis}
              disabled={isRunningAnalysis}
              className="px-3 py-1.5 rounded-xl bg-rose-500/30 hover:bg-rose-500/50 text-rose-200 font-bold text-xs shrink-0 transition-all ml-3"
            >
              {isRunningAnalysis ? "Retrying..." : "Retry Provider"}
            </button>
          )}
        </div>
      )}

      {statusCode === 'DEMO_MODE' && (
        <div className="flex items-start justify-between p-4 bg-purple-500/10 border border-purple-500/30 rounded-2xl text-xs">
          <div className="flex items-start space-x-3">
            <Info className="w-5 h-5 text-purple-400 shrink-0 mt-0.5" />
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white">Disaster Simulation Active</span>
                <span className="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-mono text-[10px] uppercase font-bold border border-purple-500/30">DEMO_MODE</span>
              </div>
              <p className="text-slate-300 mt-1">
                {statusMessage || "Disaster simulation scenario is active. Telemetry values and land cover impact are simulated for operational exercises."}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Mode 1: Interactive Slider Mode */}
      {activeViewMode === 'slider' && (
        <div className="space-y-4">
          <div className="relative aspect-[16/9] sm:aspect-[21/9] w-full rounded-2xl overflow-hidden border border-slate-800 select-none shadow-xl">
            {/* Background Image: AFTER DISASTER */}
            <div
              className="absolute inset-0 flex flex-col justify-between p-5"
              style={{ backgroundImage: eventImageUrl ? `url(${eventImageUrl})` : "none", backgroundSize: "cover", backgroundPosition: "center" }}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-rose-300 bg-rose-950/80 border border-rose-800/80 px-2.5 py-1 rounded-lg">
                  AFTER DISASTER {eventDate ? `(${eventDate})` : "(Date unavailable)"}
                </span>
                <span className="text-xs font-bold text-blue-300 bg-blue-950/80 border border-blue-800/80 px-2.5 py-1 rounded-lg">
                  Inundation: {floodPercentage !== null ? `${floodPercentage.toFixed(1)}%` : "Data unavailable"}
                </span>
              </div>
              <div className="text-right">
                <span className="text-[11px] text-slate-300 font-mono block">
                  {realNdviDuring !== null ? `NDVI: ${realNdviDuring}` : (floodStatus ? `Status: ${floodStatus}` : "Status: Data unavailable")}
                </span>
                <span className="text-[10px] text-slate-400 block">
                  {eventItemId ? `Pass: ${eventItemId}` : "Item ID: Data unavailable"}
                </span>
                <span className="text-[9px] text-slate-500 italic block mt-0.5">
                  {hasRealEventImage ? "Measured Satellite Observation" : "No Satellite Image Available"}
                </span>
              </div>
            </div>

            {/* Foreground Clipped Image: BEFORE DISASTER */}
            <div
              className="absolute inset-y-0 left-0 flex flex-col justify-between p-5 border-r-2 border-white shadow-2xl transition-all duration-75"
              style={{
                backgroundImage: beforeImageUrl ? `url(${beforeImageUrl})` : "none",
                backgroundSize: "cover",
                backgroundPosition: "center",
                width: `${sliderPosition}%`
              }}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-emerald-300 bg-emerald-950/80 border border-emerald-800/80 px-2.5 py-1 rounded-lg">
                  BEFORE DISASTER {preEventDate ? `(${preEventDate})` : "(Date unavailable)"}
                </span>
              </div>
              <div>
                <span className="text-[11px] text-emerald-200 font-mono block">
                  {realNdviBefore !== null ? `NDVI: ${realNdviBefore}` : (preEventStatus || "Baseline Observation: Data unavailable")}
                </span>
                <span className="text-[10px] text-slate-300 block">
                  {preEventItemId ? `Pass: ${preEventItemId}` : "Pre-event Pass: Data unavailable"}
                </span>
                <span className="text-[9px] text-slate-400 italic block mt-0.5">
                  {hasRealBeforeImage ? "Measured Satellite Observation" : "No Satellite Image Available"}
                </span>
              </div>
            </div>

            {/* Draggable Divider Line */}
            <div
              className="absolute inset-y-0 w-0.5 bg-white cursor-ew-resize pointer-events-none"
              style={{ left: `${sliderPosition}%` }}
            >
              <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-8 h-8 rounded-full bg-white text-slate-950 font-bold text-xs flex items-center justify-center shadow-lg pointer-events-auto">
                ↔
              </div>
            </div>
          </div>

          {/* Slider Control */}
          <div className="flex items-center space-x-3 px-2">
            <span className="text-xs font-bold text-emerald-400 shrink-0">Before (Baseline)</span>
            <input
              type="range"
              min="5"
              max="95"
              value={sliderPosition}
              onChange={(e) => setSliderPosition(Number(e.target.value))}
              className="w-full accent-emerald-500 cursor-pointer h-2 bg-slate-800 rounded-lg"
            />
            <span className="text-xs font-bold text-rose-400 shrink-0">After (Event)</span>
          </div>
        </div>
      )}

      {/* Mode 2: 3-Phase Comparison Cards */}
      {activeViewMode === 'three_panel' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Phase 1: Before */}
          <div className="bg-slate-950/80 border border-emerald-500/30 rounded-2xl p-4 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">
                  Phase 1: Pre-Disaster
                </span>
                <span className="text-[10px] font-mono text-slate-400">{preEventDate || "Data unavailable"}</span>
              </div>
              <div
                className="aspect-video w-full rounded-xl border border-slate-800 p-3 flex flex-col justify-between"
                style={{ backgroundImage: beforeImageUrl ? `url(${beforeImageUrl})` : "none", backgroundSize: "cover", backgroundPosition: "center" }}
              >
                <span className="text-[10px] font-bold text-emerald-300 bg-emerald-950/80 px-2 py-0.5 rounded self-start">
                  {preEventStatus || (preEventDate ? "Baseline State" : "Data unavailable")}
                </span>
                <span className="text-xs font-bold text-white font-mono">
                  {realNdviBefore !== null ? `NDVI: ${realNdviBefore}` : (preEventItemId ? `Pass: ${preEventItemId.slice(0, 18)}...` : "Pass: Data unavailable")}
                </span>
              </div>
            </div>
            <div className="space-y-1 text-xs text-slate-300">
              <p><strong>Baseline Observation:</strong> {preEventStatus || "Data unavailable"}</p>
              <p><strong>Method:</strong> {preEventMethod || "Data unavailable"}</p>
              <span className="text-[10px] text-slate-500 font-mono block">
                Pass: {preEventItemId || "Data unavailable"}
              </span>
              <span className="text-[9px] text-slate-500 italic block">
                {hasRealBeforeImage ? "Measured Satellite Observation" : "No Satellite Image Available"}
              </span>
            </div>
          </div>

          {/* Phase 2: During / After */}
          <div className="bg-slate-950/80 border border-rose-500/30 rounded-2xl p-4 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-rose-400 uppercase tracking-wider">
                  Phase 2: Disaster Event
                </span>
                <span className="text-[10px] font-mono text-slate-400">{eventDate || "Data unavailable"}</span>
              </div>
              <div
                className="aspect-video w-full rounded-xl border border-slate-800 p-3 flex flex-col justify-between"
                style={{ backgroundImage: eventImageUrl ? `url(${eventImageUrl})` : "none", backgroundSize: "cover", backgroundPosition: "center" }}
              >
                <span className="text-[10px] font-bold text-rose-300 bg-rose-950/80 px-2 py-0.5 rounded self-start">
                  {floodStatus || (floodPercentage !== null ? "Measured Inundation" : "Data unavailable")}
                </span>
                <span className="text-xs font-bold text-white font-mono">
                  Inundation: {floodPercentage !== null ? `${floodPercentage.toFixed(1)}%` : "Data unavailable"}
                </span>
              </div>
            </div>
            <div className="space-y-1 text-xs text-slate-300">
              <p><strong>Flood Classification:</strong> {floodStatus || "Data unavailable"}</p>
              <p><strong>Analyzed Area:</strong> {validAnalyzedArea !== null ? `${validAnalyzedArea.toFixed(2)} ha` : "Data unavailable"}</p>
              <span className="text-[10px] text-slate-500 font-mono block">
                Pass: {eventItemId || "Data unavailable"}
              </span>
              <span className="text-[9px] text-slate-500 italic block">
                {hasRealEventImage ? "Measured Satellite Observation" : "No Satellite Image Available"}
              </span>
            </div>
          </div>

          {/* Phase 3: Current Recovery */}
          <div className="bg-slate-950/80 border border-amber-500/30 rounded-2xl p-4 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wider">
                  Phase 3: Recovery
                </span>
                <span className="text-[10px] font-mono text-slate-400">{recoveryDate || "Data unavailable"}</span>
              </div>
              <div
                className="aspect-video w-full rounded-xl border border-slate-800 p-3 flex flex-col justify-between"
                style={{ backgroundImage: recoveryImageUrl ? `url(${recoveryImageUrl})` : "none", backgroundSize: "cover", backgroundPosition: "center" }}
              >
                <span className="text-[10px] font-bold text-amber-300 bg-amber-950/80 px-2 py-0.5 rounded self-start">
                  {recoveryStatusText || "Recovery Monitoring"}
                </span>
                <span className="text-xs font-bold text-white font-mono">
                  {recoveryFloodPct !== null ? `Inundation: ${recoveryFloodPct.toFixed(1)}%` : "Pass: Data unavailable"}
                </span>
              </div>
            </div>
            <div className="space-y-1 text-xs text-slate-300">
              <p><strong>Recovery Observation:</strong> {recoveryStatusText || "No post-event recovery pass recorded"}</p>
              <p><strong>Drainage / Moisture:</strong> {recoveryFloodPct !== null ? `${recoveryFloodPct.toFixed(1)}% residual water` : "Data unavailable"}</p>
              <span className="text-[10px] text-slate-500 font-mono block">
                Pass: {recoveryPassId || "Data unavailable"}
              </span>
              <span className="text-[9px] text-slate-500 italic block">
                {hasRealRecoveryImage ? "Measured Satellite Observation" : "No Satellite Image Available"}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Summary KPI Footer */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
        <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-400 block">Pre-Disaster Pass</span>
          <span className="text-sm font-bold text-emerald-400 font-mono">
            {preEventDate || "Data unavailable"}
          </span>
        </div>
        <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-400 block">Event Observation Date</span>
          <span className="text-sm font-bold text-rose-400 font-mono">
            {eventDate || "Data unavailable"}
          </span>
        </div>
        <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-400 block">Measured Inundation</span>
          <span className="text-sm font-bold text-blue-400 font-mono">
            {floodPercentage !== null ? `${floodPercentage.toFixed(1)}% Submerged` : "Data unavailable"}
          </span>
        </div>
        <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-400 block">Satellite Data Source</span>
          <span className="text-sm font-bold text-amber-400 font-mono truncate block" title={eventMetadata?.satellite_name || eventMetadata?.collection || (isSatelliteDataAvailable ? "Sentinel Observation" : "Data unavailable")}>
            {eventMetadata?.satellite_name || eventMetadata?.collection || (isSatelliteDataAvailable ? "Sentinel Observation" : "Data unavailable")}
          </span>
        </div>
      </div>
    </div>
  );
}
