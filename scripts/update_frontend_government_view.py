import re

with open('frontend/src/components/GovernmentSupportView.jsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add INDIAN_STATES_LIST and new states
state_defs = """export const INDIAN_STATES_LIST = [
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
"""

# Inject before `export default function GovernmentSupportView`
if "export const INDIAN_STATES_LIST" not in content:
    content = content.replace("export default function GovernmentSupportView", state_defs + "\nexport default function GovernmentSupportView")

# 2. Add state hooks for state filter, hazard filter, land size, scope
old_hooks = """  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');"""

new_hooks = """  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [selectedState, setSelectedState] = useState('All India (All States & UTs)');
  const [selectedHazard, setSelectedHazard] = useState('ALL');
  const [selectedLandSize, setSelectedLandSize] = useState('ALL');
  const [scopeFilter, setScopeFilter] = useState('ALL'); // 'ALL' | 'CENTRAL' | 'STATE' | 'UT'"""

if old_hooks in content:
    content = content.replace(old_hooks, new_hooks, 1)

# 3. Update runRecommendation to accept state
old_run_rec = """  const runRecommendation = async (disaster, asset, insurance) => {
    setEvaluating(true);
    try {
      const res = await api.recommendGovernmentSupport({
        disaster_type: disaster,
        affected_asset: asset,
        insurance_status: insurance,
        damage_type: "Localized Inundation / Submersion"
      });
      setRecommendations(res);
    } catch (err) {
      console.error("Recommendation error:", err);
    } finally {
      setEvaluating(false);
    }
  };"""

new_run_rec = """  const runRecommendation = async (disaster, asset, insurance, state = selectedState) => {
    setEvaluating(true);
    try {
      const res = await api.recommendGovernmentSupport({
        disaster_type: disaster,
        affected_asset: asset,
        insurance_status: insurance,
        state_name: state === 'All India (All States & UTs)' ? 'All States' : state,
        damage_type: "Localized Inundation / Submersion"
      });
      setRecommendations(res);
    } catch (err) {
      console.error("Recommendation error:", err);
    } finally {
      setEvaluating(false);
    }
  };"""

if old_run_rec in content:
    content = content.replace(old_run_rec, new_run_rec, 1)

# 4. Add State selector bar in the Decision Protocol before step 1
decision_header_old = """          <p className="text-xs text-slate-400 mt-1">
            Answer 3 quick questions about the disaster and damages to filter the most relevant relief programs.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">"""

decision_header_new = """          <p className="text-xs text-slate-400 mt-1">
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

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">"""

if decision_header_old in content:
    content = content.replace(decision_header_old, decision_header_new, 1)

# 5. Update Scheme Directory filters & Card Rendering
old_filter_section = """        {/* Category Filter Pills */}
        <div className="flex flex-wrap gap-2 pt-1">
          {[
            { id: 'ALL', label: `All Schemes (${schemes.length || 15})` },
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
        </div>"""

new_filter_section = """        {/* Advanced Filters Row: State, Hazard, Landholding & Scope */}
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
            { id: 'ALL', label: `All Categories (${schemes.length || 60})` },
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
        </div>"""

if old_filter_section in content:
    content = content.replace(old_filter_section, new_filter_section, 1)

# 6. Update Directory filtering logic
old_filter_logic = """          const filtered = (schemes.length > 0 ? schemes : []).filter((s) => {
            const matchesSearch = !searchQuery || 
              (s.scheme_name || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.scheme_code || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.summary || s.description || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.why_relevant || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
              (s.applicable_anomalies || []).some(a => a.toLowerCase().includes(searchQuery.toLowerCase()));

            if (!matchesSearch) return false;

            if (categoryFilter === 'ALL') return true;
            if (categoryFilter === 'INSURANCE') return ['PMFBY', 'RWBCIS'].includes(s.scheme_code);
            if (categoryFilter === 'RELIEF') return ['SDRF', 'NDRF'].includes(s.scheme_code);
            if (categoryFilter === 'CREDIT') return ['KCC'].includes(s.scheme_code);
            if (categoryFilter === 'SOIL') return ['SOIL_HEALTH_CARD', 'RKVY_RPS', 'PM_PRANAM'].includes(s.scheme_code);
            if (categoryFilter === 'SEEDS') return ['SMSP_SEEDS'].includes(s.scheme_code);
            if (categoryFilter === 'INFRASTRUCTURE') return ['PMKSY', 'MIDH', 'MGNREGA', 'PM_KUSUM'].includes(s.scheme_code);
            if (categoryFilter === 'INCOME') return ['PM_KISAN', 'PMSBY'].includes(s.scheme_code);

            return true;
          });"""

new_filter_logic = """          const filtered = (schemes.length > 0 ? schemes : []).filter((s) => {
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
          });"""

if old_filter_logic in content:
    content = content.replace(old_filter_logic, new_filter_logic, 1)

# Write updated file
with open('frontend/src/components/GovernmentSupportView.jsx', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated GovernmentSupportView.jsx successfully!")
