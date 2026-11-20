import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import DisasterDamageReportModal from './DisasterDamageReportModal';
import {
  Building,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  ExternalLink,
  FileText,
  Search,
  Filter,
  CreditCard,
  Droplets,
  HeartPulse,
  Coins,
  Sprout,
  HelpCircle,
  Sparkles,
  Info,
  Phone,
  Layers,
  Sun
} from 'lucide-react';

export const INDIAN_STATES_LIST = [
  "All India (All States & UTs)",
  "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
  "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
  "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
  "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
  "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
  "Uttar Pradesh", "Uttarakhand", "West Bengal",
  "Andaman & Nicobar Islands", "Chandigarh", "Dadra & Nagar Haveli and Daman & Diu",
  "Delhi", "Jammu & Kashmir", "Ladakh", "Lakshadweep", "Puducherry"
];

export const HAZARD_FILTER_LIST = [
  { id: 'ALL', label: 'All Hazards & Anomalies' },
  { id: 'Flood', label: '🌊 Flood & Inundation' },
  { id: 'Cyclone', label: '🌀 Cyclone & Storm Surge' },
  { id: 'Drought', label: '☀️ Drought & Dry Spell' },
  { id: 'Hailstorm', label: '❄️ Hailstorm & Frost' },
  { id: 'Extreme Rainfall', label: '🌧️ Heavy Rain & Cloudburst' },
  { id: 'Soil Salinity', label: '🧂 Soil Salinity & Silt' },
  { id: 'Landslide', label: '🪨 Landslide & Debris Flow' },
  { id: 'Pest Outbreak', label: '🐛 Pest Outbreak' }
];

export const LAND_SIZE_LIST = [
  { id: 'ALL', label: 'All Landholding Sizes' },
  { id: 'Marginal', label: 'Marginal Farmers (< 1 ha / 2.5 acres)' },
  { id: 'Small', label: 'Small Farmers (1 - 2 ha / 2.5 - 5 acres)' },
  { id: 'Medium', label: 'Medium / Large (> 2 ha / > 5 acres)' },
  { id: 'Tenant', label: 'Tenant Cultivator / Sharecropper' }
];

export default function GovernmentSupportView({ initialFilters = {} }) {
  const [viewTab, setViewTab] = useState('explore'); // 'explore' | 'my-applications'
  const [schemes, setSchemes] = useState([]);
  const [selectedSchemeCode] = useState(() => (
    String(
      initialFilters?.schemeCode ||
      initialFilters?.scheme_code ||
      localStorage.getItem('agriguard_selected_scheme_code') ||
      ''
    ).trim().toUpperCase()
  ));
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [myApplications, setMyApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [selectedState, setSelectedState] = useState('All India (All States & UTs)');
  const [selectedHazard, setSelectedHazard] = useState('ALL');
  const [selectedLandSize, setSelectedLandSize] = useState('ALL');
  const [scopeFilter, setScopeFilter] = useState('ALL'); // 'ALL' | 'CENTRAL' | 'STATE' | 'UT'

  // 3-Step Interactive Decision Flow State
  const [step1Disaster, setStep1Disaster] = useState(initialFilters?.disaster || 'Flood');
  const [step2Asset, setStep2Asset] = useState('Standing Crop');
  const [step3Insurance, setStep3Insurance] = useState('Yes');
  const [recommendations, setRecommendations] = useState(null);
  const [evaluating, setEvaluating] = useState(false);
  const recommendationRequestRef = useRef(0);

  // Damage Report Modal
  const [damageReportData, setDamageReportData] = useState(null);
  const [loadingReport, setLoadingReport] = useState(false);

  // Scheme Modal & Apply Modal
  const [activeSchemeModal, setActiveSchemeModal] = useState(null);
  const [applyingScheme, setApplyingScheme] = useState(null);
  const [applyForm, setApplyForm] = useState({
    field_id: '',
    applicant_phone: '',
    disaster_type: 'Flood',
    claim_amount_inr: '',
    description: ''
  });
  const [submittingApp, setSubmittingApp] = useState(false);
  const [appSuccessMsg, setAppSuccessMsg] = useState('');

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!selectedSchemeCode || loading) return;
    const selectedCard = document.getElementById(`gov-scheme-${selectedSchemeCode}`);
    selectedCard?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    localStorage.removeItem('agriguard_selected_scheme_code');
  }, [loading, schemes, selectedSchemeCode]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [schemesRes, fieldsRes, appsRes] = await Promise.all([
        api.getGovernmentSchemes(),
        api.getFields(),
        api.getMySchemeApplications()
      ]);
      setSchemes(schemesRes.schemes || []);
      setFields(fieldsRes || []);
      setMyApplications(appsRes || []);
      const f = fieldsRes && fieldsRes.length > 0 ? fieldsRes[0] : null;
      setSelectedField(f);
      if (f) {
        setApplyForm(prev => ({ ...prev, field_id: f.id }));
      }

      if (f?.boundary_geojson) {
        const requestId = recommendationRequestRef.current;
        const geometry = typeof f.boundary_geojson === 'string'
          ? JSON.parse(f.boundary_geojson)
          : f.boundary_geojson;
        api.analyzeDrawnPolygon(geometry)
          .then(async (analysis) => {
            if (requestId !== recommendationRequestRef.current) return;
            await api.createFieldAnalysis(f.id, analysis);
            if (requestId !== recommendationRequestRef.current) return;
            const matched = analysis.schemes || {};
            const hazard = matched.hazards?.[0];
            if (hazard) setStep1Disaster(hazard);
            if (analysis.location?.state_name) setSelectedState(analysis.location.state_name);
            setRecommendations({
              recommendations_count: (matched.apply_schemes || []).length,
              recommendations: (matched.apply_schemes || []).map((scheme) => ({
                scheme,
                match_reason: scheme.why_relevant || `Matched to detected ${hazard || 'hazard'} and the field region.`,
                priority: 'HIGH'
              })),
              statutory_disclaimer: matched.show_apply_relief_button
                ? "Automated matching is advisory. Confirm eligibility and apply through the official scheme authority."
                : "No configured anomaly threshold was met for this polygon; no scheme eligibility is inferred."
            });
          })
          .catch((err) => console.error("Live polygon scheme filtering failed:", err));
      } else {
        runRecommendation(initialFilters?.disaster || 'Flood', 'Standing Crop', 'Yes');
      }
    } catch (err) {
      console.error("Error loading government schemes:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleApplySchemeSubmit = async (e) => {
    e.preventDefault();
    if (!applyingScheme) return;
    setSubmittingApp(true);
    setAppSuccessMsg('');
    try {
      const payload = {
        scheme_code: applyingScheme.scheme_code,
        scheme_name: applyingScheme.scheme_name,
        field_id: applyForm.field_id ? parseInt(applyForm.field_id) : (selectedField?.id || null),
        applicant_phone: applyForm.applicant_phone,
        disaster_type: applyForm.disaster_type,
        claim_amount_inr: applyForm.claim_amount_inr ? parseFloat(applyForm.claim_amount_inr) : 0,
        description: applyForm.description
      };
      const res = await api.submitSchemeApplication(payload);
      setAppSuccessMsg(res.message || 'Application submitted successfully.');
      setApplyingScheme(null);
      // Reload applications list
      const freshApps = await api.getMySchemeApplications();
      setMyApplications(freshApps || []);
      setViewTab('my-applications');
    } catch (err) {
      alert("Failed to submit scheme application: " + err.message);
    } finally {
      setSubmittingApp(false);
    }
  };

  const runRecommendation = async (disaster, asset, insurance, state = selectedState) => {
    const requestId = ++recommendationRequestRef.current;
    setEvaluating(true);
    try {
      const res = await api.recommendGovernmentSupport({
        disaster_type: disaster,
        affected_asset: asset,
        insurance_status: insurance,
        state_name: state === 'All India (All States & UTs)' ? 'All States' : state,
        damage_type: "Localized Inundation / Submersion"
      });
      if (requestId === recommendationRequestRef.current) setRecommendations(res);
    } catch (err) {
      console.error("Recommendation error:", err);
    } finally {
      setEvaluating(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!selectedField) {
      alert("Please register or select a field first.");
      return;
    }
    setLoadingReport(true);
    try {
      const report = await api.getDamageReport(selectedField.id, step1Disaster);
      setDamageReportData(report);
    } catch (err) {
      alert("Failed to build report: " + err.message);
    } finally {
      setLoadingReport(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-emerald-950/60 via-slate-900 to-slate-900 border border-emerald-500/30 rounded-3xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider block mb-1">
              AgriGuard Welfare & Recovery Advisory
            </span>
            <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-2">
              <Building className="w-8 h-8 text-emerald-400" />
              <span>🏛 Government Support & Scheme Advisory</span>
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 leading-relaxed">
              Discover potentially applicable central and state disaster relief schemes (PMFBY, SDRF, NDRF, KCC, Soil Health Card) based on your affected assets and crop insurance status.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleGenerateReport}
              disabled={loadingReport}
              className="px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs shadow-lg shadow-emerald-500/25 flex items-center space-x-2 transition-all"
            >
              <FileText className="w-4 h-4" />
              <span>{loadingReport ? "Generating Packet..." : "Generate Official Damage Report"}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Subtab Navigation: Explore Schemes vs My Submitted Applications */}
      <div className="flex border-b border-slate-800 pb-3 gap-2">
        <button
          onClick={() => setViewTab('explore')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
            viewTab === 'explore'
              ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/20 font-black'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <Building className="w-4 h-4" />
          <span>🏛 Discover Official Schemes & Advisory</span>
        </button>

        <button
          onClick={() => setViewTab('my-applications')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
            viewTab === 'my-applications'
              ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/20 font-black'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>📋 My Submitted Applications & Claims ({myApplications.length})</span>
        </button>
      </div>

      {/* SUCCESS NOTICE */}
      {appSuccessMsg && (
        <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{appSuccessMsg}</span>
          </div>
          <button onClick={() => setAppSuccessMsg('')} className="text-emerald-400 hover:text-white text-xs">✕</button>
        </div>
      )}

      {/* VIEW 1: MY SUBMITTED APPLICATIONS */}
      {viewTab === 'my-applications' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div>
              <h2 className="text-xl font-black text-white flex items-center space-x-2">
                <FileText className="w-5 h-5 text-emerald-400" />
                <span>My Submitted Relief & Scheme Applications</span>
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Track status updates and official administrative comments for relief claims registered under your account.
              </p>
            </div>
          </div>

          {myApplications.length === 0 ? (
            <div className="py-16 text-center space-y-3">
              <Building className="w-10 h-10 text-slate-600 mx-auto" />
              <h3 className="text-sm font-bold text-slate-300">No applications submitted yet</h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto">
                Discover applicable schemes in the Discover tab and submit an online relief claim for your registered farm field.
              </p>
              <button
                onClick={() => setViewTab('explore')}
                className="px-4 py-2 rounded-xl bg-emerald-500 text-white font-bold text-xs"
              >
                Browse Available Schemes
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Tracking Reference</th>
                    <th className="py-3 px-4">Scheme Name</th>
                    <th className="py-3 px-4">Associated Field</th>
                    <th className="py-3 px-4">Disaster & Loss Claim</th>
                    <th className="py-3 px-4">Review Status</th>
                    <th className="py-3 px-4">Official Admin Notes</th>
                    <th className="py-3 px-4">Submitted Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {myApplications.map((app) => (
                    <tr key={app.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4 font-mono font-bold text-amber-400">
                        {app.application_reference}
                      </td>
                      <td className="py-3.5 px-4">
                        <strong className="text-white block">{app.scheme_name}</strong>
                        <span className="text-[10px] text-slate-500 font-mono">{app.scheme_code}</span>
                      </td>
                      <td className="py-3.5 px-4 text-slate-300 font-medium">
                        {app.field_name || 'General Holding'}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="text-slate-300 font-bold block">{app.disaster_type}</span>
                        {app.claim_amount_inr != null && Number(app.claim_amount_inr) > 0 && (
                          <span className="text-emerald-400 font-mono text-[11px] block font-bold">
                            ₹{Number(app.claim_amount_inr).toLocaleString('en-IN')}
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider inline-flex items-center space-x-1 border ${
                          app.status === 'APPROVED'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : app.status === 'REJECTED'
                            ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                            : app.status === 'DOCUMENTS_REQUESTED'
                            ? 'bg-purple-500/15 text-purple-300 border-purple-500/30'
                            : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                        }`}>
                          <span>{app.status}</span>
                        </span>
                      </td>
                      <td className="py-3.5 px-4 max-w-xs">
                        <p className="text-[11px] text-slate-300 bg-slate-950/60 p-2 rounded-lg border border-slate-800">
                          {app.admin_notes || 'Under review by Agricultural Officer.'}
                        </p>
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-400 text-[11px]">
                        {app.created_at || 'Recent'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* VIEW 2: DISCOVER SCHEMES (Interactive Decision Flow) */}
      {viewTab === 'explore' && (
      <>
      {/* 3-Step Interactive Decision Flow Engine */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6 shadow-xl">
        <div className="border-b border-slate-800 pb-4">
          <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
            Intelligent Decision Protocol
          </span>
          <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
            <Sparkles className="w-5 h-5 text-emerald-400" />
            <span>Discover Potentially Applicable Support</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Select your State or UT, then answer 3 quick questions about the disaster to discover both Central Government and State-specific relief programs.
          </p>
        </div>

        {/* State / UT Selector Bar */}
        <div className="bg-slate-950/80 border border-slate-800 p-4 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center space-x-2">
            <span className="text-sm">📍</span>
            <div>
              <span className="text-xs font-bold text-white block">Select Farm State / Union Territory</span>
              <span className="text-[11px] text-slate-400">Enables automatic matching with verified State Calamity & Crop Relief Schemes</span>
            </div>
          </div>
          <div className="w-full sm:w-72">
            <select
              value={selectedState}
              onChange={(e) => {
                const newState = e.target.value;
                setSelectedState(newState);
                runRecommendation(step1Disaster, step2Asset, step3Insurance, newState);
              }}
              className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-emerald-500/40 text-xs font-bold text-white focus:outline-none focus:border-emerald-400 cursor-pointer"
            >
              {INDIAN_STATES_LIST.map((stName) => (
                <option key={stName} value={stName} className="bg-slate-900 text-white font-medium">
                  {stName}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Step 1: What happened? */}
          <div className="space-y-3 bg-slate-950/60 p-5 rounded-2xl border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center space-x-1.5">
              <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-[11px]">1</span>
              <span>What happened?</span>
            </span>
            <div className="space-y-1.5">
              {[
                { id: 'Flood', label: '🌊 Flood / Inundation' },
                { id: 'Earthquake', label: '🌎 Earthquake / Tremor' },
                { id: 'Volcano', label: '🌋 Volcanic Activity' },
                { id: 'Extreme Rainfall', label: '🌧️ Extreme Rainfall / Cloudburst' },
                { id: 'Drought', label: '☀️ Drought / Moisture Deficit' },
                { id: 'Landslide', label: '🪨 Landslide / Debris Flow' }
              ].map((item) => (
                <button
                  key={item.id}
                  onClick={() => {
                    setStep1Disaster(item.id);
                    runRecommendation(item.id, step2Asset, step3Insurance);
                  }}
                  className={`w-full text-left px-3 py-2 rounded-xl text-xs font-semibold transition-all ${
                    step1Disaster === item.id
                      ? 'bg-emerald-500 text-white font-bold shadow-md'
                      : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          {/* Step 2: What was affected? */}
          <div className="space-y-3 bg-slate-950/60 p-5 rounded-2xl border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center space-x-1.5">
              <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-[11px]">2</span>
              <span>What was affected?</span>
            </span>
            <div className="space-y-1.5">
              {[
                { id: 'Standing Crop', label: '🌾 Standing Crops / Harvest' },
                { id: 'Soil & Land', label: '🌱 Soil Nutrient / Siltation' },
                { id: 'Irrigation & Borewell', label: '💧 Irrigation & Borewells' },
                { id: 'Livestock & Shed', label: '🐄 Livestock / Cattle Shed' },
                { id: 'Farm Equipment', label: '🚜 Equipment & Machinery' },
                { id: 'House & Family', label: '🏡 Farm Dwelling / Family Member' }
              ].map((item) => (
                <button
                  key={item.id}
                  onClick={() => {
                    setStep2Asset(item.id);
                    runRecommendation(step1Disaster, item.id, step3Insurance);
                  }}
                  className={`w-full text-left px-3 py-2 rounded-xl text-xs font-semibold transition-all ${
                    step2Asset === item.id
                      ? 'bg-emerald-500 text-white font-bold shadow-md'
                      : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          {/* Step 3: Do you have crop insurance? */}
          <div className="space-y-3 bg-slate-950/60 p-5 rounded-2xl border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center space-x-1.5">
              <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-[11px]">3</span>
              <span>Do you have crop insurance?</span>
            </span>
            <div className="space-y-1.5">
              {[
                { id: 'Yes', label: '✅ Yes (Enrolled under PMFBY)' },
                { id: 'No', label: '❌ No (Uninsured Holding)' },
                { id: 'Not sure', label: '❓ Not Sure / Bank Auto-Debited' }
              ].map((item) => (
                <button
                  key={item.id}
                  onClick={() => {
                    setStep3Insurance(item.id);
                    runRecommendation(step1Disaster, step2Asset, item.id);
                  }}
                  className={`w-full text-left px-3 py-2 rounded-xl text-xs font-semibold transition-all ${
                    step3Insurance === item.id
                      ? 'bg-emerald-500 text-white font-bold shadow-md'
                      : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>

            <div className="mt-4 p-3 bg-slate-900 border border-slate-800 rounded-xl text-[11px] text-slate-400">
              💡 <em>Tip: If you hold a Kisan Credit Card (KCC), PMFBY crop insurance premium is typically deducted automatically by the bank branch.</em>
            </div>
          </div>
        </div>
      </div>

      {/* Matched Scheme Recommendations */}
      {recommendations && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
                Custom Tailored Results
              </span>
              <h3 className="text-lg font-black text-white">
                Potentially Relevant Support Schemes ({recommendations.recommendations_count})
              </h3>
            </div>
            <span className="text-xs text-slate-400">
              Filtered for: <strong>{step1Disaster}</strong> • <strong>{step2Asset}</strong>
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {recommendations?.recommendations?.map((rec, idx) => {
              const s = rec.scheme || {};
              return (
                <div
                  key={idx}
                  className="bg-slate-900/90 border border-slate-800 hover:border-emerald-500/40 rounded-3xl p-6 flex flex-col justify-between space-y-4 transition-all shadow-lg"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase tracking-wider">
                        {s.category || 'Welfare'}
                      </span>
                      <span className="text-[10px] font-mono text-slate-500 font-bold">
                        {s.scheme_code || ''}
                      </span>
                    </div>

                    <h4 className="text-base font-bold text-white leading-snug">
                      {s.scheme_name || 'Scheme Information'}
                    </h4>

                    {s.helpline && (
                      <div className="flex items-center space-x-1.5 text-[11px] font-bold text-amber-300 bg-amber-500/10 px-2.5 py-1 rounded-lg border border-amber-500/20">
                        <Phone className="w-3 h-3 text-amber-400 shrink-0" />
                        <span>Helpline: {s.helpline}</span>
                      </div>
                    )}

                    {/* Match Reason Callout */}
                    <div className="p-3 bg-slate-950/80 border border-slate-800 rounded-xl text-xs text-emerald-300">
                      {rec.match_reason}
                    </div>

                    {s.applicable_anomalies && s.applicable_anomalies.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {s.applicable_anomalies.map((anom, aIdx) => (
                          <span key={aIdx} className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                            {anom}
                          </span>
                        ))}
                      </div>
                    )}

                    <p className="text-xs text-slate-400 leading-relaxed line-clamp-3">
                      {s.summary || s.description || ''}
                    </p>
                  </div>

                  <div className="space-y-2 pt-3 border-t border-slate-800">
                    <button
                      onClick={() => {
                        setApplyingScheme(s);
                        setApplyForm(prev => ({
                          ...prev,
                          disaster_type: step1Disaster || 'Flood'
                        }));
                      }}
                      className="w-full py-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white text-xs font-black transition-all flex items-center justify-center space-x-1.5 shadow-md shadow-emerald-500/20"
                    >
                      <span>Apply for Relief Claim</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>

                    <button
                      onClick={() => setActiveSchemeModal(s)}
                      className="w-full py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold transition-all flex items-center justify-center space-x-1.5"
                    >
                      <span>View Claim Guidance & Docs</span>
                      <Info className="w-3.5 h-3.5 text-emerald-400" />
                    </button>

                    <a
                      href={s.official_portal_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="w-full py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 text-xs font-bold transition-all flex items-center justify-center space-x-1.5"
                    >
                      <span>Official Government Portal</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Statutory Disclaimer Box */}
          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 text-xs text-slate-400 leading-relaxed">
            <span className="font-bold text-slate-300 block mb-1">
              ⚖️ STATUTORY NOTICE & ACCURACY COMMITMENT
            </span>
            {recommendations.statutory_disclaimer}
          </div>
        </div>
      )}

      {/* COMPLETE INDIAN GOVERNMENT NATURAL ANOMALY & CALAMITY SCHEMES DIRECTORY */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6 shadow-xl mt-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-5">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1.5">
              <Building className="w-3.5 h-3.5" />
              <span>Comprehensive Knowledge Base for Indian Farmers</span>
            </span>
            <h2 className="text-xl font-black text-white mt-1 flex items-center space-x-2">
              <span>🌾 All Indian Government Schemes for Natural Calamities & Anomalies</span>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-mono">
                {schemes.length} Schemes
              </span>
            </h2>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              Many farmers are unaware of relief rights like KCC loan moratoriums, SDRF input subsidies, or contingency seed supplies. Browse and search official Central and State government disaster relief programs below.
            </p>
          </div>

          {/* Search Box */}
          <div className="relative w-full md:w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search scheme, flood, drought, seeds, loan..."
              className="w-full pl-9 pr-3.5 py-2 rounded-xl bg-slate-950 border border-slate-800 focus:border-emerald-500 text-xs text-white placeholder-slate-500 focus:outline-none transition-all"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white text-xs"
              >
                ✕
              </button>
            )}
          </div>
        </div>

        {/* Advanced Filters Row: State, Hazard, Landholding & Scope */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 bg-slate-950/60 p-4 rounded-2xl border border-slate-800">
          {/* State / UT Filter */}
          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1">State / UT Filter</label>
            <select
              value={selectedState}
              onChange={(e) => setSelectedState(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500 cursor-pointer"
            >
              {INDIAN_STATES_LIST.map((stName) => (
                <option key={stName} value={stName}>{stName}</option>
              ))}
            </select>
          </div>

          {/* Hazard / Anomaly Filter */}
          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1">Hazard / Anomaly</label>
            <select
              value={selectedHazard}
              onChange={(e) => setSelectedHazard(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500 cursor-pointer"
            >
              {HAZARD_FILTER_LIST.map((h) => (
                <option key={h.id} value={h.id}>{h.label}</option>
              ))}
            </select>
          </div>

          {/* Landholding Size Filter */}
          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1">Farmer Landholding</label>
            <select
              value={selectedLandSize}
              onChange={(e) => setSelectedLandSize(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500 cursor-pointer"
            >
              {LAND_SIZE_LIST.map((ls) => (
                <option key={ls.id} value={ls.id}>{ls.label}</option>
              ))}
            </select>
          </div>

          {/* Government Scope */}
          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-1">Governance Level</label>
            <div className="flex rounded-xl bg-slate-900 p-1 border border-slate-800">
              {[
                { id: 'ALL', label: 'All' },
                { id: 'CENTRAL', label: 'Central' },
                { id: 'STATE', label: 'State/UT' }
              ].map((sc) => (
                <button
                  key={sc.id}
                  onClick={() => setScopeFilter(sc.id)}
                  className={`flex-1 py-1 rounded-lg text-[10px] font-bold transition-all ${
                    scopeFilter === sc.id
                      ? 'bg-emerald-500 text-white font-black'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {sc.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Category Filter Pills */}
        <div className="flex flex-wrap gap-2 pt-1">
          {[
            { id: 'ALL', label: `All Categories (${schemes.length})` },
            { id: 'INSURANCE', label: '🛡️ Crop & Weather Insurance' },
            { id: 'RELIEF', label: '🏛️ Disaster Relief & Input Subsidies' },
            { id: 'CREDIT', label: '💳 Debt Relief & Moratorium' },
            { id: 'SOIL', label: '🌱 Soil Reclamation & Testing' },
            { id: 'SEEDS', label: '📦 Contingency Seeds' },
            { id: 'INFRASTRUCTURE', label: '💧 Irrigation & Solar Pumps' },
            { id: 'INCOME', label: '💰 Income Support & Accidents' }
          ].map((cat) => (
            <button
              key={cat.id}
              onClick={() => setCategoryFilter(cat.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all ${
                categoryFilter === cat.id
                  ? 'bg-emerald-500 text-white shadow-md shadow-emerald-500/20 font-black'
                  : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        {/* Scheme Directory Grid */}
        {(() => {
          const filtered = (schemes.length > 0 ? schemes : []).filter((s) => {
            // Text search
            const matchesSearch = !searchQuery || 
              (s.scheme_name || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.scheme_code || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.summary || s.description || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.why_relevant || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.state || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.applicable_anomalies || []).some(a => a.toLowerCase().includes(searchQuery.toLowerCase()));

            if (!matchesSearch) return false;

            // Scope filter (CENTRAL vs STATE/UT)
            if (scopeFilter === 'CENTRAL' && s.scope !== 'CENTRAL') return false;
            if (scopeFilter === 'STATE' && s.scope === 'CENTRAL') return false;

            // State filter: if a specific state is chosen, include central schemes + that state's schemes
            if (selectedState && selectedState !== 'All India (All States & UTs)') {
              const target = selectedState.toLowerCase();
              const isCentral = s.scope === 'CENTRAL' || (s.applicable_states || []).some(st => st.toLowerCase().includes('all states'));
              const isTargetState = (s.state || '').toLowerCase().includes(target) || (s.applicable_states || []).some(st => st.toLowerCase().includes(target));
              if (!isCentral && !isTargetState) return false;
            }

            // Hazard filter
            if (selectedHazard !== 'ALL') {
              const hazTarget = selectedHazard.toLowerCase();
              const matchesHaz = (s.applicable_anomalies || []).some(a => a.toLowerCase().includes(hazTarget));
              if (!matchesHaz) return false;
            }

            // Landholding size filter
            if (selectedLandSize !== 'ALL') {
              const landTarget = selectedLandSize.toLowerCase();
              const matchesLand = (s.eligible_land_types || []).some(lt => lt.toLowerCase().includes(landTarget) || lt.toLowerCase().includes('all'));
              if (!matchesLand) return false;
            }

            // Category filter
            if (categoryFilter !== 'ALL') {
              const catLower = (s.category || '').toLowerCase();
              if (categoryFilter === 'INSURANCE' && !catLower.includes('insurance') && !['PMFBY', 'RWBCIS', 'AP_YSR_FREE_INSURANCE', 'WB_BANGLA_SHASYA_BIMA', 'KL_STATE_CROP_INSURANCE'].includes(s.scheme_code)) return false;
              if (categoryFilter === 'RELIEF' && !catLower.includes('relief') && !catLower.includes('compensation') && !catLower.includes('assistance')) return false;
              if (categoryFilter === 'CREDIT' && !catLower.includes('credit') && !catLower.includes('moratorium') && !['KCC', 'UK_DEEN_DAYAL_KISAN', 'AR_CHIEF_MINISTER_KRISHI'].includes(s.scheme_code)) return false;
              if (categoryFilter === 'SOIL' && !catLower.includes('soil')) return false;
              if (categoryFilter === 'SEEDS' && !catLower.includes('seed')) return false;
              if (categoryFilter === 'INFRASTRUCTURE' && !catLower.includes('irrigation') && !catLower.includes('solar') && !catLower.includes('rebuilding')) return false;
              if (categoryFilter === 'INCOME' && !catLower.includes('income') && !catLower.includes('accident') && !catLower.includes('security')) return false;
            }

            return true;
          });

          if (selectedSchemeCode) {
            const selectedIndex = filtered.findIndex(
              (scheme) => String(scheme.scheme_code || '').toUpperCase() === selectedSchemeCode
            );
            if (selectedIndex >= 0) {
              filtered.unshift(filtered.splice(selectedIndex, 1)[0]);
            } else {
              const selectedScheme = schemes.find(
                (scheme) => String(scheme.scheme_code || '').toUpperCase() === selectedSchemeCode
              );
              if (selectedScheme) filtered.unshift(selectedScheme);
            }
          }

          if (filtered.length === 0) {
            return (
              <div className="py-12 text-center text-slate-400 text-xs">
                No government schemes match the search criteria "{searchQuery}".
              </div>
            );
          }

          return (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {filtered.map((s, idx) => (
                <div
                  key={s.scheme_code || idx}
                  id={String(s.scheme_code || '').toUpperCase() === selectedSchemeCode ? `gov-scheme-${selectedSchemeCode}` : undefined}
                  className={`bg-slate-950/70 border rounded-3xl p-6 flex flex-col justify-between space-y-4 transition-all shadow-md ${
                    String(s.scheme_code || '').toUpperCase() === selectedSchemeCode
                      ? 'border-emerald-400 ring-2 ring-emerald-400/40 shadow-emerald-500/20'
                      : 'border-slate-800 hover:border-emerald-500/40'
                  }`}
                >
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {s.scope === 'CENTRAL' ? (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30 font-mono">
                            🇮🇳 CENTRAL
                          </span>
                        ) : (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 font-mono">
                            🏛 {s.state || 'STATE'}
                          </span>
                        )}
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase tracking-wider">
                          {s.category || 'Government Scheme'}
                        </span>
                      </div>
                      <span className="text-[10px] font-mono text-slate-400 font-bold bg-slate-900 px-2 py-0.5 rounded border border-slate-800">
                        {s.scheme_code}
                      </span>
                    </div>

                    {s.source_status && (
                      <div className="flex items-center space-x-1 text-[10px] text-emerald-400/90 bg-emerald-500/5 px-2 py-0.5 rounded border border-emerald-500/15">
                        <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0" />
                        <span className="font-medium truncate">
                          {s.source_status === 'VERIFIED_OFFICIAL_PORTAL' ? 'Official Portal Verified' : s.source_status}
                          {s.verified_source ? ` • ${s.verified_source}` : ''}
                        </span>
                      </div>
                    )}

                    <h4 className="text-base font-bold text-white leading-snug">
                      {s.scheme_name}
                    </h4>

                    {s.helpline && (
                      <div className="flex items-center space-x-1.5 text-[11px] font-bold text-amber-300 bg-amber-500/10 px-2.5 py-1 rounded-lg border border-amber-500/20">
                        <Phone className="w-3 h-3 text-amber-400 shrink-0" />
                        <span>Helpline: {s.helpline}</span>
                      </div>
                    )}

                    {s.applicable_anomalies && s.applicable_anomalies.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {s.applicable_anomalies.map((anom, aIdx) => (
                          <span key={aIdx} className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800">
                            {anom}
                          </span>
                        ))}
                      </div>
                    )}

                    <p className="text-xs text-slate-300 leading-relaxed line-clamp-3">
                      {s.summary || s.description}
                    </p>

                    <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 text-[11px] text-slate-400">
                      <strong className="text-emerald-400 block mb-0.5">💡 Farmer Relief Right:</strong>
                      <span className="line-clamp-2">{s.why_relevant}</span>
                    </div>
                  </div>

                  <div className="space-y-2 pt-3 border-t border-slate-800/80">
                    <button
                      onClick={() => {
                        setApplyingScheme(s);
                        setApplyForm(prev => ({
                          ...prev,
                          disaster_type: step1Disaster || 'Flood'
                        }));
                      }}
                      className="w-full py-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white text-xs font-black transition-all flex items-center justify-center space-x-1.5 shadow-md shadow-emerald-500/20"
                    >
                      <span>Apply for Relief Claim</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>

                    <button
                      onClick={() => setActiveSchemeModal(s)}
                      className="w-full py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold transition-all flex items-center justify-center space-x-1.5"
                    >
                      <span>View Claim Guidance & Docs</span>
                      <Info className="w-3.5 h-3.5 text-emerald-400" />
                    </button>

                    <a
                      href={s.official_portal_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="w-full py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 text-xs font-bold transition-all flex items-center justify-center space-x-1.5"
                    >
                      <span>Official Government Portal</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>
              ))}
            </div>
          );
        })()}
      </div>
      </>
      )}

      {/* Full Scheme Details Modal */}
      {activeSchemeModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 sm:p-7 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider">
                    {activeSchemeModal.category}
                  </span>
                  <span className="text-[10px] font-mono text-slate-400 font-bold bg-slate-950 px-2 py-0.5 rounded">
                    {activeSchemeModal.scheme_code}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-white mt-0.5">
                  {activeSchemeModal.scheme_name}
                </h3>
                {activeSchemeModal.helpline && (
                  <div className="flex items-center space-x-1.5 text-xs text-amber-300 mt-1">
                    <Phone className="w-3.5 h-3.5 text-amber-400" />
                    <span>Toll-Free Helpline: <strong>{activeSchemeModal.helpline}</strong></span>
                  </div>
                )}
              </div>
              <button
                onClick={() => setActiveSchemeModal(null)}
                className="text-slate-400 hover:text-white"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 max-h-[70vh] overflow-y-auto text-xs text-slate-300 pr-1">
              <div>
                <h5 className="font-bold text-white mb-1">Why It May Be Relevant:</h5>
                <p className="bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                  {activeSchemeModal.why_relevant}
                </p>
              </div>

              <div>
                <h5 className="font-bold text-white mb-1">Eligibility Criteria & Timelines:</h5>
                <p className="bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                  {activeSchemeModal.eligibility_notes}
                </p>
              </div>

              <div>
                <h5 className="font-bold text-white mb-1">Claim & Filing Procedure:</h5>
                <pre className="bg-slate-950/60 p-3 rounded-xl border border-slate-800 font-sans whitespace-pre-line leading-relaxed text-slate-300">
                  {activeSchemeModal.claim_guidance}
                </pre>
              </div>

              <div>
                <h5 className="font-bold text-white mb-1">Required Evidence Checklist:</h5>
                <div className="space-y-1.5 bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                  {activeSchemeModal.required_evidence?.map((doc, idx) => (
                    <div key={idx} className="flex items-center space-x-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      <span>{doc}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px]">
                {activeSchemeModal.disclaimer}
              </div>
            </div>

            <div className="pt-2 flex flex-wrap justify-between items-center gap-2 border-t border-slate-800">
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => {
                    setApplyingScheme(activeSchemeModal);
                    setActiveSchemeModal(null);
                  }}
                  className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-black shadow-md shadow-emerald-500/20 transition-all flex items-center space-x-1.5"
                >
                  <span>Apply Now</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>

                <a
                  href={activeSchemeModal.official_portal_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold flex items-center space-x-1.5"
                >
                  <span>Portal</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>

              <button
                onClick={() => setActiveSchemeModal(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal 3: Farmer Scheme Application Submission */}
      {applyingScheme && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-lg w-full p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <span className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider">
                  Relief Claim Application
                </span>
                <h3 className="text-base font-bold text-white mt-0.5">
                  {applyingScheme.scheme_name}
                </h3>
              </div>
              <button
                onClick={() => setApplyingScheme(null)}
                className="text-slate-400 hover:text-white"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleApplySchemeSubmit} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 font-bold mb-1">Select Affected Registered Field:</label>
                <select
                  required
                  value={applyForm.field_id}
                  onChange={(e) => setApplyForm({ ...applyForm, field_id: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                >
                  {fields.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.location_name}) — {f.area_hectares} ha
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">Contact Phone:</label>
                  <input
                    type="tel"
                    required
                    value={applyForm.applicant_phone}
                    onChange={(e) => setApplyForm({ ...applyForm, applicant_phone: e.target.value })}
                    placeholder="+91 98765 43210"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-bold mb-1">Disaster Event:</label>
                  <select
                    value={applyForm.disaster_type}
                    onChange={(e) => setApplyForm({ ...applyForm, disaster_type: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                  >
                    <option value="Flood">Flood / Submersion</option>
                    <option value="Drought">Drought / Soil Aridity</option>
                    <option value="Earthquake">Earthquake</option>
                    <option value="Extreme Rainfall">Extreme Rainfall</option>
                    <option value="Landslide">Landslide</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">Estimated Claim / Loss (₹ INR):</label>
                <input
                  type="number"
                  min="0"
                  step="1000"
                  value={applyForm.claim_amount_inr}
                  onChange={(e) => setApplyForm({ ...applyForm, claim_amount_inr: e.target.value })}
                  placeholder="e.g. 45000"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">Damage Description & Circumstances:</label>
                <textarea
                  rows={3}
                  required
                  value={applyForm.description}
                  onChange={(e) => setApplyForm({ ...applyForm, description: e.target.value })}
                  placeholder="Describe crop stage, hours submerged, silt deposition, or structural damages..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="pt-2 flex justify-end space-x-2 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setApplyingScheme(null)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 font-bold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingApp}
                  className="px-5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-black transition-all flex items-center space-x-1.5 disabled:opacity-50"
                >
                  {submittingApp ? (
                    <span>Submitting Application...</span>
                  ) : (
                    <>
                      <span>Submit Claim Application</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Damage Report Modal */}
      {damageReportData && (
        <DisasterDamageReportModal
          report={damageReportData}
          onClose={() => setDamageReportData(null)}
        />
      )}
    </div>
  );
}
