"""
Update SingleSatelliteMultiHazardPanel.jsx to include all 6 natural hazards.
"""
with open("frontend/src/components/SingleSatelliteMultiHazardPanel.jsx", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add Sun to lucide-react imports if not present
if "Sun," not in code:
    code = code.replace("Flame,\n  CloudRain,", "Flame,\n  CloudRain,\n  Sun,")

# 2. Add drought to hazardConfig
old_hazard_config = """    landslide: {
      label: 'Landslide',
      icon: Mountain,
      color: 'emerald',
      badgeBg: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
      activeTabClass: 'bg-emerald-600 text-white shadow-lg shadow-emerald-600/30 border-emerald-500'
    }
  };"""

new_hazard_config = """    landslide: {
      label: 'Landslide',
      icon: Mountain,
      color: 'emerald',
      badgeBg: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
      activeTabClass: 'bg-emerald-600 text-white shadow-lg shadow-emerald-600/30 border-emerald-500'
    },
    drought: {
      label: 'Drought',
      icon: Sun,
      color: 'amber',
      badgeBg: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
      activeTabClass: 'bg-amber-600 text-white shadow-lg shadow-amber-600/30 border-amber-500'
    }
  };"""

code = code.replace(old_hazard_config, new_hazard_config)

# 3. Update title and description
code = code.replace(
    '<span>{t("One Satellite Pass Detects All 5 Hazards")}</span>',
    '<span>{t("One Satellite Pass Evaluates All 6 Natural Hazards")}</span>'
)

old_desc = """            {currentLang === 'English' ? (
              <>From a single satellite observation, AgriGuard evaluates <span className="text-blue-400 font-semibold">Flood</span>, <span className="text-rose-400 font-semibold">Earthquake</span>, <span className="text-amber-400 font-semibold">Volcano</span>, <span className="text-cyan-400 font-semibold">Heavy Rain</span>, and <span className="text-emerald-400 font-semibold">Landslide</span>. Click any hazard below to view <strong className="text-white">only that hazard's telemetry and step-by-step action points</strong>.</>
            ) : (
              t("One Satellite Pass Detects All 5 Hazards")
            )}"""

new_desc = """            {currentLang === 'English' ? (
              <>From a single satellite observation, AgriGuard evaluates <span className="text-blue-400 font-semibold">Flood</span>, <span className="text-amber-300 font-semibold">Drought</span>, <span className="text-rose-400 font-semibold">Earthquake</span>, <span className="text-amber-500 font-semibold">Volcano</span>, <span className="text-cyan-400 font-semibold">Heavy Rain</span>, and <span className="text-emerald-400 font-semibold">Landslide</span>. Click any hazard below to view <strong className="text-white">only that hazard's telemetry and step-by-step action points</strong>.</>
            ) : (
              t("One Satellite Pass Evaluates All 6 Natural Hazards")
            )}"""

code = code.replace(old_desc, new_desc)

# 4. Update tab array and grid columns
code = code.replace(
    '<div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">',
    '<div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">'
)

code = code.replace(
    "['earthquake', 'flood', 'volcano', 'heavy_rain', 'landslide'].map((key) => {",
    "['earthquake', 'flood', 'drought', 'volcano', 'heavy_rain', 'landslide'].map((key) => {"
)

with open("frontend/src/components/SingleSatelliteMultiHazardPanel.jsx", "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: Updated SingleSatelliteMultiHazardPanel.jsx")
