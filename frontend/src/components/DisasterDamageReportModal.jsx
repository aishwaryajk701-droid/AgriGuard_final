import React from 'react';
import {
  FileText,
  Printer,
  X,
  AlertTriangle,
  ShieldCheck,
  CheckCircle2,
  Calendar,
  MapPin,
  ExternalLink,
  Satellite,
  Droplets,
  Sprout
} from 'lucide-react';

export default function DisasterDamageReportModal({ report, onClose }) {
  if (!report) return null;

  const handlePrint = () => {
    window.print();
  };

  const f = report.farmer_details || {};
  const fld = report.field_details || {};
  const d = report.disaster_summary || {};
  const sp = report.satellite_provenance;
  const docs = report.required_documents_checklist || [];

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-6 print:p-0 print:bg-white">
      <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-4xl w-full shadow-2xl overflow-hidden print:border-none print:shadow-none print:bg-white print:text-black">
        {/* Header Bar */}
        <div className="bg-slate-950 border-b border-slate-800 px-6 py-4 flex items-center justify-between print:hidden">
          <div className="flex items-center space-x-2">
            <FileText className="w-5 h-5 text-emerald-400" />
            <h3 className="text-sm font-bold text-white">Disaster Damage & Insurance Assessment Report</h3>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={handlePrint}
              className="px-3.5 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold flex items-center space-x-1.5 shadow-md shadow-emerald-500/20 transition-all"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>Print / Save PDF</span>
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Printable Document Body */}
        <div className="p-6 sm:p-8 space-y-6 max-h-[85vh] overflow-y-auto print:max-h-none print:overflow-visible text-slate-200 print:text-slate-900">
          {/* Official Letterhead */}
          <div className="border-b-2 border-emerald-500/60 pb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-2xl font-black tracking-tight text-white print:text-black">
                  Agri<span className="text-emerald-500">Guard</span>
                </span>
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold uppercase tracking-wider print:border-emerald-600 print:text-emerald-700">
                  Certified Telemetry
                </span>
              </div>
              <h1 className="text-lg font-bold text-slate-100 print:text-black mt-1">
                {report.platform_title || "Disaster Damage & Agricultural Recovery Report"}
              </h1>
              <p className="text-xs text-slate-400 print:text-slate-600">
                Multi-Hazard Remote Sensing & On-Ground Damage Verification Docket
              </p>
            </div>
            <div className="text-left sm:text-right font-mono text-xs text-slate-400 print:text-slate-700">
              <span className="block font-bold text-white print:text-black">DOCKET ID: {report.report_id}</span>
              <span className="block mt-0.5">DATE: {report.generated_at}</span>
              <span className="block text-[11px] text-emerald-400 print:text-emerald-700 font-semibold mt-1">
                STATUS: AUDITED (REMOTE SENSING VERIFIED)
              </span>
            </div>
          </div>

          {/* Farmer & Field Identification Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-slate-950/60 print:bg-slate-50 border border-slate-800 print:border-slate-300 rounded-2xl p-4">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 print:text-slate-500 block mb-1">
                Agricultural Landholder Information
              </span>
              <p className="text-sm font-bold text-white print:text-black">{f.name}</p>
              <p className="text-xs text-slate-300 print:text-slate-700">Email / UID: {f.email || `Farmer #${f.user_id}`}</p>
            </div>
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 print:text-slate-500 block mb-1">
                Parcel Identification & Location
              </span>
              <p className="text-sm font-bold text-white print:text-black">{fld.name} ({fld.area_hectares} Hectares)</p>
              <p className="text-xs text-slate-300 print:text-slate-700">{fld.location}</p>
              <p className="text-[11px] font-mono text-slate-400 print:text-slate-600 mt-0.5">{fld.coordinates}</p>
            </div>
          </div>

          {/* Satellite Telemetry Provenance */}
          {sp && sp.source !== "None Recorded" && (
            <div className="bg-slate-950/60 print:bg-slate-50 border border-slate-800 print:border-slate-300 rounded-2xl p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-bold uppercase tracking-wider text-blue-400 print:text-blue-700 flex items-center space-x-1.5">
                  <Satellite className="w-3.5 h-3.5" />
                  <span>Earth Observation & Radar Scene Telemetry</span>
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-blue-500/10 text-blue-300 border border-blue-500/20 font-mono font-bold">
                  {sp.verification_status}
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
                <div>
                  <span className="text-[10px] text-slate-400 print:text-slate-500 block">Sensor & Platform</span>
                  <p className="font-semibold text-white print:text-black">{sp.source}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 print:text-slate-500 block">Scene ID / Item</span>
                  <p className="font-mono text-[11px] text-slate-300 print:text-slate-700 truncate">{sp.scene_id}</p>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 print:text-slate-500 block">Acquisition & Calibration</span>
                  <p className="text-slate-300 print:text-slate-700">{sp.acquisition_date} • {sp.calibration}</p>
                </div>
              </div>
            </div>
          )}

          {/* Core Disaster Impact Metrics */}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-400 print:text-emerald-700 mb-3 flex items-center space-x-1.5">
              <AlertTriangle className="w-4 h-4 text-rose-400 print:text-rose-600" />
              <span>Multi-Hazard Impact & Loss Quantification</span>
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 bg-slate-950/80 print:bg-slate-100 border border-slate-800 print:border-slate-300 rounded-xl">
                <span className="text-[10px] text-slate-400 print:text-slate-600 block">Disaster Type</span>
                <span className="text-base font-black text-rose-400 print:text-rose-700 font-mono block mt-0.5">
                  {d.disaster_type}
                </span>
              </div>
              <div className="p-3 bg-slate-950/80 print:bg-slate-100 border border-slate-800 print:border-slate-300 rounded-xl">
                <span className="text-[10px] text-slate-400 print:text-slate-600 block">Affected Parcel Area</span>
                <span className="text-base font-black text-white print:text-black font-mono block mt-0.5">
                  {d.affected_area_percentage}
                </span>
              </div>
              <div className="p-3 bg-slate-950/80 print:bg-slate-100 border border-slate-800 print:border-slate-300 rounded-xl">
                <span className="text-[10px] text-slate-400 print:text-slate-600 block">Crop Damage Severity</span>
                <span className="text-base font-black text-amber-400 print:text-amber-700 font-mono block mt-0.5">
                  {d.crop_damage_level} ({d.crop_damage_percentage})
                </span>
              </div>
              <div className="p-3 bg-slate-950/80 print:bg-slate-100 border border-slate-800 print:border-slate-300 rounded-xl">
                <span className="text-[10px] text-slate-400 print:text-slate-600 block">Recovery Score</span>
                <span className="text-base font-black text-emerald-400 print:text-emerald-700 font-mono block mt-0.5">
                  {d.recovery_score}
                </span>
              </div>
            </div>

            <div className="mt-3 p-3.5 bg-slate-950/40 print:bg-slate-50 border border-slate-800 print:border-slate-300 rounded-xl text-xs space-y-1">
              <p className="text-slate-300 print:text-slate-700">
                <strong>Soil Condition Impact:</strong> {d.soil_damage_level} • <strong>Waterlogging / Inundation:</strong> {d.waterlogging_status}
              </p>
              <p className="text-slate-300 print:text-slate-700">
                <strong>Estimated Vegetation Loss:</strong> {d.vegetation_loss_percentage} • <strong>Projected Recovery Window:</strong> {d.estimated_recovery_period}
              </p>
            </div>
          </div>

          {/* Potentially Relevant Government Support */}
          {report.potentially_relevant_government_support && (
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-400 print:text-emerald-700 mb-3 flex items-center space-x-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                <span>Potentially Applicable Government Support Schemes (Guidance Only)</span>
              </h3>
              <div className="space-y-2.5">
                {report.potentially_relevant_government_support.map((s, idx) => (
                  <div
                    key={idx}
                    className="p-3 bg-slate-950/60 print:bg-slate-50 border border-slate-800 print:border-slate-300 rounded-xl text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white print:text-black">{s.scheme_name}</span>
                      <span className="text-[10px] text-emerald-400 print:text-emerald-700 font-bold uppercase bg-emerald-500/10 px-2 py-0.5 rounded">
                        {s.category}
                      </span>
                    </div>
                    <p className="text-slate-300 print:text-slate-700 mt-1">{s.why_relevant}</p>
                    <div className="mt-1.5 text-[11px] text-slate-400 print:text-slate-600 font-mono">
                      Official Portal: {s.official_portal_url}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Official Claim Supporting Documents Checklist */}
          {docs.length > 0 && (
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-400 print:text-emerald-700 mb-3 flex items-center space-x-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                <span>Mandatory Supporting Documents Checklist for Formal Claim / Survey</span>
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                {docs.map((item, idx) => (
                  <div key={idx} className="p-2.5 bg-slate-950/60 print:bg-slate-50 border border-slate-800 print:border-slate-300 rounded-xl flex items-center space-x-2">
                    <span className="w-4 h-4 rounded-full border border-slate-600 print:border-slate-400 flex items-center justify-center text-[10px] shrink-0 font-bold">
                      {idx + 1}
                    </span>
                    <span className="text-slate-300 print:text-slate-800">{item}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Statutory Disclaimer & Legal Notice */}
          <div className="p-4 rounded-xl bg-slate-950 print:bg-slate-100 border border-slate-800 print:border-slate-300 text-[11px] text-slate-400 print:text-slate-600 leading-relaxed">
            <span className="font-bold text-slate-200 print:text-slate-800 block mb-1">
              IMPORTANT STATUTORY NOTICE & LEGAL DISCLAIMER
            </span>
            {report.official_disclaimer}
          </div>

          {/* Signature / Certification Block */}
          <div className="pt-6 border-t border-slate-800 print:border-slate-300 flex justify-between text-xs text-slate-500">
            <div>
              <span>Generated via AgriGuard Telemetry Engine</span>
              <span className="block text-[10px]">Version 1.0.0 • Production Release</span>
            </div>
            <div className="text-right">
              <span className="font-mono block">Signature / Seal Place:</span>
              <span className="block text-[10px] text-slate-400 mt-4">Village Revenue / Agriculture Officer</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
