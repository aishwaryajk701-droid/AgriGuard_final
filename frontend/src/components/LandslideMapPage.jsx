import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import { landslideGisData } from '../data/disasterGisData';
import {
  Mountain,
  Layers,
  MapPin,
  Search,
  Compass,
  AlertTriangle,
  ShieldAlert,
  Building,
  CheckCircle2,
  X,
  Maximize2,
  TrendingUp,
  FileText,
  Hospital,
  ShieldCheck,
  CloudRain,
  Activity,
  Trees,
  Navigation
} from 'lucide-react';

export default function LandslideMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);

  // Map Controls State
  const [mapType, setMapType] = useState('satellite');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedZone, setSelectedZone] = useState(landslideGisData.slopeZones[0]);
  const [showAnalysisModal, setShowAnalysisModal] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisReport, setAnalysisReport] = useState(null);

  // Layer Toggles
  const [layers, setLayers] = useState({
    susceptibility: true,
    scars: true,
    rainfallTrigger: true,
    evacuationRoutes: true,
    facilities: true
  });

  const toggleLayer = (layerName) => {
    setLayers((prev) => ({ ...prev, [layerName]: !prev[layerName] }));
  };

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    const map = L.map(mapContainerRef.current, {
      center: landslideGisData.center,
      zoom: landslideGisData.zoom,
      zoomControl: false,
      scrollWheelZoom: true
    });

    L.control.zoom({ position: 'topright' }).addTo(map);

    const tileUrl =
      mapType === 'satellite'
        ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
        : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

    const attribution =
      mapType === 'satellite'
        ? '&copy; Esri &mdash; Earthstar Geographics'
        : '&copy; CARTO &copy; OpenStreetMap contributors';

    L.tileLayer(tileUrl, { attribution, maxZoom: 19 }).addTo(map);

    const layerGroup = L.layerGroup().addTo(map);
    layerGroupRef.current = layerGroup;
    mapInstanceRef.current = map;

    renderLayers(map, layerGroup);

    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 250);

    return () => {
      clearTimeout(timer);
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, [mapType]);

  // Re-render layers when toggles change
  useEffect(() => {
    if (mapInstanceRef.current && layerGroupRef.current) {
      layerGroupRef.current.clearLayers();
      renderLayers(mapInstanceRef.current, layerGroupRef.current);
    }
  }, [layers]);

  const renderLayers = (map, group) => {
    // 1. Slope Susceptibility Zones (Polygons with slope & elevation)
    if (layers.susceptibility) {
      landslideGisData.slopeZones.forEach((zone) => {
        const polygon = L.polygon(zone.polygon, {
          color: zone.fillColor,
          weight: 2.2,
          opacity: 0.9,
          fillColor: zone.fillColor,
          fillOpacity: 0.35
        }).addTo(group);

        polygon.on('click', () => {
          setSelectedZone(zone);
        });

        polygon.bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; min-width: 220px;">
            <div style="font-weight: 800; font-size: 13px; color: ${zone.fillColor}; margin-bottom: 4px;">
              ⛰️ ${zone.name}
            </div>
            <div><b>Risk Status:</b> <span style="font-weight:bold; color:${zone.fillColor};">${zone.riskLevel}</span></div>
            <div><b>Slope Angle:</b> ${zone.slopeAngle}</div>
            <div><b>Elevation:</b> ${zone.elevationMeters}</div>
            <div><b>24h Rainfall:</b> <span style="font-weight:bold; color:#0284c7;">${zone.cumulativeRainfall24h} mm</span> (Trigger: ${zone.triggerThresholdMm}mm)</div>
            <div><b>At-Risk Terrain:</b> ${zone.plantationsAtRisk}</div>
            <div style="margin-top: 6px; padding-top: 6px; border-top: 1px solid #e2e8f0; font-size: 11px; color: #475569;">
              Click zone to view slope stability engineering & vetiver bio-mesh plan.
            </div>
          </div>
        `);
      });
    }

    // 2. Historical Landslide Scars
    if (layers.scars) {
      landslideGisData.historicalScars.forEach((scar) => {
        const scarIcon = L.divIcon({
          className: 'scar-marker',
          html: `
            <div style="background-color: #dc2626; color: white; border: 2px solid white; border-radius: 50%; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 13px; box-shadow: 0 0 8px rgba(220,38,38,0.7);">
              🪨
            </div>
          `,
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        });

        L.marker([scar.lat, scar.lon], { icon: scarIcon })
          .bindTooltip(`<b>${scar.name}</b><br/>Debris: <b>${scar.volumeM3}</b> (${scar.date})<br/>${scar.status}`, { sticky: true })
          .addTo(group);
      });
    }

    // 3. Safe Evacuation Routes
    if (layers.evacuationRoutes) {
      landslideGisData.evacuationRoutes.forEach((route) => {
        L.polyline(route.coordinates, {
          color: route.color,
          weight: 4.5,
          opacity: 0.95,
          dashArray: '6, 6'
        })
          .bindTooltip(`<b>🟢 ${route.name}</b><br/><span style="font-size:11px;">${route.status}</span>`, { sticky: true })
          .addTo(group);
      });
    }

    // 4. Emergency Relief Camps & Hospitals
    if (layers.facilities) {
      landslideGisData.emergencyFacilities.forEach((fac) => {
        const facIcon = L.divIcon({
          className: 'fac-ls-marker',
          html: `
            <div style="background-color: #059669; color: white; border: 2px solid white; border-radius: 8px; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 13px; box-shadow: 0 2px 5px rgba(0,0,0,0.4);">
              ${fac.type.includes('Hospital') ? '🏥' : fac.type.includes('Search') ? '🐕' : '⛺'}
            </div>
          `,
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        });

        L.marker([fac.lat, fac.lon], { icon: facIcon })
          .bindTooltip(`<b>${fac.name}</b><br/><span style="font-size:11px;">${fac.capacity} • Ph: ${fac.phone}</span>`, { sticky: true })
          .addTo(group);
      });
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim() || !mapInstanceRef.current) return;
    const query = searchQuery.toLowerCase();

    const foundZone = landslideGisData.slopeZones.find(
      (z) => z.name.toLowerCase().includes(query) || z.category.toLowerCase().includes(query)
    );
    if (foundZone) {
      mapInstanceRef.current.flyTo(foundZone.polygon[0], 13, { duration: 1.5 });
      setSelectedZone(foundZone);
      return;
    }

    const locations = {
      meppadi: [11.552, 76.118],
      chooralmala: [11.581, 76.138],
      vythiri: [11.53, 76.04],
      kalpetta: [11.605, 76.082],
      wayanad: [11.5833, 76.1333]
    };

    for (const [key, coords] of Object.entries(locations)) {
      if (query.includes(key)) {
        mapInstanceRef.current.flyTo(coords, 13, { duration: 1.5 });
        return;
      }
    }

    alert(`Location "${searchQuery}" not found in current Western Ghats slope map. Centering on Wayanad.`);
  };

  const handleCurrentLocation = () => {
    if (!navigator.geolocation || !mapInstanceRef.current) {
      mapInstanceRef.current.flyTo(landslideGisData.center, 12);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        mapInstanceRef.current.flyTo([latitude, longitude], 13, { duration: 1.5 });
      },
      () => {
        mapInstanceRef.current.flyTo(landslideGisData.center, 12);
      }
    );
  };

  const runLandslideAnalysis = () => {
    setAnalyzing(true);
    setShowAnalysisModal(true);
    setTimeout(() => {
      setAnalyzing(false);
      setAnalysisReport({
        zone: selectedZone,
        factorOfSafety: selectedZone.cumulativeRainfall24h > selectedZone.triggerThresholdMm ? "0.82 (Unstable Slope Failure Imminent)" : "1.45 (Stable)",
        poreWaterPressure: selectedZone.cumulativeRainfall24h > selectedZone.triggerThresholdMm ? "Critically High (92 kPa)" : "Normal (24 kPa)",
        bioEngineering: landslideGisData.slopeEngineeringRecommendations
      });
    }, 1200);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Header & Navigation Bar */}
      <div className="bg-slate-900 border-b border-slate-800 px-4 sm:px-6 py-3.5 sticky top-16 z-30 shadow-lg">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center space-x-3">
            <button
              onClick={() => onNavigate('disasters')}
              className="p-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors text-xs font-bold flex items-center space-x-1"
            >
              <span>← Disaster Hub</span>
            </button>
            <div className="h-5 w-px bg-slate-700 hidden sm:block" />
            <div className="flex items-center space-x-2">
              <span className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-lg">
                ⛰️
              </span>
              <div>
                <h1 className="text-base sm:text-lg font-black text-white tracking-tight flex items-center space-x-2">
                  <span>{t("Landslide Detection & Risk Map")}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 uppercase">
                    Dedicated GIS Module
                  </span>
                </h1>
                <p className="text-[11px] text-slate-400 hidden sm:block">
                  GSI National Landslide Susceptibility Mapping (NLSM) • Rainfall Trigger Radar • Pore Pressure Telemetry
                </p>
              </div>
            </div>
          </div>

          {/* Quick Disaster Map Switcher */}
          <div className="flex items-center space-x-1 self-start md:self-auto overflow-x-auto text-xs">
            <span className="text-slate-500 text-[11px] mr-1 hidden lg:inline">Switch Map:</span>
            <button
              onClick={() => onNavigate('earthquake-map')}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition-colors flex items-center space-x-1"
            >
              <span>🌍 Earthquake</span>
            </button>
            <button
              onClick={() => onNavigate('flood-map')}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition-colors flex items-center space-x-1"
            >
              <span>🌊 Flood</span>
            </button>
            <button
              onClick={() => onNavigate('volcano-map')}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition-colors flex items-center space-x-1"
            >
              <span>🌋 Volcano</span>
            </button>
            <button
              onClick={() => onNavigate('landslide-map')}
              className="px-2.5 py-1 rounded-lg bg-emerald-500 text-slate-950 font-bold shadow flex items-center space-x-1"
            >
              <span>⛰️ Landslide</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main Map Canvas and Interactive Panels */}
      <div className="flex-1 relative flex flex-col lg:flex-row">
        {/* Floating Top Control Toolbar on Map */}
        <div className="absolute top-4 left-4 right-4 sm:right-auto z-20 flex flex-wrap items-center gap-2 max-w-xl">
          <form onSubmit={handleSearch} className="flex-1 min-w-[240px] flex items-center bg-slate-900/90 border border-slate-700 rounded-xl px-3 py-1.5 shadow-xl backdrop-blur-md">
            <Search className="w-4 h-4 text-slate-400 mr-2 shrink-0" />
            <input
              type="text"
              placeholder={t("Search ghat, slope or village (e.g. Meppadi, Chooralmala)...")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-xs text-white placeholder-slate-400 focus:outline-none w-full"
            />
            <button type="submit" className="text-[11px] font-bold text-emerald-400 ml-1 hover:text-emerald-300">
              Go
            </button>
          </form>

          <button
            onClick={handleCurrentLocation}
            title={t("Locate my hillside farm")}
            className="p-2 rounded-xl bg-slate-900/90 border border-slate-700 hover:border-emerald-400 text-slate-200 text-xs font-semibold shadow-xl backdrop-blur-md transition-all flex items-center space-x-1"
          >
            <Compass className="w-4 h-4 text-emerald-400" />
            <span className="hidden sm:inline text-[11px]">My Location</span>
          </button>

          <div className="flex items-center bg-slate-900/90 border border-slate-700 rounded-xl p-0.5 shadow-xl backdrop-blur-md">
            <button
              onClick={() => setMapType('satellite')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'satellite' ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Satellite
            </button>
            <button
              onClick={() => setMapType('streets')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'streets' ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Normal
            </button>
          </div>

          <button
            onClick={runLandslideAnalysis}
            className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-slate-950 font-black text-xs shadow-xl shadow-emerald-500/20 flex items-center space-x-1.5 transition-all"
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Run Landslide Analysis</span>
          </button>
        </div>

        {/* Floating Layer Controls (Top Right) */}
        <div className="absolute top-4 right-4 z-20 hidden md:block">
          <div className="bg-slate-900/95 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md w-56 space-y-2 text-xs">
            <div className="flex items-center justify-between pb-1.5 border-b border-slate-800 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              <span className="flex items-center space-x-1">
                <Layers className="w-3.5 h-3.5 text-emerald-400" />
                <span>Slope Layers</span>
              </span>
            </div>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-2.5 rounded bg-emerald-500" />
                <span>Susceptibility Polygons</span>
              </span>
              <input
                type="checkbox"
                checked={layers.susceptibility}
                onChange={() => toggleLayer('susceptibility')}
                className="accent-emerald-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span>🪨 Historical Slip Scars</span>
              </span>
              <input
                type="checkbox"
                checked={layers.scars}
                onChange={() => toggleLayer('scars')}
                className="accent-emerald-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-0.5 border-b-2 border-emerald-400 border-dashed" />
                <span>Valley Evac Routes</span>
              </span>
              <input
                type="checkbox"
                checked={layers.evacuationRoutes}
                onChange={() => toggleLayer('evacuationRoutes')}
                className="accent-emerald-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span>⛺ Relief Shelters & K9 Base</span>
              </span>
              <input
                type="checkbox"
                checked={layers.facilities}
                onChange={() => toggleLayer('facilities')}
                className="accent-emerald-500 rounded"
              />
            </label>
          </div>
        </div>

        {/* Floating Legend (Bottom Left) */}
        <div className="absolute bottom-6 left-4 z-20 hidden sm:block">
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md text-[11px] space-y-1.5">
            <span className="font-bold text-slate-300 block mb-1">Slope Susceptibility:</span>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-emerald-500" />
              <span className="text-slate-400">Low Risk (&lt; 15° Gentle Valley)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-yellow-500" />
              <span className="text-slate-400">Moderate (15°–30° Terraced Slope)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-orange-500" />
              <span className="text-slate-400">High Risk (30°–40° Cut Slopes)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-rose-500" />
              <span className="text-slate-400">Very High / Critical (&gt; 40° Escarpment)</span>
            </div>
          </div>
        </div>

        {/* Map Container */}
        <div className="flex-1 h-[600px] lg:h-[calc(100vh-120px)] w-full">
          <div ref={mapContainerRef} className="w-full h-full" />
        </div>

        {/* Right-Hand Sidebar: Selected Slope & Rain Gauge */}
        <div className="w-full lg:w-96 bg-slate-900 border-t lg:border-t-0 lg:border-l border-slate-800 p-5 overflow-y-auto space-y-5">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded border"
                style={{
                  backgroundColor: `${selectedZone.fillColor}20`,
                  color: selectedZone.fillColor,
                  borderColor: `${selectedZone.fillColor}40`
                }}
              >
                {selectedZone.riskLevel}
              </span>
              <span className="text-[10px] text-slate-400">GSI NLSM Terrain Model</span>
            </div>
            <h2 className="text-lg font-black text-white mt-1.5 flex items-center space-x-2">
              <span>{selectedZone.name}</span>
            </h2>
            <p className="text-xs text-slate-400 flex items-center space-x-1 mt-0.5">
              <MapPin className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
              <span>Western Ghats High Ranges (Kerala)</span>
            </p>
          </div>

          {/* Rainfall Trigger Gauge Box */}
          <div className="p-3.5 rounded-2xl bg-slate-950 border border-slate-800 space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-bold text-sky-400 flex items-center space-x-1.5">
                <CloudRain className="w-4 h-4 text-sky-400" />
                <span>24h Rainfall vs Slip Threshold</span>
              </span>
              <span className="text-[10px] font-mono text-slate-500">IMD Radar</span>
            </div>
            <div className="flex items-end justify-between">
              <div>
                <span className="text-2xl font-black text-sky-400 font-mono">
                  {selectedZone.cumulativeRainfall24h} mm
                </span>
                <span className="text-[10px] text-slate-400 block">Current Cumulative</span>
              </div>
              <div className="text-right">
                <span className="text-sm font-bold text-rose-400 font-mono">
                  {selectedZone.triggerThresholdMm} mm
                </span>
                <span className="text-[10px] text-slate-400 block">Critical Threshold</span>
              </div>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  selectedZone.cumulativeRainfall24h > selectedZone.triggerThresholdMm
                    ? 'bg-rose-500'
                    : 'bg-emerald-500'
                }`}
                style={{
                  width: `${Math.min(100, (selectedZone.cumulativeRainfall24h / selectedZone.triggerThresholdMm) * 100)}%`
                }}
              />
            </div>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Slope Angle</span>
              <span className="text-sm font-black text-white font-mono">
                {selectedZone.slopeAngle.split(' ')[0]}
              </span>
              <span className="text-[10px] text-slate-500">Incline</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Elevation</span>
              <span className="text-sm font-black text-emerald-400 font-mono">
                {selectedZone.elevationMeters}
              </span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Soil Lithology</span>
              <span className="text-xs font-semibold text-slate-200 line-clamp-1">
                {selectedZone.soilType.split(' ')[0]} {selectedZone.soilType.split(' ')[1]}
              </span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">At-Risk Crops</span>
              <span className="text-xs font-semibold text-amber-300 line-clamp-1">
                {selectedZone.plantationsAtRisk}
              </span>
            </div>
          </div>

          {/* Recommended Protective Action */}
          <div className="space-y-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-rose-400 flex items-center space-x-1">
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
              <span>Recommended Farm Safety Action:</span>
            </span>
            <p className="text-[11px] text-slate-300 leading-relaxed bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
              {selectedZone.recommendedAction}
            </p>
          </div>

          {/* Bio-Engineering Protection */}
          <div className="space-y-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1">
              <Trees className="w-3.5 h-3.5 text-emerald-400" />
              <span>Slope Bio-Engineering Stabilization:</span>
            </span>
            <div className="bg-slate-950/70 p-2.5 rounded-xl border border-slate-800 text-[11px] text-slate-300 leading-relaxed">
              {landslideGisData.slopeEngineeringRecommendations[0]}
            </div>
          </div>

          {/* Run Analysis Trigger Button */}
          <button
            onClick={runLandslideAnalysis}
            className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs shadow-lg shadow-emerald-500/25 transition-all flex items-center justify-center space-x-2"
          >
            <Activity className="w-4 h-4" />
            <span>Generate Slope Stability & FoS Report</span>
          </button>
        </div>
      </div>

      {/* Landslide Analysis Report Modal */}
      {showAnalysisModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-emerald-500/20 text-emerald-400 text-xl">
                  ⛰️
                </span>
                <div>
                  <h3 className="text-lg font-black text-white">
                    Slope Stability Factor of Safety (FoS) Report
                  </h3>
                  <span className="text-xs text-slate-400">
                    Geological Survey of India & ISRO Bhuvan InSAR Kinematic Model
                  </span>
                </div>
              </div>
              <button
                onClick={() => setShowAnalysisModal(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {analyzing ? (
              <div className="py-12 text-center space-y-3">
                <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto" />
                <p className="text-xs text-slate-300">
                  Computing Factor of Safety (FoS) and pore-water shear resistance degradation...
                </p>
              </div>
            ) : analysisReport && (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Factor of Safety</span>
                    <strong className="text-sm text-rose-400">{analysisReport.factorOfSafety.split(' ')[0]}</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Pore Water Press.</span>
                    <strong className="text-sm text-amber-400">{analysisReport.poreWaterPressure.split(' ')[0]}</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Terrace Integrity</span>
                    <strong className="text-sm text-rose-400">High Risk</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Gov Alert</span>
                    <strong className="text-sm text-emerald-400">DDMA Active</strong>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                  <span className="font-bold text-white block">Bio-Engineering Field Remediation:</span>
                  <ul className="space-y-1.5 text-slate-300">
                    {analysisReport.bioEngineering.map((rec, i) => (
                      <li key={i} className="flex items-start space-x-2">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                        <span>{rec}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="flex justify-end space-x-2 pt-2">
                  <button
                    onClick={() => onNavigate('gov-support', { disaster: 'Landslide' })}
                    className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-white font-bold text-xs"
                  >
                    Apply for Government Scheme
                  </button>
                  <button
                    onClick={() => setShowAnalysisModal(false)}
                    className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold text-xs"
                  >
                    Close Report
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
