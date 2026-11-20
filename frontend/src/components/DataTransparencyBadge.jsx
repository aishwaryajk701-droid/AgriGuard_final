import React from 'react';
import { ShieldCheck, Info, AlertTriangle, Database, Satellite, Cpu, HelpCircle } from 'lucide-react';

export default function DataTransparencyBadge({ source, label = "Source" }) {
  if (!source) return null;

  const text = String(source).toLowerCase();
  let badgeColor = "bg-slate-800 text-slate-300 border-slate-700";
  let icon = <Database className="w-3 h-3 text-slate-400" />;

  if (text.includes("real") || text.includes("sentinel") || text.includes("isric") || text.includes("soilgrids") || text.includes("glofas") || text.includes("open-meteo")) {
    badgeColor = "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    icon = text.includes("sentinel") ? <Satellite className="w-3 h-3 text-emerald-400" /> : <ShieldCheck className="w-3 h-3 text-emerald-400" />;
  } else if (text.includes("estimated") || text.includes("calculated") || text.includes("adjusted")) {
    badgeColor = "bg-amber-500/10 text-amber-300 border-amber-500/30";
    icon = <Info className="w-3 h-3 text-amber-400" />;
  } else if (text.includes("user-uploaded") || text.includes("optical")) {
    badgeColor = "bg-blue-500/10 text-blue-300 border-blue-500/30";
    icon = <Cpu className="w-3 h-3 text-blue-400" />;
  } else if (text.includes("unavailable")) {
    badgeColor = "bg-rose-500/10 text-rose-300 border-rose-500/30";
    icon = <AlertTriangle className="w-3 h-3 text-rose-400" />;
  }

  return (
    <div className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[11px] font-medium border ${badgeColor}`} title={source}>
      {icon}
      <span className="truncate max-w-[240px]">{source}</span>
    </div>
  );
}
