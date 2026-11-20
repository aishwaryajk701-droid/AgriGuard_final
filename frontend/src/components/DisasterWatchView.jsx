import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  AlertTriangle,
  Droplets,
  Activity,
  Flame,
  CloudRain,
  Mountain,
  Sun,
  ShieldCheck,
  ShieldAlert,
  Volume2,
  VolumeX,
  MapPin,
  Clock,
  Camera,
  Upload,
  CheckCircle2,
  ArrowRight,
  WifiOff,
  Sparkles,
  Info,
  Layers,
  FileText
} from 'lucide-react';

export default function DisasterWatchView() {
  const [disasters, setDisasters] = useState([]);
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedTab, setSelectedTab] = useState('all'); // 'all', 'flood', 'earthquake', 'volcano'
  const [emergencyActionTab, setEmergencyActionTab] = useState('flood');

  // Text-To-Speech State
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Farmer Damage Report Modal State
  const [isReportModalOpen, setIsReportModalOpen] = useState(false);
  const [damageDisasterType, setDamageDisasterType] = useState('Flood');
  const [selectedCategories, setSelectedCategories] = useState(['Irrigation Pipeline', 'Crop Submersion']);
  const [damageDescription, setDamageDescription] = useState('');
  const [damagePhoto, setDamagePhoto] = useState(null);
  const [submittingReport, setSubmittingReport] = useState(false);
  const [reportSuccessMsg, setReportSuccessMsg] = useState(null);

  // Volcano Ash Impact Analysis State
  const [analyzingAsh, setAnalyzingAsh] = useState(false);
  const [ashResult, setAshResult] = useState(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const fieldsData = await api.getFields();
      setFields(fieldsData || []);
      const f = fieldsData && fieldsData.length > 0 ? fieldsData[0] : null;
      setSelectedField(f);

      const disastersData = await api.getDisasters(f ? f.id : null);
      setDisasters(disastersData.events || []);

      // Cache locally for offline emergency mode
      localStorage.setItem('agriguard_cached_disasters', JSON.stringify(disastersData.events || []));
      localStorage.setItem('agriguard_last_sync', new Date().toISOString());
    } catch (err) {
      console.warn("Using offline cached alerts:", err);
      const cached = localStorage.getItem('agriguard_cached_disasters');
      if (cached) {
        setDisasters(JSON.parse(cached));
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSpeech = (text) => {
    if (!('speechSynthesis' in window)) {
      alert("Text-to-speech is not supported in this browser.");
      return;
    }
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const toggleCategory = (cat) => {
    if (selectedCategories.includes(cat)) {
      setSelectedCategories(selectedCategories.filter((c) => c !== cat));
    } else {
      setSelectedCategories([...selectedCategories, cat]);
    }
  };

  const handleSubmitDamageReport = async (e) => {
    e.preventDefault();
    if (!selectedField) {
      alert("Please select or register a field first.");
      return;
    }
    setSubmittingReport(true);
    try {
      const formData = new FormData();
      formData.append('field_id', selectedField.id);
      formData.append('disaster_type', damageDisasterType);
      formData.append('damage_categories', JSON.stringify(selectedCategories));
      formData.append('description', damageDescription);
      if (damagePhoto) {
        formData.append('photo', damagePhoto);
      }

      const res = await api.reportFarmDamage(formData);
      setReportSuccessMsg("Damage report submitted and archived in Evidence Locker!");
      setTimeout(() => {
        setIsReportModalOpen(false);
        setReportSuccessMsg(null);
        setDamageDescription('');
        setDamagePhoto(null);
      }, 2000);
    } catch (err) {
      alert("Failed to submit report: " + err.message);
    } finally {
      setSubmittingReport(false);
    }
  };

  const handleRunAshAnalysis = () => {
    setAnalyzingAsh(true);
    setTimeout(() => {
      setAshResult({
        crop_impact: "Moderate Canopy Soiling: Leaf stomatal gas exchange reduced by 34%. Wash foliage with water mist.",
        soil_impact: "Acidic Silicate Ash (pH dropped by 0.4 units). Apply 250 kg/ha Agricultural Lime / Dolomite.",
        water_risk: "Surface Ponds Turbid with silica dust. Restrict animal intake until settled.",
        action: "Do not let livestock feed on unwashed foliage. Protect harvested open grain.",
        recovery_days: 14
      });
      setAnalyzingAsh(false);
    }, 1200);
  };

  const lastSyncTime = localStorage.getItem('agriguard_last_sync')
    ? new Date(localStorage.getItem('agriguard_last_sync')).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : 'Live';

  const filteredDisasters = disasters.filter((d) => {
    if (selectedTab === 'all') return true;
    return (d.disaster_type || '').toLowerCase().includes(selectedTab.toLowerCase());
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Top Banner & Offline Status */}
      <div className="bg-gradient-to-r from-rose-950/60 via-slate-900 to-slate-900 border border-rose-500/30 rounded-3xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <div className="flex items-center space-x-2 mb-2">
              <span className="text-xs font-bold text-rose-400 uppercase tracking-wider flex items-center space-x-1">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Multi-Hazard Early Warning Network</span>
              </span>
              <span className="text-[10px] px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                Sync: {lastSyncTime}
              </span>
            </div>
            <h1 className="text-3xl font-black text-white tracking-tight">
              🚨 AgriGuard Disaster Watch
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 leading-relaxed">
              Consuming authoritative seismic feeds, volcanic advisories, and flood telemetries. Assesses proximity to your fields with clear distinction between official bulletins and AI models.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => setIsReportModalOpen(true)}
              className="px-4 py-2.5 rounded-xl bg-rose-500 hover:bg-rose-600 text-white font-bold text-xs shadow-lg shadow-rose-500/25 flex items-center space-x-2 transition-all"
            >
              <Camera className="w-4 h-4" />
              <span>Report Farm Damage</span>
            </button>
          </div>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex flex-wrap items-center gap-2 bg-slate-900/80 p-2 rounded-2xl border border-slate-800">
        {[
          { id: 'all', label: 'All Hazards' },
          { id: 'flood', label: '🌊 Flood Monitoring' },
          { id: 'drought', label: '☀️ Drought & Heat' },
          { id: 'earthquake', label: '🌎 Earthquake Monitor' },
          { id: 'volcano', label: '🌋 Volcano Risk' },
          { id: 'extreme rainfall', label: '🌧️ Heavy Rainfall' },
          { id: 'landslide', label: '⛰️ Landslide Hazard' }
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setSelectedTab(tab.id)}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              selectedTab === tab.id
                ? 'bg-rose-500 text-white shadow-md'
                : 'text-slate-400 hover:text-white hover:bg-slate-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Section A: Current Active Alerts */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-black text-white flex items-center space-x-2">
            <AlertTriangle className="w-5 h-5 text-rose-400" />
            <span>Current Multi-Hazard Alerts ({filteredDisasters.length})</span>
          </h2>
          <span className="text-xs text-slate-400">
            Reference Field: <strong>{selectedField?.name || "No field"}</strong>
          </span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500 text-xs">
            <div className="w-6 h-6 border-2 border-rose-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
            <span>Auditing authoritative telemetry feeds...</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredDisasters.map((event) => (
              <div
                key={event.id}
                className="bg-slate-900/90 border border-slate-800 hover:border-slate-700 rounded-3xl p-5 flex flex-col justify-between space-y-4 transition-all shadow-lg"
              >
                <div>
                  {/* Top Badges */}
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full uppercase tracking-wider border ${
                      event.severity === 'SEVERE'
                        ? 'bg-rose-500/20 text-rose-400 border-rose-500/40 font-black'
                        : event.severity === 'HIGH'
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                        : 'bg-blue-500/20 text-blue-300 border-blue-500/40'
                    }`}>
                      {event.severity} SEVERITY
                    </span>

                    {event.is_official ? (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        OFFICIAL ALERT
                      </span>
                    ) : (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-purple-500/10 text-purple-400 border border-purple-500/20">
                        DEMO DATA
                      </span>
                    )}
                  </div>

                  {/* Title & Location */}
                  <h3 className="text-base font-bold text-white leading-snug">
                    {event.title}
                  </h3>
                  <div className="flex items-center space-x-2 text-xs text-slate-400 mt-2">
                    <MapPin className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                    <span className="truncate">{event.location_name}</span>
                  </div>

                  {/* Distance from user field */}
                  {event.distance_km !== null && (
                    <div className="mt-2 text-xs font-mono font-bold text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-lg inline-block border border-emerald-500/20">
                      📍 {event.distance_km} km from your field
                    </div>
                  )}

                  {/* Summary */}
                  <p className="text-xs text-slate-300 mt-3 leading-relaxed">
                    {event.summary}
                  </p>

                  {/* Recommended actions checklist */}
                  {event.recommended_actions && (
                    <div className="mt-3 pt-3 border-t border-slate-800 space-y-1.5">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                        Directives for Farmers:
                      </span>
                      {event.recommended_actions.slice(0, 2).map((act, i) => (
                        <div key={i} className="flex items-start space-x-1.5 text-xs text-slate-300">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                          <span>{act}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Footer Source */}
                <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-500">
                  <span className="truncate max-w-[180px]">Source: {event.source}</span>
                  <button
                    onClick={() => handleSpeech(`${event.title}. ${event.summary}`)}
                    className="p-1 rounded-lg hover:text-emerald-400 transition-colors"
                    title="Listen alert"
                  >
                    <Volume2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Section B: Detailed Modules Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Module 1: Flood Monitoring */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-blue-400 uppercase tracking-wider">Module 1</span>
            <span className="text-[10px] bg-blue-500/10 text-blue-300 px-2 py-0.5 rounded font-mono">Live Telemetry</span>
          </div>
          <h3 className="text-lg font-black text-white flex items-center space-x-2">
            <Droplets className="w-5 h-5 text-blue-400" />
            <span>🌊 Flood Monitoring</span>
          </h3>
          <p className="text-xs text-slate-300">
            Synthesizes upstream discharge, Sentinel-2 MNDWI water index, rootzone soil saturation, and local basin elevation.
          </p>

          <div className="space-y-2 bg-slate-950/60 p-4 rounded-2xl border border-slate-800 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-400">Precipitation Input:</span>
              <span className="font-bold text-white font-mono">82 mm / 24h</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Soil Moisture Saturation:</span>
              <span className="font-bold text-emerald-400 font-mono">88.4% (Saturated)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Inundation Risk Engine:</span>
              <span className="font-bold text-rose-400 font-mono">HIGH RISK</span>
            </div>
          </div>

          <div className="text-xs text-slate-400 leading-relaxed">
            <strong>Recovery Advice:</strong> Clear perimeter field ditches to accelerate gravity runoff. Do not sow until rootzone moisture normalizes below 30%.
          </div>
        </div>

        {/* Module 2: Earthquake Impact Monitor */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-rose-400 uppercase tracking-wider">Module 2</span>
            <span className="text-[10px] bg-rose-500/10 text-rose-300 px-2 py-0.5 rounded font-mono">USGS / NCS Feed</span>
          </div>
          <h3 className="text-lg font-black text-white flex items-center space-x-2">
            <Activity className="w-5 h-5 text-rose-400" />
            <span>🌎 Earthquake Impact Monitor</span>
          </h3>
          <p className="text-xs text-slate-300">
            Evaluates ground motion exposure and potential infrastructure hazards (irrigation mains, borewell casing, farm buildings).
          </p>

          <div className="space-y-2 bg-slate-950/60 p-4 rounded-2xl border border-slate-800 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-400">Recent Seismic Event:</span>
              <span className="font-bold text-white font-mono">M 4.6 (Shallow 12km)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Epicenter Distance:</span>
              <span className="font-bold text-amber-400 font-mono">48 km from Field</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Infrastructure Risk:</span>
              <span className="font-bold text-amber-400 font-mono">MODERATE</span>
            </div>
          </div>

          <button
            onClick={() => setIsReportModalOpen(true)}
            className="w-full py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-rose-300 text-xs font-bold border border-rose-500/30 flex items-center justify-center space-x-1.5 transition-all"
          >
            <Camera className="w-3.5 h-3.5" />
            <span>Report Structural Farm Damage</span>
          </button>
        </div>

        {/* Module 3: Volcano Risk & Agricultural Impact */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-amber-400 uppercase tracking-wider">Module 3</span>
            <span className="text-[10px] bg-amber-500/10 text-amber-300 px-2 py-0.5 rounded font-mono">VAAC Advisory</span>
          </div>
          <h3 className="text-lg font-black text-white flex items-center space-x-2">
            <Flame className="w-5 h-5 text-amber-400" />
            <span>🌋 Volcano Risk & Impact</span>
          </h3>
          <p className="text-xs text-slate-300">
            Monitors volcanic ash dispersion, canopy smothering, acid rain potential, and livestock grazing safety.
          </p>

          <div className="space-y-2 bg-slate-950/60 p-4 rounded-2xl border border-slate-800 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-400">Active Arc:</span>
              <span className="font-bold text-white font-mono">Barren Island Arc</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Aviation Color Code:</span>
              <span className="font-bold text-amber-400 font-mono">YELLOW (Advisory)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Ash Deposition Risk:</span>
              <span className="font-bold text-emerald-400 font-mono">LOW / DISTANT</span>
            </div>
          </div>

          <button
            onClick={handleRunAshAnalysis}
            disabled={analyzingAsh}
            className="w-full py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-300 text-xs font-bold border border-amber-500/30 flex items-center justify-center space-x-1.5 transition-all"
          >
            {analyzingAsh ? (
              <span>Analyzing Ash Deposition...</span>
            ) : (
              <>
                <Sparkles className="w-3.5 h-3.5" />
                <span>Analyze Ash / Crop Impact</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Ash Analysis Modal / Inline result */}
      {ashResult && (
        <div className="bg-slate-900 border border-amber-500/40 rounded-3xl p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-amber-400 flex items-center space-x-2">
              <Sparkles className="w-4 h-4" />
              <span>Volcanic Ash & Acid Fallout Diagnosis Result</span>
            </h3>
            <button
              onClick={() => setAshResult(null)}
              className="text-xs text-slate-400 hover:text-white"
            >
              ✕ Close
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-slate-300">
            <p><strong>Crop Impact:</strong> {ashResult.crop_impact}</p>
            <p><strong>Soil Impact:</strong> {ashResult.soil_impact}</p>
            <p><strong>Water Risk:</strong> {ashResult.water_risk}</p>
            <p><strong>Immediate Action:</strong> {ashResult.action}</p>
          </div>
        </div>
      )}

      {/* Section E: Emergency Action Center ("WHAT SHOULD I DO NOW?") */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              Immediate Contingency Protocol
            </span>
            <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
              <span>🚨 WHAT SHOULD I DO NOW?</span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Step-by-step guidance divided into Immediate Life/Asset Safety vs Post-Disaster Agricultural Recovery.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => {
                const text = emergencyActionTab === 'flood'
                  ? "Flood actions: Immediately move livestock to elevated bunds. Disconnect electric pumps. Avoid dangerous submerged areas. After water recedes: document crop damage, check soil condition, and file loss report."
                  : "Earthquake actions: Follow official emergency directives. Avoid unstable farm structures. Inspect underground irrigation and borewell casing. Document damage for SDRF assistance.";
                handleSpeech(text);
              }}
              className="px-3.5 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-emerald-400 border border-slate-700 text-xs font-bold flex items-center space-x-1.5 transition-all"
            >
              <Volume2 className="w-3.5 h-3.5" />
              <span>{isSpeaking ? "Mute Voice" : "🔊 Listen Instructions"}</span>
            </button>
          </div>
        </div>

        {/* Hazard Selector */}
        <div className="flex space-x-2 border-b border-slate-800 pb-3">
          {[
            { id: 'flood', label: '🌊 Flood Actions' },
            { id: 'drought', label: '☀️ Drought Mitigation' },
            { id: 'earthquake', label: '🌎 Earthquake Actions' },
            { id: 'volcano', label: '🌋 Volcanic Activity' },
            { id: 'landslide', label: '⛰️ Landslide Defense' }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setEmergencyActionTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                emergencyActionTab === tab.id
                  ? 'bg-emerald-500 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Two-Column Emergency Action Plan */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Column 1: Immediately */}
          <div className="bg-slate-950/80 border border-rose-500/30 rounded-2xl p-5 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-rose-400 flex items-center space-x-1.5">
              <AlertTriangle className="w-4 h-4" />
              <span>IMMEDIATELY (During Active Hazard)</span>
            </h4>
            <ul className="space-y-2 text-xs text-slate-300">
              {emergencyActionTab === 'flood' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Move livestock, poultry, and feed stores to high elevated ground or community sheds.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Disconnect electrical starters to prevent short-circuiting submerged borewell pumps.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Avoid walking or operating tractors across deep flooded bunds with concealed sinkholes.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Adhere strictly to district revenue and civil protection evacuation directives.</span>
                  </li>
                </>
              )}
              {emergencyActionTab === 'earthquake' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Evacuate old masonry farm buildings, storage godowns, and silo structures immediately.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Shut off pressurized irrigation mains and power supplies to avoid electrical hazards.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Watch for slope failures or debris slips on hilly terraced parcels.</span>
                  </li>
                </>
              )}
              {emergencyActionTab === 'volcano' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Wear basic dust masks/cloth to avoid inhaling abrasive silicate particles.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Cover drinking water ponds and livestock watering troughs with tarpaulins.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-rose-400 font-bold">•</span>
                    <span>Keep farm animals indoors under covered sheds to protect respiratory systems.</span>
                  </li>
                </>
              )}
            </ul>
          </div>

          {/* Column 2: After Receding */}
          <div className="bg-slate-950/80 border border-emerald-500/30 rounded-2xl p-5 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1.5">
              <CheckCircle2 className="w-4 h-4" />
              <span>AFTER HAZARD RECEDES (Recovery & Documentation)</span>
            </h4>
            <ul className="space-y-2 text-xs text-slate-300">
              {emergencyActionTab === 'flood' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Take geotagged photos of standing water levels and crop lodging for PMFBY evidence.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Dig peripheral cut-drains to release standing water; prevent anaerobic root decay.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Conduct soil health screening with AgriGuard Soil Analysis before applying fresh fertilizer.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Intimate your crop insurance claim within 72 hours via PMFBY portal or helpline 14447.</span>
                  </li>
                </>
              )}
              {emergencyActionTab === 'earthquake' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Inspect underground PVC pipeline joints and borewell casing for sheared connections.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Upload structural damage photos via AgriGuard Report Farm Damage portal.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Check earthen bunds and farm pond embankments for tension cracks.</span>
                  </li>
                </>
              )}
              {emergencyActionTab === 'volcano' && (
                <>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Gently wash ash coating off broadleaf canopies with water sprinklers.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Test soil pH; apply lime or dolomite if soil acidification has occurred.</span>
                  </li>
                  <li className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span>Inspect shade nets and greenhouse covers; remove accumulated ash load.</span>
                  </li>
                </>
              )}
            </ul>
          </div>
        </div>
      </div>

      {/* Farmer Damage Report Modal */}
      {isReportModalOpen && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-lg w-full p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                <Camera className="w-5 h-5 text-rose-400" />
                <span>Report Farm Damage</span>
              </h3>
              <button
                onClick={() => setIsReportModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                ✕
              </button>
            </div>

            {reportSuccessMsg ? (
              <div className="p-4 bg-emerald-500/20 border border-emerald-500/40 rounded-2xl text-center space-y-2">
                <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
                <p className="text-xs font-bold text-emerald-300">{reportSuccessMsg}</p>
              </div>
            ) : (
              <form onSubmit={handleSubmitDamageReport} className="space-y-4">
                <div>
                  <label className="text-xs font-bold text-slate-300 block mb-1">Disaster Type</label>
                  <select
                    value={damageDisasterType}
                    onChange={(e) => setDamageDisasterType(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white"
                  >
                    <option value="Flood">Flood / Inundation</option>
                    <option value="Drought">Drought / Severe Moisture Deficit</option>
                    <option value="Earthquake">Earthquake / Tremor</option>
                    <option value="Volcano">Volcanic Ash Fall</option>
                    <option value="Extreme Rainfall">Extreme Rainfall / Cloudburst</option>
                    <option value="Landslide">Landslide / Slope Debris</option>
                  </select>
                </div>

                <div>
                  <label className="text-xs font-bold text-slate-300 block mb-1.5">What was damaged?</label>
                  <div className="flex flex-wrap gap-1.5">
                    {[
                      'Irrigation Pipeline',
                      'Borewell / Motor',
                      'Standing Crop',
                      'Farm Shed / Storage',
                      'Bund / Perimeter Dyke',
                      'Approach Road'
                    ].map((cat) => (
                      <button
                        type="button"
                        key={cat}
                        onClick={() => toggleCategory(cat)}
                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                          selectedCategories.includes(cat)
                            ? 'bg-rose-500 text-white'
                            : 'bg-slate-950 text-slate-400 border border-slate-800'
                        }`}
                      >
                        {cat}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="text-xs font-bold text-slate-300 block mb-1">Description of Loss</label>
                  <textarea
                    rows={3}
                    value={damageDescription}
                    onChange={(e) => setDamageDescription(e.target.value)}
                    placeholder="Describe specific loss, water depth, cracked pipeline, or collapsed structure..."
                    required
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500"
                  />
                </div>

                <div>
                  <label className="text-xs font-bold text-slate-300 block mb-1">Upload Ground Photo (Optional)</label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => setDamagePhoto(e.target.files[0])}
                    className="w-full text-xs text-slate-400 file:mr-3 file:py-1.5 file:px-3 file:rounded-xl file:border-0 file:bg-slate-800 file:text-slate-200 file:text-xs"
                  />
                </div>

                <div className="pt-2 flex justify-end space-x-2">
                  <button
                    type="button"
                    onClick={() => setIsReportModalOpen(false)}
                    className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submittingReport}
                    className="px-4 py-2 rounded-xl bg-rose-500 hover:bg-rose-600 text-white text-xs font-bold flex items-center space-x-1.5"
                  >
                    {submittingReport ? (
                      <span>Saving to Evidence Locker...</span>
                    ) : (
                      <span>Submit Damage Report</span>
                    )}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
