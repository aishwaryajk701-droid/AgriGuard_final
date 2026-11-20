"""
Update DisasterManagementDashboard.jsx to include all 6 natural hazard modules.
"""

with open("frontend/src/components/DisasterManagementDashboard.jsx", "r", encoding="utf-8") as f:
    code = f.read()

old_landslide = """    {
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
    }
  ];"""

new_landslide_and_more = """    {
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
      navigateTarget: 'disaster-watch',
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
      navigateTarget: 'disaster-watch',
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
  ];"""

code = code.replace(old_landslide, new_landslide_and_more)
code = code.replace('4 Dedicated GIS Modules', '6 Dedicated Multi-Hazard Modules')

with open("frontend/src/components/DisasterManagementDashboard.jsx", "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: Updated DisasterManagementDashboard.jsx with 6 hazard modules!")
