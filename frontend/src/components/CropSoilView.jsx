import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  Sprout,
  Droplets,
  ShieldCheck,
  TrendingUp,
  AlertTriangle,
  ArrowRight,
  Compass,
  CheckCircle2,
  Layers,
  Sparkles,
  RefreshCw,
  MapPin
} from 'lucide-react';

export default function CropSoilView({ onNavigate }) {
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  // Soil Telemetry & Provenance (Empty initial state; strictly populated by genuine API)
  const [soilData, setSoilData] = useState(null);

  // Recommended Crops (Empty initial state)
  const [crops, setCrops] = useState([]);

  // Fertilizer & Amendment Recommendations (Empty initial state)
  const [fertilizers, setFertilizers] = useState([]);

  useEffect(() => {
    loadFields();
  }, []);

  useEffect(() => {
    if (selectedField && selectedField.latitude != null && selectedField.longitude != null) {
      fetchFieldSoilTelemetry(selectedField);
    }
  }, [selectedField]);

  const loadFields = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const flds = await api.getFields();
      setFields(flds || []);
      if (flds && flds.length > 0) {
        setSelectedField(flds[0]);
      }
    } catch (err) {
      console.error("Error loading fields:", err);
      setErrorMsg("Failed to connect to AgriGuard backend to load field list.");
    } finally {
      setLoading(false);
    }
  };

  const applySoilResponse = (response) => {
    const res = response?.analysis_payload || response || {};
    const nutrients = res.nutrients || {};
    const soilContext = res.soil_context || {};
    const valueFrom = (nutrient, ...values) =>
      nutrients[nutrient]?.value ?? values.find((value) => value != null) ?? null;
    const ph = valueFrom('ph', res.soil_ph, soilContext.soil_ph);
    const moisture = valueFrom(
      'moisture',
      res.soil_moisture,
      soilContext.soil_moisture,
      res.telemetry?.flood?.soil_moisture_pct
    );
    const nitrogen = valueFrom('nitrogen', res.nitrogen, soilContext.nitrogen);
    const phosphorus = valueFrom('phosphorus', res.phosphorus, soilContext.phosphorus);
    const potassium = valueFrom('potassium', res.potassium, soilContext.potassium);

    setSoilData({
      ph,
      moisture,
      nitrogen,
      nitrogen_name: nutrients.nitrogen?.name || "Total Nitrogen",
      nitrogen_unit: nutrients.nitrogen?.unit || "cg/kg",
      phosphorus,
      phosphorus_name: nutrients.phosphorus?.name || "Phosphorus",
      phosphorus_unit: nutrients.phosphorus?.unit || "kg/ha",
      potassium,
      potassium_name: nutrients.potassium?.name || "Potassium",
      potassium_unit: nutrients.potassium?.unit || "kg/ha",
      organic_matter: valueFrom('organic_carbon', res.organic_matter, soilContext.organic_matter),
      ec_salinity: valueFrom('salinity', res.ec_salinity, soilContext.ec_salinity),
      condition: res.soil_condition_category || "Condition Unverified",
      recovery_status: res.waiting_period_summary || "Cultivation tilth optimal",
      data_available: res.soil_data_available !== false && [ph, moisture, nitrogen, phosphorus, potassium].some((value) => value != null),
      data_transparency: res.data_transparency || {},
      is_lab_tested: Boolean(
        res.data_transparency?.field_shc ||
        res.data_origin === "field_soil_health_card" ||
        nutrients.nitrogen?.unit === "kg/ha"
      ),
      data_origin: res.data_transparency?.data_origin || res.data_origin || "modeled",
      provenance_summary: res.data_transparency?.provenance_summary || "Telemetry Profile",
      provider_message: res.message
    });

    setCrops(Array.isArray(res.recommended_crops)
      ? res.recommended_crops.map((crop) => ({
          crop_name: crop.crop_name,
          suitability_score: Math.round(crop.suitability_score),
          water_need: crop.water_requirement || "Moderate",
          growth_duration: crop.expected_growing_conditions || "Standard Season",
          reason: crop.reason
        }))
      : []);
    setFertilizers(Array.isArray(res.fertilizers)
      ? res.fertilizers.map((fertilizer) => ({
          name: fertilizer.title || fertilizer.name,
          dosage: fertilizer.category,
          application: fertilizer.suggested_timing,
          purpose: fertilizer.why_needed
        }))
      : []);
  };

  const fetchFieldSoilTelemetry = async (fld, { forceRefresh = false } = {}) => {
    setAnalyzing(true);
    setErrorMsg(null);
    try {
      if (!forceRefresh) {
        const latest = await api.getFieldLatestAnalysis(fld.id);
        const saved = latest?.analysis_payload || latest;
        const hasSavedMetrics = Boolean(
          saved?.nutrients ||
          saved?.soil_ph != null ||
          saved?.soil_context?.soil_ph != null ||
          saved?.soil_context?.soil_moisture != null
        );
        if (hasSavedMetrics) {
          applySoilResponse(saved);
          return;
        }
      }

      const res = await api.analyzeLand({
        latitude: fld.latitude,
        longitude: fld.longitude,
        location_name: fld.name || fld.location_name,
        area_hectares: fld.area_hectares || 1.0,
        field_id: fld.id,
        save_to_field: true
      });
      if (res?.soil_data_available && res.analysis_id == null) {
        throw new Error("Soil analysis completed but was not saved to the field history.");
      }
      applySoilResponse(res);
    } catch (err) {
      console.error("Failed to retrieve or persist field soil telemetry:", err);
      setErrorMsg(err.message || "Failed to query soil telemetry or reference profile for this field.");
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-teal-950/60 via-slate-900 to-slate-900 border border-teal-500/30 rounded-3xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <span className="text-xs font-bold text-teal-400 uppercase tracking-wider block mb-1">
              Integrated Soil Diagnosis & Agronomic Planning
            </span>
            <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-2">
              <Sprout className="w-8 h-8 text-teal-400" />
              <span>🌱 Crop & Soil Recovery Intelligence</span>
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 leading-relaxed">
              Synthesizes global ISRIC SoilGrids 250m telemetry and Open-Meteo Land Surface models with post-disaster soil remediation, contingency crop modeling, and certified seed selection.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {fields.length > 0 && (
              <div className="flex items-center space-x-2 bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-1.5">
                <MapPin className="w-4 h-4 text-teal-400" />
                <select
                  value={selectedField ? selectedField.id : ''}
                  onChange={(e) => {
                    const found = fields.find(f => f.id === Number(e.target.value));
                    if (found) setSelectedField(found);
                  }}
                  className="bg-transparent text-white text-xs font-semibold focus:outline-none cursor-pointer"
                >
                  {fields.map(f => (
                    <option key={f.id} value={f.id} className="bg-slate-900 text-white">
                      {f.name} ({f.location_name ? f.location_name.split(',')[0] : 'Farm'})
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => selectedField && fetchFieldSoilTelemetry(selectedField, { forceRefresh: true })}
                  disabled={analyzing}
                  title="Refresh Soil Telemetry"
                  className="p-1 text-slate-400 hover:text-teal-400 transition-colors disabled:opacity-50"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${analyzing ? 'animate-spin text-teal-400' : ''}`} />
                </button>
              </div>
            )}
            <button
              onClick={() => onNavigate && onNavigate('seeds')}
              className="px-4 py-2.5 rounded-xl bg-teal-500 hover:bg-teal-600 text-white font-bold text-xs shadow-lg shadow-teal-500/25 flex items-center space-x-2 transition-all"
            >
              <Sprout className="w-4 h-4" />
              <span>Screen Seeds in Seed AI</span>
            </button>
          </div>
        </div>
      </div>

      {/* Workflow Chain Banner: Disaster -> Soil -> Crop -> Seed */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 space-y-3">
        <span className="text-[11px] font-bold uppercase tracking-wider text-teal-400 block">
          Integrated Recovery Chain
        </span>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-3 bg-slate-950 rounded-2xl border border-slate-800 flex items-center space-x-3">
            <div className="w-8 h-8 rounded-xl bg-rose-500/10 text-rose-400 flex items-center justify-center font-bold text-xs">
              1
            </div>
            <div>
              <span className="text-xs font-bold text-white block">Disaster Event</span>
              <span className="text-[10px] text-slate-400">Flood / Silt Shock</span>
            </div>
          </div>
          <div className="p-3 bg-slate-950 rounded-2xl border border-teal-500/30 flex items-center space-x-3">
            <div className="w-8 h-8 rounded-xl bg-teal-500/20 text-teal-400 flex items-center justify-center font-bold text-xs">
              2
            </div>
            <div>
              <span className="text-xs font-bold text-teal-300 block">Soil Analysis</span>
              <span className="text-[10px] text-slate-400">pH, Moisture, EC</span>
            </div>
          </div>
          <div className="p-3 bg-slate-950 rounded-2xl border border-slate-800 flex items-center space-x-3">
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center font-bold text-xs">
              3
            </div>
            <div>
              <span className="text-xs font-bold text-white block">Crop Modeling</span>
              <span className="text-[10px] text-slate-400">Resilient Varieties</span>
            </div>
          </div>
          <div className="p-3 bg-slate-950 rounded-2xl border border-slate-800 flex items-center space-x-3">
            <div className="w-8 h-8 rounded-xl bg-cyan-500/10 text-cyan-400 flex items-center justify-center font-bold text-xs">
              4
            </div>
            <div>
              <span className="text-xs font-bold text-white block">Seed AI Quality</span>
              <span className="text-[10px] text-slate-400">Certified Purity Screening</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main 2-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Soil Health & Telemetry */}
        <div className="lg:col-span-6 space-y-6">
          <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-teal-400">
                  {soilData?.is_lab_tested ? "Laboratory Soil Health Card (0-15cm In-situ)" : "ISRIC SoilGrids & Open-Meteo Land Surface Telemetry"}
                </span>
                <h3 className="text-lg font-black text-white mt-0.5">
                  Soil Nutrients & Chemical Balance
                </h3>
              </div>
              <div className="flex items-center space-x-2">
                {soilData?.is_lab_tested && (
                  <span className="text-[10px] px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-bold flex items-center space-x-1">
                    <ShieldCheck className="w-3 h-3 text-emerald-400" />
                    <span>Lab Validated</span>
                  </span>
                )}
                {soilData?.data_origin === "wosis_context_profile" && (
                  <span className="text-[10px] px-2.5 py-1 rounded-full bg-blue-500/20 text-blue-300 border border-blue-500/30 font-bold">
                    WoSIS Context Profile
                  </span>
                )}
                {soilData?.data_origin === "regional_benchmark_profile" && (
                  <span className="text-[10px] px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30 font-bold">
                    Regional Benchmark Estimate
                  </span>
                )}
                <span className="text-xs px-2.5 py-1 rounded-full bg-teal-500/10 text-teal-300 border border-teal-500/20 font-bold">
                  {analyzing ? "Updating..." : (soilData?.condition || "Telemetry Incomplete")}
                </span>
              </div>
            </div>

            {/* Error or Loading Banner if analyzing */}
            {analyzing && (
              <div className="p-3 bg-teal-950/40 border border-teal-500/30 rounded-2xl flex items-center space-x-2 text-xs text-teal-300 animate-pulse">
                <RefreshCw className="w-4 h-4 animate-spin text-teal-400" />
                <span>Retrieving multi-source soil intelligence and agronomic recommendations...</span>
              </div>
            )}

            {errorMsg && !analyzing && (
              <div className="p-3 bg-amber-950/40 border border-amber-500/30 rounded-2xl flex items-center space-x-2 text-xs text-amber-300">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* 6 Metric Indicators */}
            {analyzing || loading ? (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 animate-pulse">
                {[...Array(6)].map((_, i) => (
                  <div key={i} className="p-3.5 bg-slate-950/60 border border-slate-800/80 rounded-2xl space-y-2">
                    <div className="h-2.5 bg-slate-800 rounded w-20"></div>
                    <div className="h-5 bg-slate-700/60 rounded w-16"></div>
                    <div className="h-2 bg-slate-800 rounded w-24"></div>
                  </div>
                ))}
              </div>
            ) : soilData && soilData.data_available !== false ? (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">Soil pH Reaction</span>
                  <span className="text-base font-bold text-white font-mono mt-0.5 block">
                    {soilData.ph != null ? soilData.ph : "—"}
                  </span>
                  <span className="text-[10px] text-teal-400">
                    {soilData.ph != null ? (soilData.ph >= 6.0 && soilData.ph <= 7.5 ? "Neutral (Optimal)" : (soilData.ph < 6.0 ? "Acidic" : "Alkaline")) : "Unavailable"}
                  </span>
                </div>
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">Volumetric Moisture</span>
                  <span className="text-base font-bold text-blue-400 font-mono mt-0.5 block">
                    {soilData.moisture != null ? `${soilData.moisture}%` : "—"}
                  </span>
                  <span className="text-[10px] text-slate-400">
                    {soilData.moisture != null ? "Open-Meteo (0-9cm)" : "Unmeasured"}
                  </span>
                </div>
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">{soilData.nitrogen_name}</span>
                  <span className="text-base font-bold text-emerald-400 font-mono mt-0.5 block">
                    {soilData.nitrogen != null ? `${soilData.nitrogen} ${soilData.nitrogen_unit}` : "—"}
                  </span>
                  <span className="text-[10px] text-amber-400">
                    {soilData.is_lab_tested
                      ? "Alkaline KMnO4 Lab"
                      : soilData.data_origin === "wosis_context_profile"
                      ? "WoSIS Regional Context"
                      : soilData.data_origin === "regional_benchmark_profile"
                      ? "Regional Benchmark"
                      : "SoilGrids Fine Earth N"}
                  </span>
                </div>
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">{soilData.phosphorus_name}</span>
                  <span className="text-base font-bold text-white font-mono mt-0.5 block">
                    {soilData.phosphorus != null ? `${soilData.phosphorus} ${soilData.phosphorus_unit}` : "—"}
                  </span>
                  <span className="text-[10px] text-slate-400">
                    {soilData.is_lab_tested
                      ? "Olsen / Bray P Lab"
                      : soilData.phosphorus != null
                      ? "Clay Pedotransfer Est."
                      : "Lab Testing Required"}
                  </span>
                </div>
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">{soilData.potassium_name}</span>
                  <span className="text-base font-bold text-white font-mono mt-0.5 block">
                    {soilData.potassium != null ? `${soilData.potassium} ${soilData.potassium_unit}` : "—"}
                  </span>
                  <span className="text-[10px] text-slate-400">
                    {soilData.is_lab_tested
                      ? "Neutral NH4OAc Lab"
                      : soilData.potassium != null
                      ? "Mineral Pedotransfer Est."
                      : "Lab Testing Required"}
                  </span>
                </div>
                <div className="p-3.5 bg-slate-950/80 border border-slate-800 rounded-2xl">
                  <span className="text-[10px] text-slate-400 block">Salinity (EC, Est.)</span>
                  <span className="text-base font-bold text-white font-mono mt-0.5 block">
                    {soilData.ec_salinity != null ? `${soilData.ec_salinity} dS/m` : "—"}
                  </span>
                  <span className="text-[10px] text-teal-400">
                    {soilData.is_lab_tested
                      ? "1:2 Conductivity Bridge"
                      : soilData.ec_salinity != null
                      ? "CEC Derived Est."
                      : "Lab Testing Required"}
                  </span>
                </div>
              </div>
            ) : (
              <div className="p-6 bg-slate-950/60 border border-slate-800 rounded-2xl text-center space-y-2">
                <AlertTriangle className="w-8 h-8 text-amber-400 mx-auto opacity-70" />
                <span className="text-xs font-bold text-slate-300 block">Soil Telemetry & Nutrients Unavailable</span>
                <p className="text-[11px] text-slate-400 max-w-sm mx-auto">
                  {errorMsg || soilData?.provider_message || "Direct physical laboratory measurements or satellite grid telemetry could not be resolved for this location. On-site field inspection or Soil Health Card sampling is recommended."}
                </p>
              </div>
            )}

            {/* Soil Health Card Recommendation */}
            {soilData && (
              <div className="p-4 bg-slate-950/60 border border-teal-500/30 rounded-2xl space-y-2">
                <span className="text-xs font-bold text-teal-300 flex items-center space-x-1.5">
                  <ShieldCheck className="w-4 h-4 text-teal-400" />
                  <span>{soilData.is_lab_tested ? "Laboratory Soil Health Card Direct Action" : "Agronomic Soil Advisory"}</span>
                </span>
                <p className="text-xs text-slate-300 leading-relaxed">
                  {soilData.recovery_status || "Soil health status optimal for seasonal cropping."}
                </p>
              </div>
            )}
          </div>

          {/* Fertilizer & Amendment Advisory */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white flex items-center space-x-2">
                <Droplets className="w-4 h-4 text-teal-400" />
                <span>Recommended Soil Amendments & Dosage</span>
              </h3>
              {soilData?.is_lab_tested ? (
                <span className="text-[10px] font-mono text-emerald-400 font-bold bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                  ICAR STCR Prescription
                </span>
              ) : (
                <span className="text-[10px] text-amber-400 font-bold bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                  General Restoration Advisory
                </span>
              )}
            </div>

            <div className="space-y-3">
              {fertilizers.length > 0 ? (
                fertilizers.map((fert, idx) => (
                  <div key={idx} className="p-3.5 bg-slate-950/70 border border-slate-800 rounded-2xl text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">{fert.name}</span>
                      <span className="font-mono text-teal-400 font-bold bg-teal-500/10 px-2 py-0.5 rounded">
                        {fert.dosage}
                      </span>
                    </div>
                    <p className="text-slate-400 text-[11px]">{fert.purpose}</p>
                    <span className="text-[10px] text-slate-500 block">Timing: {fert.application}</span>
                  </div>
                ))
              ) : (
                <div className="p-4 bg-slate-950/40 border border-slate-800 rounded-2xl text-center text-xs text-slate-400">
                  Select a field to view customized fertilizer doses.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Contingency Crop Modeling */}
        <div className="lg:col-span-6 space-y-6">
          <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
                  AgriGuard Crop Recommendation Engine
                </span>
                <h3 className="text-lg font-black text-white mt-0.5">
                  Top Recommended Resilient Crops
                </h3>
              </div>
              <span className="text-xs text-slate-400">
                Sorted by Climate Suitability
              </span>
            </div>

            <div className="space-y-4">
              {crops.length > 0 ? (
                crops.map((c, idx) => (
                  <div
                    key={idx}
                    className="p-4 bg-slate-950/80 border border-slate-800 hover:border-emerald-500/40 rounded-2xl space-y-2 transition-all shadow-md"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-white">{c.crop_name}</span>
                      <div className="flex items-center space-x-1.5">
                        <span className="text-xs font-mono font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-lg">
                          {c.suitability_score}% Match
                        </span>
                      </div>
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">
                      {c.reason}
                    </p>

                    <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-[11px] text-slate-400">
                      <span>Water Requirement: <strong className="text-slate-300">{c.water_need}</strong></span>
                      <span>Duration: <strong className="text-slate-300">{c.growth_duration}</strong></span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-8 bg-slate-950/40 border border-slate-800 rounded-2xl text-center space-y-2">
                  <Sprout className="w-8 h-8 text-slate-600 mx-auto" />
                  <span className="text-xs font-bold text-slate-400 block">No Crop Recommendations Loaded</span>
                  <p className="text-[11px] text-slate-500">
                    Select a registered field with valid telemetry to run crop suitability modeling.
                  </p>
                </div>
              )}
            </div>

            <div className="p-4 bg-slate-950/60 border border-emerald-500/30 rounded-2xl flex items-center justify-between">
              <div className="text-xs">
                <span className="font-bold text-white block">Ready to sow replacement seed stock?</span>
                <span className="text-slate-400">Screen seed purity, germination index, and authenticity.</span>
              </div>
              <button
                onClick={() => onNavigate && onNavigate('seeds')}
                className="px-3.5 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs flex items-center space-x-1.5 transition-all shrink-0 ml-3"
              >
                <span>Open Seed AI</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
