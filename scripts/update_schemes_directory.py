import re

with open('frontend/src/components/GovernmentSupportView.jsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update recommendation card to include helpline and anomalies tags
rec_card_old = """                    <h4 className="text-base font-bold text-white leading-snug">
                      {s.scheme_name || 'Scheme Information'}
                    </h4>

                    {/* Match Reason Callout */}
                    <div className="p-3 bg-slate-950/80 border border-slate-800 rounded-xl text-xs text-emerald-300">
                      {rec.match_reason}
                    </div>

                    <p className="text-xs text-slate-400 leading-relaxed line-clamp-3">
                      {s.summary || s.description || ''}
                    </p>"""

rec_card_new = """                    <h4 className="text-base font-bold text-white leading-snug">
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
                    </p>"""

if rec_card_old in content:
    content = content.replace(rec_card_old, rec_card_new)
    print("Updated recommendation card")
else:
    print("Warning: rec_card_old not matched directly")

# 2. Add Complete Schemes Directory right after the recommendation disclaimer box
disclaimer_target = """          {/* Statutory Disclaimer Box */}
          <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 text-xs text-slate-400 leading-relaxed">
            <span className="font-bold text-slate-300 block mb-1">
              ⚖️ STATUTORY NOTICE & ACCURACY COMMITMENT
            </span>
            {recommendations.statutory_disclaimer}
          </div>
        </div>
      )}
      </>
      )}"""

directory_code = """          {/* Statutory Disclaimer Box */}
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
                {schemes.length || 15} Schemes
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

        {/* Category Filter Pills */}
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
        </div>

        {/* Scheme Directory Grid */}
        {(() => {
          const filtered = (schemes.length > 0 ? schemes : []).filter((s) => {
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
          });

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
                  className="bg-slate-950/70 border border-slate-800 hover:border-emerald-500/40 rounded-3xl p-6 flex flex-col justify-between space-y-4 transition-all shadow-md"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase tracking-wider">
                        {s.category || 'Government Scheme'}
                      </span>
                      <span className="text-[10px] font-mono text-slate-400 font-bold bg-slate-900 px-2 py-0.5 rounded">
                        {s.scheme_code}
                      </span>
                    </div>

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
      )}"""

if disclaimer_target in content:
    content = content.replace(disclaimer_target, directory_code)
    print("Added Complete Schemes Directory")
else:
    print("Warning: disclaimer_target not matched directly")

# 3. Update Modal to display helpline and applicable anomalies
modal_header_old = """              <div>
                <span className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider">
                  {activeSchemeModal.category}
                </span>
                <h3 className="text-lg font-bold text-white mt-0.5">
                  {activeSchemeModal.scheme_name}
                </h3>
              </div>"""

modal_header_new = """              <div>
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
              </div>"""

if modal_header_old in content:
    content = content.replace(modal_header_old, modal_header_new)
    print("Updated Modal Header with Helpline")

with open('frontend/src/components/GovernmentSupportView.jsx', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(content)

print("Saved final GovernmentSupportView.jsx updates")
