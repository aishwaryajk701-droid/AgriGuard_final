with open('frontend/src/components/GovernmentSupportView.jsx', 'r', encoding='utf-8') as f:
    text = f.read()

old = """                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase tracking-wider">
                        {s.category || 'Government Scheme'}
                      </span>
                      <span className="text-[10px] font-mono text-slate-400 font-bold bg-slate-900 px-2 py-0.5 rounded">
                        {s.scheme_code}
                      </span>
                    </div>"""

new = """                    <div className="flex flex-wrap items-center justify-between gap-1.5">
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
                    )}"""

if old in text:
    text = text.replace(old, new, 1)
    with open('frontend/src/components/GovernmentSupportView.jsx', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated card badges in GovernmentSupportView.jsx")
else:
    print("Old card header not found")
