import React from 'react';
import { useLanguage } from '../context/LanguageContext';
import {
  Activity,
  Droplets,
  Flame,
  Mountain,
  ArrowRight,
  ShieldAlert,
  ShieldCheck,
  MapPin,
  Compass,
  Layers,
  ChevronRight,
  Info,
  Building,
  CheckCircle2,
  ExternalLink
} from 'lucide-react';

export default function DisasterManagementDashboard({ onNavigate, focusModule = null }) {
  const { t } = useLanguage();

  const disasterModules = [
    {
      id: 'earthquake',
      title: 'Earthquake Detection',
      subtitle: 'Seismic Impact, Epicenters & Fault Line Monitoring',
      icon: '🌍',
      buttonText: 'Open Earthquake Map',
      navigateTarget: 'earthquake-map',
      severity: 'MODERATE RISK',
      color: '#eab308',
      accentBg: 'bg-amber-500/10 border-amber-500/30',
      btnBg: 'bg-amber-500 hover:bg-amber-400 text-slate-950',
      officialSource: 'National Centre for Seismology (NCS) / USGS',
      metrics: [
        { label: 'Max Magnitude', value: 'M 4.8', sub: 'Godavari Graben' },
        { label: 'Focal Depth', value: '12.4 km', sub: 'Shallow Focus' },
        { label: 'Active Faults', value: '3 Lines', sub: 'NSL & Godavari' },
        { label: 'Pipe Shear Risk', value: '12%', sub: 'Irrigation Mains' }
      ],
      description: 'Tracks tectonic intraplate tremors, focal depths, isoseismal shaking intensity zones, and assesses underground borewell & irrigation pipeline shearing risks.'
    },
    {
      id: 'flood',
      title: 'Flood Detection',
      subtitle: 'River Basins, Inundation Depth & Evacuation Routes',
      icon: '🌊',
      buttonText: 'Open Flood Map',
      navigateTarget: 'flood-map',
      severity: 'CRITICAL RISK',
      color: '#0284c7',
      accentBg: 'bg-blue-500/10 border-blue-500/30',
      btnBg: 'bg-blue-600 hover:bg-blue-500 text-white',
      officialSource: 'Central Water Commission (CWC) & Copernicus EMS',
      metrics: [
        { label: 'River Discharge', value: '475k cusecs', sub: 'Prakasam Barrage' },
        { label: 'Inundation Depth', value: '2.1 m', sub: 'Delta Lowlands' },
        { label: 'Submerged Crops', value: '420 ha', sub: 'Paddy Basins' },
        { label: 'Evac Status', value: 'Route A Clear', sub: 'High Ground' }
      ],
      description: 'Monitors river discharge gauges, water-level telemetry, flood inundation depths, and provides step-by-step post-flood soil recovery and suitable crops.'
    },
    {
      id: 'volcano',
      title: 'Volcano Detection',
      subtitle: 'Volcanic Arc Activity, Ash Plumes & Exclusion Zones',
      icon: '🌋',
      buttonText: 'Open Volcano Map',
      navigateTarget: 'volcano-map',
      severity: 'YELLOW / WATCH',
      color: '#f43f5e',
      accentBg: 'bg-rose-500/10 border-rose-500/30',
      btnBg: 'bg-rose-600 hover:bg-rose-500 text-white',
      officialSource: 'Geological Survey of India (GSI) & Darwin VAAC',
      metrics: [
        { label: 'Active Centers', value: '1 Volcano', sub: 'Barren Island' },
        { label: 'Ashfall Plume', value: '3.5 mm', sub: 'WNW Dispersion' },
        { label: 'Exclusion Zone', value: '5.0 km', sub: 'Maritime Ban' },
        { label: 'Soil pH Impact', value: '-0.9 pH', sub: 'Acidification Risk' }
      ],
      description: 'Tracks volcanic status, concentric hazard buffer sectors, atmospheric ashfall dispersion cones, and protects agricultural soils and livestock from fluoride toxicity.'
    },
    {
      id: 'landslide',
      title: 'Landslide Detection',
      subtitle: 'Slope Susceptibility, Rainfall Triggers & Bio-Mesh',
      icon: '⛰️',
      buttonText: 'Open Landslide Map',
      navigateTarget: 'landslide-map',
      severity: 'CRITICAL RISK',
      color: '#10b981',
      accentBg: 'bg-emerald-500/10 border-emerald-500/30',
      btnBg: 'bg-emerald-500 hover:bg-emerald-400 text-slate-950',
      officialSource: 'GSI National Landslide Susceptibility Mapping (NLSM) • IMD',
      metrics: [
        { label: '24h Rainfall', value: '312 mm', sub: 'Trigger: 180mm' },
        { label: 'Slope Incline', value: '42°', sub: 'Steep Escarpment' },
        { label: 'Factor of Safety', value: '0.82 FoS', sub: 'Failure Imminent' },
        { label: 'Bio-Mesh Plan', value: 'Vetiver Active', sub: 'Root Nails' }
      ],
      description: 'Analyzes cut-slope angles, elevation contours, real-time 24h rainfall vs trigger thresholds, and delivers slope bio-engineering stabilization protocols.'
    },
    {
      id: 'drought',
      title: 'Drought Monitoring',
      subtitle: 'Root-Zone Soil Moisture, Rainfall Deficit & Mulching',
      icon: '☀️',
      buttonText: 'Open Drought Advisory',
      navigateTarget: 'disasters',
      severity: 'HIGH RISK',
      color: '#f59e0b',
      accentBg: 'bg-amber-500/10 border-amber-500/30',
      btnBg: 'bg-amber-500 hover:bg-amber-400 text-slate-950',
      officialSource: 'NDAMS / ICAR & Open-Meteo Land Surface Model',
      metrics: [
        { label: 'Soil Moisture', value: '11.4%', sub: 'Root-Zone (0-7cm)' },
        { label: 'Rain Deficit', value: '-62%', sub: '30-Day Cumulative' },
        { label: 'Evaporation', value: '7.8 mm/d', sub: 'High PET Rate' },
        { label: 'Mulch Shield', value: '5-7 cm Plan', sub: 'Retains 45% H2O' }
      ],
      description: 'Tracks volumetric soil moisture deficits, prolonged dry spells, crop canopy wilting, and recommends nocturnal micro-irrigation and anti-transpirants.'
    },
    {
      id: 'heavy_rain',
      title: 'Cyclone & Heavy Rainfall',
      subtitle: 'NWP Precipitation Forecasts, Lodging & Runoff Sluices',
      icon: '🌧️',
      buttonText: 'Open Rainfall Alerts',
      navigateTarget: 'disasters',
      severity: 'SEVERE ALERT',
      color: '#06b6d4',
      accentBg: 'bg-cyan-500/10 border-cyan-500/30',
      btnBg: 'bg-cyan-600 hover:bg-cyan-500 text-white',
      officialSource: 'India Meteorological Department (IMD) & Open-Meteo NWP',
      metrics: [
        { label: '24h Expected', value: '135 mm', sub: 'Cloudburst Warning' },
        { label: 'Wind Gusts', value: '68 km/h', sub: 'Squall Hazard' },
        { label: 'Lodging Risk', value: 'HIGH', sub: 'Maize & Sugarcane' },
        { label: 'Drainage Cut', value: 'Required', sub: 'Gravity Sluice' }
      ],
      description: 'Monitors deep cyclonic depressions, torrential downpours, crop lodging risks, and provides rapid field drainage sluicing and fertilizer suspension protocols.'
    }
  ];

  const visibleModules = focusModule
    ? disasterModules.filter((module) => module.id === focusModule)
    : disasterModules;


  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-slate-950 border border-slate-800 rounded-3xl p-6 sm:p-8 relative overflow-hidden shadow-2xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-3xl">
            <div className="flex items-center space-x-2 mb-2">
              <span className="p-1.5 rounded-lg bg-emerald-500/20 text-emerald-400 text-xs font-black uppercase tracking-wider">
                Multi-Hazard Early Warning System
              </span>
              <span className="text-slate-600">•</span>
              <span className="text-xs font-mono text-slate-400">
                6 Dedicated Multi-Hazard Modules
              </span>
            </div>
            <h1 className="text-3xl sm:text-4xl font-black text-white tracking-tight">
              Disaster Management GIS Hub
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 leading-relaxed">
              Access 4 independent, specialized interactive maps for each major disaster category. Each module maintains its own dedicated GIS layers, live telemetry, risk zones, emergency facilities, and agricultural mitigation engine.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => onNavigate('dashboard')}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold text-xs transition-colors flex items-center space-x-1.5"
            >
              <span>← Back to Dashboard</span>
            </button>
            <button
              onClick={() => onNavigate('gov-support')}
              className="px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-bold text-xs shadow-lg shadow-emerald-500/20 transition-all flex items-center space-x-1.5"
            >
              <Building className="w-4 h-4" />
              <span>Disaster Relief Schemes</span>
            </button>
          </div>
        </div>

        {/* Data Source Transparency Banner */}
        <div className="mt-6 pt-4 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-400">
          <span className="flex items-center space-x-1.5 text-slate-300">
            <Info className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>Authoritative GIS Data Sources: ISRO Bhuvan • NDEM • CWC • NCS • GSI • IMD Radar</span>
          </span>
          <span className="font-mono text-[11px] text-emerald-400 bg-emerald-500/10 px-2.5 py-0.5 rounded-full border border-emerald-500/20">
            4 Standalone Maps Active
          </span>
        </div>
      </div>

      {/* The 4 Disaster Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {visibleModules.map((item) => (
          <div
            key={item.id}
            className="bg-slate-900/90 border border-slate-800 hover:border-slate-700 rounded-3xl p-6 sm:p-7 flex flex-col justify-between space-y-6 transition-all hover:shadow-2xl hover:shadow-black/50 group relative overflow-hidden"
          >
            {/* Top Accent Stripe */}
            <div
              className="absolute top-0 left-0 right-0 h-1.5 opacity-80"
              style={{ backgroundColor: item.color }}
            />

            {/* Title & Badge */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <span className="text-3xl p-2.5 rounded-2xl bg-slate-950 border border-slate-800 shadow-md">
                    {item.icon}
                  </span>
                  <div>
                    <h2 className="text-xl font-black text-white group-hover:text-emerald-300 transition-colors">
                      {t(item.title)}
                    </h2>
                    <span className="text-xs text-slate-400 block mt-0.5">
                      {item.subtitle}
                    </span>
                  </div>
                </div>

                <span
                  className="text-[10px] font-mono font-bold uppercase px-2.5 py-1 rounded-full border shrink-0"
                  style={{
                    backgroundColor: `${item.color}15`,
                    color: item.color,
                    borderColor: `${item.color}40`
                  }}
                >
                  {item.severity}
                </span>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed pt-1">
                {item.description}
              </p>
            </div>

            {/* Key Telemetry Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs pt-1">
              {item.metrics.map((m, idx) => (
                <div key={idx} className="bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
                  <span className="text-[10px] text-slate-400 block truncate">{m.label}</span>
                  <strong className="text-xs font-black text-white font-mono block mt-0.5" style={{ color: idx === 0 ? item.color : '#ffffff' }}>
                    {m.value}
                  </strong>
                  <span className="text-[9px] text-slate-500 block truncate">{m.sub}</span>
                </div>
              ))}
            </div>

            {/* Footer: Source attribution and Action Button */}
            <div className="pt-4 border-t border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <span className="text-[11px] text-slate-400 flex items-center space-x-1">
                <span>Data:</span>
                <strong className="text-slate-300 truncate">{item.officialSource}</strong>
              </span>

              <button
                type="button"
                onClick={() => onNavigate(item.navigateTarget)}
                className={`px-5 py-2.5 rounded-xl font-black text-xs shadow-lg transition-all flex items-center justify-center space-x-2 self-stretch sm:self-auto ${item.btnBg}`}
              >
                <span>{item.buttonText}</span>
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
