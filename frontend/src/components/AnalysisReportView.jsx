import React, { useEffect, useState } from 'react';
import DataTransparencyBadge from './DataTransparencyBadge';
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Droplets,
  Calendar,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Sprout,
  Wind,
  Layers,
  Bug,
  Compass,
  ArrowRight,
  TrendingDown,
  TrendingUp,
  Image as ImageIcon
} from 'lucide-react';

const FALLBACK_FIELD_IMAGE = 'https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1200&q=80';

export default function AnalysisReportView({ analysis, field, onClose, fieldName = "Field" }) {
  const [activeSubTab, setActiveSubTab] = useState('overview'); // 'overview', 'soil', 'crops', 'fertilizers', 'recovery', 'risks'
  const [usingFallbackImage, setUsingFallbackImage] = useState(false);
  const [imageLoadFailed, setImageLoadFailed] = useState(false);
  const imageUrl = analysis?.image_url
    || analysis?.satellite_image_url
    || analysis?.field?.image_url
    || analysis?.field_image_url
    || field?.image_url
    || null;

  useEffect(() => {
    setUsingFallbackImage(false);
    setImageLoadFailed(false);
  }, [imageUrl]);

  if (!analysis) return null;

  const isSevere = analysis.soil_condition_category === "Severely affected" || analysis.soil_condition_category === "Unsuitable for immediate cultivation";
  const isHealthy = analysis.soil_condition_category === "Healthy";
  const isRecovering = analysis.soil_condition_category === "Recovering";

  // Provenance transparency map
  const trans = analysis.data_transparency || {};

  return (
    <div className="space-y-6">
      {/* Top Banner & Status Header */}
      <div className={`p-6 rounded-2xl border backdrop-blur-xl relative overflow-hidden ${
        isSevere
          ? 'bg-rose-950/40 border-rose-500/40'
          : isHealthy
          ? 'bg-emerald-950/40 border-emerald-500/40'
          : 'bg-amber-950/40 border-amber-500/40'
      }`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start space-x-4">
            <div className={`p-3.5 rounded-2xl ${
              isSevere
                ? 'bg-rose-500/20 text-rose-400'
                : isHealthy
                ? 'bg-emerald-500/20 text-emerald-400'
                : 'bg-amber-500/20 text-amber-400'
            }`}>
              {isSevere ? <ShieldAlert className="w-8 h-8" /> : isHealthy ? <ShieldCheck className="w-8 h-8" /> : <AlertTriangle className="w-8 h-8" />}
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs uppercase tracking-wider text-slate-400 font-bold">
                  {analysis.analysis_type === "satellite" ? "Sentinel-2 Satellite Analysis" : "User Photo & SoilGrids Analysis"}
                </span>
                <span className="text-xs text-slate-500">•</span>
                <span className="text-xs text-slate-400">
                  {new Date(analysis.created_at).toLocaleDateString()} {new Date(analysis.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
              <h2 className="text-2xl font-black text-white mt-1">
                Soil Status: <span className={isSevere ? 'text-rose-400' : isHealthy ? 'text-emerald-400' : 'text-amber-400'}>
                  {analysis.soil_condition_category}
                </span>
              </h2>
              <p className="text-xs text-slate-300 mt-1 max-w-2xl">
                {analysis.waiting_period_summary || "Assessment complete based on satellite hydrological indicators and ISRIC soil properties."}
              </p>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
            <div className="bg-slate-900/80 border border-slate-700/60 p-3 rounded-xl text-center min-w-[130px]">
              <span className="block text-[11px] text-slate-400 font-semibold uppercase">Recovery Window</span>
              <span className="text-base font-extrabold text-emerald-400 font-mono">
                {analysis.soil_condition_category === "Data Unavailable" || analysis.analysis_status === "DATA_UNAVAILABLE" || analysis.analysis_status === "PROCESSING_FAILED"
                  ? "Unverified"
                  : analysis.recovery_days_min === 0
                  ? "Ready (0-3d)"
                  : `${analysis.recovery_days_min}-${analysis.recovery_days_max} days`}
              </span>
            </div>
            {onClose && (
              <button
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold transition-colors"
              >
                Back to Field
              </button>
            )}
          </div>
        </div>

        {/* Diagnostic Reasons */}
        {analysis.soil_condition_reasons && analysis.soil_condition_reasons.length > 0 && (
          <div className="mt-4 pt-4 border-t border-slate-800/80">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider block mb-2">Agronomic Diagnostic Rationale:</span>
            <div className="flex flex-wrap gap-2">
              {analysis.soil_condition_reasons.map((reason, idx) => (
                <div key={idx} className="flex items-center space-x-1.5 text-xs text-slate-200 bg-slate-900/70 border border-slate-800 px-3 py-1.5 rounded-lg">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  <span>{reason}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-slate-800 space-x-2 overflow-x-auto pb-1 text-xs font-semibold">
        {[
          { id: 'overview', label: 'Flood & Land Cover' },
          { id: 'soil', label: 'Soil Nutrients & Moisture' },
          { id: 'crops', label: `Crops (${analysis.recommended_crops?.length || 0} Rec / ${analysis.crops_to_avoid?.length || 0} Avoid)` },
          { id: 'fertilizers', label: `Fertilizers & Amendments (${analysis.fertilizers?.length || 0})` },
          { id: 'recovery', label: 'Drainage & Waiting Period' },
          { id: 'risks', label: `Disease & Pest Risks (${analysis.disease_risks?.length || 0})` },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            className={`py-2 px-3.5 rounded-lg whitespace-nowrap transition-colors ${
              activeSubTab === tab.id
                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* SUB-TAB 1: Flood & Land Cover Overview */}
      {activeSubTab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Flood Breakdown Bar & Stats */}
          <div className="lg:col-span-7 bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-6">
            <div>
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-base font-bold text-white flex items-center space-x-2">
                  <Droplets className="w-5 h-5 text-blue-400" />
                  <span>Hydrological Flood Inundation</span>
                </h3>
                <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                  (analysis.analysis_status === 'PROCESSING_FAILED' || analysis.analysis_status === 'DATA_UNAVAILABLE')
                    ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30 font-mono'
                    : analysis.flood_percentage > 30
                    ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                    : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                }`}>
                  {analysis.analysis_status && analysis.analysis_status !== 'SUCCESS' ? analysis.analysis_status : analysis.flood_status}
                </span>
              </div>
              <p className="text-xs text-slate-400 mb-4">
                Real spatial flood analysis based on Sentinel-1 SAR and Copernicus GloFAS river discharge.
              </p>

              {analysis.analysis_status && analysis.analysis_status !== 'SUCCESS' ? (
                <div className="p-4 bg-amber-500/10 border border-amber-500/30 rounded-xl space-y-2 mb-4">
                  <div className="flex items-center space-x-2 text-amber-400 text-xs font-bold">
                    <AlertTriangle className="w-4 h-4 shrink-0" />
                    <span>Satellite Image Processing: {analysis.analysis_status}</span>
                  </div>
                  <p className="text-xs text-slate-300">
                    {analysis.limitations || "The satellite scene was catalogued, but image pixels could not be sampled because the field coordinates fell outside the scene footprint or image retrieval was unavailable."}
                  </p>
                  <p className="text-[11px] text-slate-400">
                    Notice: Failed raster processing is never presented as a successful 0% flood result. Pixel-derived land cover and flood extent percentages are withheld.
                  </p>
                </div>
              ) : (
                /* Progress Distribution Bar */
                <div className="space-y-1 mb-4">
                  <div className="h-4 w-full bg-slate-950 rounded-full overflow-hidden flex border border-slate-800">
                    <div
                      style={{ width: `${analysis.flood_percentage || 0}%` }}
                      className="bg-blue-500 h-full transition-all duration-500"
                      title={`Flooded: ${analysis.flood_percentage}%`}
                    />
                    <div
                      style={{ width: `${analysis.non_flooded_percentage || 0}%` }}
                      className="bg-emerald-500 h-full transition-all duration-500"
                      title={`Non-Flooded: ${analysis.non_flooded_percentage}%`}
                    />
                  </div>
                  <div className="flex justify-between text-[11px] text-slate-400">
                    <span className="flex items-center space-x-1">
                      <span className="w-2.5 h-2.5 rounded-full bg-blue-500 inline-block" />
                      <span>Flooded / Inundated: {analysis.flood_percentage != null ? `${analysis.flood_percentage}%` : "Data Unavailable"}</span>
                    </span>
                    <span className="flex items-center space-x-1">
                      <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" />
                      <span>Non-Flooded Land: {analysis.non_flooded_percentage != null ? `${analysis.non_flooded_percentage}%` : "Data Unavailable"}</span>
                    </span>
                  </div>
                </div>
              )}
            </div>

            {/* Land Cover Classes */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
              <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-xl">
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Agricultural Land</span>
                <span className="text-base font-bold text-emerald-400 block mt-1">
                  {analysis.agricultural_land_percentage != null ? `${analysis.agricultural_land_percentage}%` : "Data Unavailable"}
                </span>
              </div>
              <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-xl">
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Flood Extent</span>
                <span className="text-base font-bold text-blue-400 block mt-1">
                  {analysis.flood_percentage != null ? `${analysis.flood_percentage}%` : "Data Unavailable"}
                </span>
              </div>
              <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-xl">
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Permanent Water</span>
                <span className="text-base font-bold text-cyan-400 block mt-1">
                  {analysis.permanent_water_percentage != null ? `${analysis.permanent_water_percentage}%` : "Data Unavailable"}
                </span>
              </div>
              <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-xl">
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Built-Up / Roads</span>
                <span className="text-base font-bold text-slate-400 block mt-1">
                  {analysis.built_up_percentage != null ? `${analysis.built_up_percentage}%` : "Data Unavailable"}
                </span>
              </div>
            </div>

            {/* Historical Before/After Comparison */}
            {analysis.before_flood_comparison && (
              <div className="p-4 bg-slate-950/90 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white flex items-center space-x-1.5">
                    <Compass className="w-4 h-4 text-emerald-400" />
                    <span>Historical Satellite Comparison</span>
                  </span>
                  <DataTransparencyBadge source={trans.historical_comparison || "Real Sentinel-2 STAC"} />
                </div>
                <p className="text-xs text-slate-300">
                  Status: <span className="font-semibold text-emerald-300">{analysis.before_flood_comparison.status}</span>
                </p>
                {analysis.before_flood_comparison.previous_date && (
                  <div className="text-[11px] text-slate-400 grid grid-cols-2 gap-2 mt-2 pt-2 border-t border-slate-800">
                    <div>
                      <span>Previous Pass: </span>
                      <span className="text-slate-300 font-mono">{analysis.before_flood_comparison.previous_date.split('T')[0]}</span>
                    </div>
                    <div>
                      <span>Water Extent Change: </span>
                      <span className="text-emerald-400 font-mono font-bold">
                        {analysis.before_flood_comparison.water_extent_change_pct !== null ? `${analysis.before_flood_comparison.water_extent_change_pct}%` : "Stable"}
                      </span>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Satellite Metadata Provenance */}
            {analysis.satellite_metadata && (
              <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl text-xs space-y-1 text-slate-400">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-slate-300">Satellite Acquisition Metadata</span>
                  <DataTransparencyBadge source={trans.satellite_metadata} />
                </div>
                <div className="font-mono text-[11px] text-slate-400 space-y-0.5">
                  <p>Product: {analysis.satellite_metadata.item_id || "Sentinel-2 L2A"}</p>
                  <p>Sensor Platform: {analysis.satellite_metadata.platform} | Cloud Cover: {analysis.satellite_metadata.cloud_cover_percent}%</p>
                  <p>Timestamp: {analysis.satellite_metadata.datetime}</p>
                </div>
              </div>
            )}
          </div>

          {/* Satellite / Uploaded Image Preview */}
          <div className="lg:col-span-5 bg-slate-900/80 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between">
            <div>
              <h3 className="text-base font-bold text-white mb-2 flex items-center space-x-2">
                <ImageIcon className="w-5 h-5 text-emerald-400" />
                <span>Field Image & Surface Inspection</span>
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                {usingFallbackImage || !imageUrl
                  ? "Illustrative agricultural image; not imagery from this analysis."
                  : "Stored visual record linked to this analysis pass."}
              </p>

              <div className="aspect-video w-full bg-slate-950 rounded-xl border border-slate-800 overflow-hidden relative group">
                {!imageLoadFailed ? (
                  <img
                    src={imageUrl && !usingFallbackImage ? imageUrl : FALLBACK_FIELD_IMAGE}
                    alt={usingFallbackImage || !imageUrl ? "Agricultural field image fallback" : "Analyzed field visual"}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    onError={() => {
                      if (imageUrl && !usingFallbackImage) {
                        setUsingFallbackImage(true);
                      } else {
                        setImageLoadFailed(true);
                      }
                    }}
                  />
                ) : (
                  <div className="w-full h-full flex flex-col items-center justify-center text-slate-500 p-4 text-center">
                    <ImageIcon className="w-10 h-10 mb-2 opacity-50" />
                    <span className="text-xs">No field image could be loaded for this run</span>
                  </div>
                )}
                {!imageLoadFailed && (usingFallbackImage || !imageUrl) && (
                  <span className="absolute bottom-2 left-2 rounded bg-slate-950/80 px-2 py-1 text-[10px] text-slate-300">
                    Illustrative fallback
                  </span>
                )}
              </div>
            </div>

            <div className="mt-4 pt-4 border-t border-slate-800 text-xs text-slate-400 flex items-center justify-between">
              <span>Data Provenance:</span>
              <DataTransparencyBadge source={trans.land_cover || trans.uploaded_image || "Satellite STAC"} />
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 2: Soil Nutrients & Moisture Parameters */}
      {activeSubTab === 'soil' && (
        <div className="space-y-6">
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6">
              <div>
                <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                  <Layers className="w-5 h-5 text-emerald-400" />
                  <span>Soil Physical & Chemical Parameters</span>
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Real measurements retrieved from ISRIC SoilGrids 250m and Open-Meteo Land Surface Models, with post-flood leaching adjustments.
                </p>
              </div>
              <span className="text-xs text-slate-400">
                Units: pH [0-14], Total N [cg/kg], P/K [kg/ha est.], EC [dS/m], Moisture [Vol. %]
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {/* Soil Moisture */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Soil Moisture</span>
                    <DataTransparencyBadge source={trans.soil_moisture} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-blue-400 font-mono">
                      {analysis.soil_moisture != null ? `${analysis.soil_moisture}%` : "—"}
                    </span>
                    <span className="text-xs text-slate-400">volumetric</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    {analysis.soil_moisture == null
                      ? "Soil moisture measurement currently unavailable."
                      : analysis.soil_moisture > 40
                      ? "Anaerobic root hypoxia risk: excessive saturation."
                      : analysis.soil_moisture > 25
                      ? "Adequate residual moisture for post-flood sowing."
                      : "Drying rapidly; good aerobic tilth."}
                  </p>
                </div>
              </div>

              {/* Soil pH */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Soil pH (H2O)</span>
                    <DataTransparencyBadge source={trans.soil_ph} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-emerald-400 font-mono">
                      {analysis.soil_ph != null ? analysis.soil_ph : "—"}
                    </span>
                    <span className="text-xs text-slate-400">pH scale</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    {analysis.soil_ph == null
                      ? "Direct soil pH unavailable at coordinate."
                      : analysis.soil_ph < 6.0
                      ? "Acidic soil: risk of iron toxicity and phosphorus fixation."
                      : analysis.soil_ph > 7.8
                      ? "Alkaline/calcareous: apply gypsum and organic manure."
                      : "Optimal neutral range (6.0 - 7.5) for broad nutrient availability."}
                  </p>
                </div>
              </div>

              {/* Nitrogen */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Total Nitrogen (N)</span>
                    <DataTransparencyBadge source={trans.nitrogen} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-amber-400 font-mono">
                      {analysis.nitrogen != null ? analysis.nitrogen : "—"}
                    </span>
                    <span className="text-xs text-slate-400">cg/kg fine earth</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    Post-flood denitrification & leaching reduces available nitrate. Split urea application advised.
                  </p>
                </div>
              </div>

              {/* Phosphorus */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Phosphorus (P, Modeled Est.)</span>
                    <DataTransparencyBadge source={trans.phosphorus} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-amber-300 font-mono">
                      {analysis.phosphorus != null ? analysis.phosphorus : "—"}
                    </span>
                    <span className="text-xs text-slate-400">kg/ha (est.)</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    Band place Single Super Phosphate (SSP) directly near seed row to bypass flooded soil fixation.
                  </p>
                </div>
              </div>

              {/* Potassium */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Potassium (K, Modeled Est.)</span>
                    <DataTransparencyBadge source={trans.potassium} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-purple-400 font-mono">
                      {analysis.potassium != null ? analysis.potassium : "—"}
                    </span>
                    <span className="text-xs text-slate-400">kg/ha (est.)</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    Essential for drought and pathogen resistance in recovering crops.
                  </p>
                </div>
              </div>

              {/* Organic Matter / SOC */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Soil Organic Matter</span>
                    <DataTransparencyBadge source={trans.organic_matter} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-teal-400 font-mono">
                      {analysis.organic_matter != null ? `${analysis.organic_matter}%` : "—"}
                    </span>
                    <span className="text-xs text-slate-400">by weight</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    Derived from ISRIC Soil Organic Carbon (SOC) via van Bemmelen ratio.
                  </p>
                </div>
              </div>

              {/* Salinity / EC */}
              <div className="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs font-bold text-slate-300 uppercase">Salinity / EC (Modeled Est.)</span>
                    <DataTransparencyBadge source={trans.ec_salinity} />
                  </div>
                  <div className="flex items-baseline space-x-2">
                    <span className="text-3xl font-extrabold text-cyan-400 font-mono">
                      {analysis.ec_salinity != null ? analysis.ec_salinity : "—"}
                    </span>
                    <span className="text-xs text-slate-400">dS/m</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-2">
                    {analysis.ec_salinity == null
                      ? "Salinity index unavailable."
                      : analysis.ec_salinity > 2.0
                      ? "Moderate salinity: prioritize salt-tolerant crops (Mustard, Barley)."
                      : "Normal salinity: safe for standard pulse and cereal germination."}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 3: Crop Recommendation Engine */}
      {activeSubTab === 'crops' && (
        <div className="space-y-6">
          {/* Recommended Crops */}
          <div>
            <h3 className="text-base font-bold text-emerald-400 mb-3 flex items-center space-x-2">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
              <span>Recommended Crops for Current Field State ({analysis.recommended_crops?.length || 0})</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {analysis.recommended_crops && analysis.recommended_crops.length > 0 ? (
                analysis.recommended_crops.map((crop, idx) => (
                  <div key={idx} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 hover:border-emerald-500/40 transition-colors space-y-3">
                    <div className="flex items-start justify-between">
                      <div>
                        <h4 className="text-base font-bold text-white">{crop.crop_name}</h4>
                        <span className="text-xs text-emerald-400 font-medium">Suitable Recovery Choice</span>
                      </div>
                      <div className="flex items-center space-x-1 bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-3 py-1 rounded-full text-xs font-bold font-mono">
                        <TrendingUp className="w-3.5 h-3.5" />
                        <span>{crop.suitability_score}% Suitability</span>
                      </div>
                    </div>

                    <p className="text-xs text-slate-300">{crop.reason}</p>

                    <div className="space-y-1.5 pt-2 border-t border-slate-800 text-[11px]">
                      <div>
                        <span className="text-slate-400 font-semibold">Required Soil: </span>
                        <span className="text-slate-300">{crop.required_soil_condition}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-semibold">Water Requirement: </span>
                        <span className="text-slate-300">{crop.water_requirement}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-semibold">Recovery Compatibility: </span>
                        <span className="text-emerald-400">{crop.recovery_compatibility}</span>
                      </div>
                      {crop.important_precautions && (
                        <div className="bg-amber-500/10 border border-amber-500/20 text-amber-300 p-2 rounded-lg mt-2">
                          <span className="font-bold">Important Precaution: </span>
                          <span>{crop.important_precautions}</span>
                        </div>
                      )}
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-6 bg-slate-900/60 rounded-xl text-center text-slate-400 text-xs">
                  No crops recommended for immediate planting under current severe flood/saturation. Please refer to waiting period.
                </div>
              )}
            </div>
          </div>

          {/* Crops to Avoid */}
          <div>
            <h3 className="text-base font-bold text-rose-400 mb-3 flex items-center space-x-2">
              <XCircle className="w-5 h-5 text-rose-400" />
              <span>Crops to Avoid Currently ({analysis.crops_to_avoid?.length || 0})</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {analysis.crops_to_avoid && analysis.crops_to_avoid.map((crop, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-rose-900/40 rounded-2xl p-5 space-y-2">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-bold text-slate-200">{crop.crop_name}</h4>
                    <span className="text-xs font-mono font-bold text-rose-400 bg-rose-500/10 px-2.5 py-0.5 rounded-full border border-rose-500/20">
                      Avoid ({crop.suitability_score}%)
                    </span>
                  </div>
                  <div className="text-xs text-rose-300/90 bg-rose-950/30 p-2.5 rounded-lg border border-rose-900/30">
                    <span className="font-semibold">Reason to avoid: </span>
                    <span>{crop.reason}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 4: Fertilizers & Soil Amendments */}
      {activeSubTab === 'fertilizers' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white flex items-center space-x-2">
              <Sprout className="w-5 h-5 text-emerald-400" />
              <span>Post-Flood Nutrient Restoration & Amendments</span>
            </h3>
            <span className="text-xs text-slate-400 font-semibold">
              Tailored to detected nutrient loss & acidity/salinity
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {analysis.fertilizers && analysis.fertilizers.map((fert, idx) => (
              <div key={idx} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-white">{fert.title}</h4>
                    <span className="text-[11px] font-semibold text-emerald-400 uppercase tracking-wider">{fert.category}</span>
                  </div>
                </div>

                <div className="text-xs space-y-2 text-slate-300">
                  <p><strong className="text-slate-200">Why needed:</strong> {fert.why_needed}</p>
                  <p><strong className="text-slate-200">Problem addressed:</strong> {fert.soil_problem_addressed}</p>
                  <p><strong className="text-slate-200">Suggested timing:</strong> {fert.suggested_timing}</p>
                </div>

                <div className="bg-amber-500/10 border border-amber-500/20 text-amber-300 p-2.5 rounded-lg text-xs">
                  <strong className="block text-[11px] uppercase tracking-wider mb-0.5 font-bold">Important Precaution:</strong>
                  <span>{fert.precautions}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* SUB-TAB 5: Drainage & Waiting Period */}
      {activeSubTab === 'recovery' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Waiting Period & Pre-planting Checklist */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-4">
            <div className="flex items-center space-x-2">
              <Calendar className="w-5 h-5 text-emerald-400" />
              <h3 className="text-base font-bold text-white">Recommended Waiting Period</h3>
            </div>
            <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Estimated Aeration & Desaturation Window:</span>
              <span className="text-2xl font-extrabold text-emerald-400 font-mono">
                {analysis.recovery_days_min === 0 ? "0 to 3 Days (Ready for Cultivation)" : `${analysis.recovery_days_min} to ${analysis.recovery_days_max} Days`}
              </span>
              <p className="text-xs text-slate-300 mt-2">{analysis.waiting_period_summary}</p>
            </div>

            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 pt-2">
              Pre-Planting Field Readiness Checklist:
            </h4>
            <div className="space-y-2">
              {analysis.pre_planting_checklist && analysis.pre_planting_checklist.map((chk, idx) => (
                <div key={idx} className="flex items-start space-x-2 text-xs text-slate-300 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/80">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{chk}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Practical Drainage & Aeration */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-4">
            <div className="flex items-center space-x-2">
              <Wind className="w-5 h-5 text-cyan-400" />
              <h3 className="text-base font-bold text-white">Field Drainage & Aeration Actions</h3>
            </div>
            <div className="space-y-2.5">
              {analysis.drainage_recommendations && analysis.drainage_recommendations.map((drain, idx) => (
                <div key={idx} className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl text-xs text-slate-300 flex items-start space-x-2">
                  <span className="w-5 h-5 rounded-full bg-cyan-500/20 text-cyan-300 flex items-center justify-center font-bold text-[10px] shrink-0 mt-0.5">
                    {idx + 1}
                  </span>
                  <span>{drain}</span>
                </div>
              ))}
            </div>

            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 pt-3">
              Soil Fertility Restoration Protocols:
            </h4>
            <div className="space-y-2">
              {analysis.fertility_restoration && analysis.fertility_restoration.map((fert, idx) => (
                <div key={idx} className="p-2.5 bg-slate-950/40 border border-slate-800/60 rounded-lg text-xs text-slate-300 flex items-start space-x-2">
                  <ArrowRight className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{fert}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 6: Disease & Pest Risks */}
      {activeSubTab === 'risks' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white flex items-center space-x-2">
              <Bug className="w-5 h-5 text-rose-400" />
              <span>Post-Flood Disease & Pest Vulnerability Analysis</span>
            </h3>
            <span className="text-xs text-slate-400">
              Evaluated based on soil moisture saturation and humidity
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {analysis.disease_risks && analysis.disease_risks.map((risk, idx) => {
              const isHigh = risk.risk_level === "Severe" || risk.risk_level === "High";
              return (
                <div key={idx} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="text-sm font-bold text-white">{risk.disease_name}</h4>
                      {risk.pest_name && (
                        <span className="text-xs text-slate-400 block mt-0.5">Associated Pest: {risk.pest_name}</span>
                      )}
                    </div>
                    <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full uppercase tracking-wider border ${
                      isHigh ? 'bg-rose-500/20 text-rose-400 border-rose-500/30' : 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                    }`}>
                      {risk.risk_level} Risk
                    </span>
                  </div>

                  <p className="text-xs text-slate-300 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                    <strong className="text-slate-200">Epidemiological Cause: </strong>
                    {risk.reason}
                  </p>

                  <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 p-2.5 rounded-lg text-xs">
                    <strong className="block text-[11px] uppercase tracking-wider font-bold mb-0.5 text-emerald-400">
                      Preventive Biological & Cultural Action:
                    </strong>
                    <span>{risk.preventive_recommendation}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
