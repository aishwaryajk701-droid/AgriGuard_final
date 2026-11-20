import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import { volcanoGisData } from '../data/disasterGisData';
import {
  Flame,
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
  Wind,
  Activity,
  Info
} from 'lucide-react';

export default function VolcanoMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);

  // Map Controls State
  const [mapType, setMapType] = useState('satellite');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedVolcano, setSelectedVolcano] = useState(volcanoGisData.volcanoes[0]);
  const [showAnalysisModal, setShowAnalysisModal] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisReport, setAnalysisReport] = useState(null);

  // Layer Toggles
  const [layers, setLayers] = useState({
    volcanoes: true,
    riskZones: true,
    ashCone: true,
    lavaFlows: true,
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
      center: volcanoGisData.center,
      zoom: volcanoGisData.zoom,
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
    // 1. Concentric Volcanic Risk Zones (Green, Yellow, Orange, Red)
    if (layers.riskZones) {
      volcanoGisData.riskZones.forEach((zone) => {
        L.circle(zone.center, {
          radius: zone.radiusMeters,
          color: zone.color,
          weight: 1.8,
          opacity: 0.9,
          fillColor: zone.color,
          fillOpacity: zone.fillOpacity,
          dashArray: '4, 6'
        })
          .bindTooltip(`<b>${zone.label}</b>`, { sticky: true })
          .addTo(group);
      });
    }

    // 2. Ash Cloud Dispersion Cone
    if (layers.ashCone) {
      const cone = volcanoGisData.ashDispersionCone;
      L.polygon(cone.coordinates, {
        color: cone.color,
        weight: 2,
        opacity: 0.8,
        fillColor: cone.color,
        fillOpacity: 0.22,
        dashArray: '6, 6'
      })
        .bindTooltip(
          `<div><b>💨 Volcanic Ash Dispersion Cone</b><br/><span style="font-size:11px;">Wind: ${cone.windDirection} • Est. Deposition: ${cone.ashThicknessMm}</span></div>`,
          { sticky: true }
        )
        .addTo(group);
    }

    // 3. Lava Flow Risk Channels
    if (layers.lavaFlows) {
      volcanoGisData.lavaFlowChannels.forEach((flow) => {
        L.polyline(flow.coordinates, {
          color: flow.color,
          weight: 5,
          opacity: 0.9
        })
          .bindTooltip(`<b>🔥 ${flow.name}</b><br/><span style="font-size:11px; color:#ef4444;">Active Basaltic Lava Channel</span>`, { sticky: true })
          .addTo(group);
      });
    }

    // 4. Volcano Markers
    if (layers.volcanoes) {
      volcanoGisData.volcanoes.forEach((volc) => {
        const pulseColor = volc.color;
        const iconHtml = `
          <div style="position: relative; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center;">
            <div style="position: absolute; width: 36px; height: 36px; border-radius: 50%; background-color: ${pulseColor}; opacity: 0.4; animation: ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite;"></div>
            <div style="position: relative; width: 26px; height: 26px; border-radius: 50%; background-color: #0f172a; border: 2.5px solid ${pulseColor}; box-shadow: 0 0 12px ${pulseColor}; display: flex; align-items: center; justify-content: center; font-size: 13px;">
              🌋
            </div>
          </div>
        `;

        const customIcon = L.divIcon({
          className: 'volc-marker',
          html: iconHtml,
          iconSize: [36, 36],
          iconAnchor: [18, 18]
        });

        const marker = L.marker([volc.latitude, volc.longitude], { icon: customIcon }).addTo(group);

        marker.on('click', () => {
          setSelectedVolcano(volc);
        });

        marker.bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; min-width: 220px;">
            <div style="font-weight: 800; font-size: 13px; color: ${volc.color}; margin-bottom: 4px;">
              🌋 ${volc.name}
            </div>
            <div><b>Status:</b> <span style="font-weight:bold; color:${volc.color};">${volc.status}</span></div>
            <div><b>Alert Level:</b> ${volc.alertLevel}</div>
            <div><b>Type:</b> ${volc.type} (${volc.elevationMeters}m)</div>
            <div><b>Last Eruption:</b> ${volc.lastEruption}</div>
            <div><b>Historical:</b> ${volc.historicalActivity}</div>
            <div style="margin-top: 6px; padding-top: 6px; border-top: 1px solid #e2e8f0; font-size: 11px; color: #475569;">
              Click marker to inspect ashfall soil acidification & safety plan.
            </div>
          </div>
        `);
      });
    }

    // 5. Emergency Ports & Shelters
    if (layers.facilities) {
      volcanoGisData.emergencyFacilities.forEach((fac) => {
        const facIcon = L.divIcon({
          className: 'fac-volc-marker',
          html: `
            <div style="background-color: #8b5cf6; color: white; border: 2px solid white; border-radius: 8px; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 13px; box-shadow: 0 2px 5px rgba(0,0,0,0.4);">
              ${fac.type.includes('Hospital') ? '🏥' : fac.type.includes('Coast Guard') ? '🚢' : '⛺'}
            </div>
          `,
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        });

        L.marker([fac.lat, fac.lon], { icon: facIcon })
          .bindTooltip(`<b>${fac.name}</b><br/><span style="font-size:11px;">${fac.capacity || fac.phone}</span>`, { sticky: true })
          .addTo(group);
      });
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim() || !mapInstanceRef.current) return;
    const query = searchQuery.toLowerCase();

    const foundVolc = volcanoGisData.volcanoes.find(
      (v) => v.name.toLowerCase().includes(query) || v.type.toLowerCase().includes(query)
    );
    if (foundVolc) {
      mapInstanceRef.current.flyTo([foundVolc.latitude, foundVolc.longitude], 12, { duration: 1.5 });
      setSelectedVolcano(foundVolc);
      return;
    }

    const locations = {
      barren: [12.2787, 93.8567],
      narcondam: [13.4333, 94.2833],
      portblair: [11.667, 92.735],
      havelock: [11.98, 92.98]
    };

    for (const [key, coords] of Object.entries(locations)) {
      if (query.includes(key)) {
        mapInstanceRef.current.flyTo(coords, 10, { duration: 1.5 });
        return;
      }
    }

    alert(`Location "${searchQuery}" not found in current volcanic arc map. Centering on Barren Island.`);
  };

  const handleCurrentLocation = () => {
    if (!navigator.geolocation || !mapInstanceRef.current) {
      mapInstanceRef.current.flyTo(volcanoGisData.center, 11);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        mapInstanceRef.current.flyTo([latitude, longitude], 11, { duration: 1.5 });
      },
      () => {
        mapInstanceRef.current.flyTo(volcanoGisData.center, 11);
      }
    );
  };

  const runVolcanoAnalysis = () => {
    setAnalyzing(true);
    setShowAnalysisModal(true);
    setTimeout(() => {
      setAnalyzing(false);
      setAnalysisReport({
        volcano: selectedVolcano,
        ashFallEstimate: selectedVolcano.status === "ACTIVE" ? "3.5 mm reactive tephra deposit" : "0.0 mm baseline",
        soilPhImpact: selectedVolcano.status === "ACTIVE" ? "Acidification drop of -0.9 pH units" : "Normal soil buffer",
        livestockToxicityRisk: selectedVolcano.status === "ACTIVE" ? "HIGH (Soluble Fluoride risk on unwashed fodder)" : "None",
        mitigation: volcanoGisData.agriculturalImpact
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
              <span className="p-2 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/30 text-lg">
                🌋
              </span>
              <div>
                <h1 className="text-base sm:text-lg font-black text-white tracking-tight flex items-center space-x-2">
                  <span>{t("Volcano Risk & Monitoring Map")}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/40 uppercase">
                    Dedicated GIS Module
                  </span>
                </h1>
                <p className="text-[11px] text-slate-400 hidden sm:block">
                  GSI Volcanology Observatories • Lava Hazard Channels • Ash Plume Vectors • Agricultural Acidification Telemetry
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
              className="px-2.5 py-1 rounded-lg bg-rose-500 text-white font-bold shadow flex items-center space-x-1"
            >
              <span>🌋 Volcano</span>
            </button>
            <button
              onClick={() => onNavigate('landslide-map')}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition-colors flex items-center space-x-1"
            >
              <span>⛰️ Landslide</span>
            </button>
          </div>
        </div>
      </div>

      {/* Mandatory Data Transparency Warning Banner */}
      <div className="bg-amber-950/40 border-b border-amber-500/30 px-4 py-2 text-xs flex items-center justify-between">
        <div className="max-w-7xl mx-auto w-full flex items-center space-x-2 text-amber-300">
          <Info className="w-4 h-4 shrink-0 text-amber-400" />
          <span>
            <strong>Official Transparency Notice:</strong> {volcanoGisData.dataSourceNotice}. We clearly distinguish authoritative observatory archives from real-time simulated telemetry.
          </span>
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
              placeholder={t("Search volcano or island (e.g. Barren, Narcondam)...")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-xs text-white placeholder-slate-400 focus:outline-none w-full"
            />
            <button type="submit" className="text-[11px] font-bold text-rose-400 ml-1 hover:text-rose-300">
              Go
            </button>
          </form>

          <button
            onClick={handleCurrentLocation}
            title={t("Locate coordinates")}
            className="p-2 rounded-xl bg-slate-900/90 border border-slate-700 hover:border-rose-400 text-slate-200 text-xs font-semibold shadow-xl backdrop-blur-md transition-all flex items-center space-x-1"
          >
            <Compass className="w-4 h-4 text-rose-400" />
            <span className="hidden sm:inline text-[11px]">Center</span>
          </button>

          <div className="flex items-center bg-slate-900/90 border border-slate-700 rounded-xl p-0.5 shadow-xl backdrop-blur-md">
            <button
              onClick={() => setMapType('satellite')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'satellite' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Satellite
            </button>
            <button
              onClick={() => setMapType('streets')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'streets' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Normal
            </button>
          </div>

          <button
            onClick={runVolcanoAnalysis}
            className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-rose-600 to-amber-500 hover:from-rose-500 hover:to-amber-400 text-white font-black text-xs shadow-xl shadow-rose-500/20 flex items-center space-x-1.5 transition-all"
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Run Volcano Analysis</span>
          </button>
        </div>

        {/* Floating Layer Controls (Top Right) */}
        <div className="absolute top-4 right-4 z-20 hidden md:block">
          <div className="bg-slate-900/95 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md w-56 space-y-2 text-xs">
            <div className="flex items-center justify-between pb-1.5 border-b border-slate-800 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              <span className="flex items-center space-x-1">
                <Layers className="w-3.5 h-3.5 text-rose-400" />
                <span>Volcano Layers</span>
              </span>
            </div>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                <span>Volcano Observatories</span>
              </span>
              <input
                type="checkbox"
                checked={layers.volcanoes}
                onChange={() => toggleLayer('volcanoes')}
                className="accent-rose-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-2.5 rounded-full border border-dashed border-rose-500" />
                <span>Hazard Radii (Zones)</span>
              </span>
              <input
                type="checkbox"
                checked={layers.riskZones}
                onChange={() => toggleLayer('riskZones')}
                className="accent-rose-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-0.5 bg-purple-500" />
                <span>Ash Plume Dispersion</span>
              </span>
              <input
                type="checkbox"
                checked={layers.ashCone}
                onChange={() => toggleLayer('ashCone')}
                className="accent-rose-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-0.5 bg-red-600" />
                <span>Lava Flow Channels</span>
              </span>
              <input
                type="checkbox"
                checked={layers.lavaFlows}
                onChange={() => toggleLayer('lavaFlows')}
                className="accent-rose-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span>🚢 Coastal Evac Ports</span>
              </span>
              <input
                type="checkbox"
                checked={layers.facilities}
                onChange={() => toggleLayer('facilities')}
                className="accent-rose-500 rounded"
              />
            </label>
          </div>
        </div>

        {/* Floating Legend (Bottom Left) */}
        <div className="absolute bottom-6 left-4 z-20 hidden sm:block">
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md text-[11px] space-y-1.5">
            <span className="font-bold text-slate-300 block mb-1">Volcano Risk Zones:</span>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
              <span className="text-slate-400">Green – Safe (&gt; 38km Buffer)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-yellow-500" />
              <span className="text-slate-400">Yellow – Monitoring (18–38km)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-orange-500" />
              <span className="text-slate-400">Orange – High Ashfall (5–18km)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
              <span className="text-slate-400">Red – Evacuation / Critical (0–5km)</span>
            </div>
          </div>
        </div>

        {/* Map Container */}
        <div className="flex-1 h-[600px] lg:h-[calc(100vh-140px)] w-full">
          <div ref={mapContainerRef} className="w-full h-full" />
        </div>

        {/* Right-Hand Sidebar: Selected Volcano & Hazard Profile */}
        <div className="w-full lg:w-96 bg-slate-900 border-t lg:border-t-0 lg:border-l border-slate-800 p-5 overflow-y-auto space-y-5">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded border"
                style={{
                  backgroundColor: `${selectedVolcano.color}20`,
                  color: selectedVolcano.color,
                  borderColor: `${selectedVolcano.color}40`
                }}
              >
                {selectedVolcano.alertBadge}
              </span>
              <span className="text-[10px] font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                Observatory Baseline
              </span>
            </div>
            <h2 className="text-lg font-black text-white mt-1.5 flex items-center space-x-2">
              <span>{selectedVolcano.name}</span>
            </h2>
            <p className="text-xs text-slate-400 flex items-center space-x-1 mt-0.5">
              <MapPin className="w-3.5 h-3.5 text-rose-400 shrink-0" />
              <span>Andaman Sea Volcanic Arc (India)</span>
            </p>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Current Status</span>
              <span className="text-sm font-black font-mono" style={{ color: selectedVolcano.color }}>
                {selectedVolcano.status}
              </span>
              <span className="text-[10px] text-slate-500">{selectedVolcano.alertLevel.split('–')[0]}</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Crater Elevation</span>
              <span className="text-sm font-black text-white font-mono">
                {selectedVolcano.elevationMeters} m AMSL
              </span>
              <span className="text-[10px] text-slate-500">{selectedVolcano.type.split('/')[0]}</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Last Active</span>
              <span className="text-xs font-semibold text-slate-200">
                {selectedVolcano.lastEruption}
              </span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Exclusion Radius</span>
              <span className="text-xs font-semibold text-rose-300 font-mono">
                {selectedVolcano.affectedRadiusKm} km
              </span>
            </div>
          </div>

          {/* Ash & Soil Acidification Alert */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-2 text-xs">
            <span className="font-bold text-amber-400 flex items-center space-x-1.5">
              <Wind className="w-3.5 h-3.5 text-amber-400" />
              <span>Agricultural Ash & Soil Chemistry Impact:</span>
            </span>
            <p className="text-[11px] text-slate-300 leading-relaxed">
              {volcanoGisData.agriculturalImpact.soilImpact}
            </p>
          </div>

          {/* Safety Protocols */}
          <div className="space-y-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-rose-400 flex items-center space-x-1">
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
              <span>Protective Protocols for Agrarian Parcels:</span>
            </span>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {selectedVolcano.safetyInstructions.map((inst, i) => (
                <li key={i} className="flex items-start space-x-2 bg-slate-950/70 p-2 rounded-lg border border-slate-800">
                  <CheckCircle2 className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
                  <span>{inst}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Run Analysis Trigger Button */}
          <button
            onClick={runVolcanoAnalysis}
            className="w-full py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black text-xs shadow-lg shadow-rose-500/25 transition-all flex items-center justify-center space-x-2"
          >
            <Activity className="w-4 h-4" />
            <span>Generate Volcanic Hazard Vulnerability Report</span>
          </button>
        </div>
      </div>

      {/* Volcano Analysis Report Modal */}
      {showAnalysisModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-rose-500/20 text-rose-400 text-xl">
                  🌋
                </span>
                <div>
                  <h3 className="text-lg font-black text-white">
                    Volcanic Hazard & Agricultural Vulnerability Report
                  </h3>
                  <span className="text-xs text-slate-400">
                    Geological Survey of India & Darwin VAAC Dispersion Model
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
                <div className="w-8 h-8 border-2 border-rose-500 border-t-transparent rounded-full animate-spin mx-auto" />
                <p className="text-xs text-slate-300">
                  Modeling volcanic plume trajectory, atmospheric SO2 dilution, and crop foliage damage...
                </p>
              </div>
            ) : analysisReport && (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Est. Ashfall</span>
                    <strong className="text-sm text-amber-400">{analysisReport.ashFallEstimate.split(' ')[0]} {analysisReport.ashFallEstimate.split(' ')[1]}</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Soil pH Shift</span>
                    <strong className="text-sm text-rose-400">-0.9 pH units</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Livestock Threat</span>
                    <strong className="text-sm text-amber-300">Fluorosis Risk</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Data Label</span>
                    <strong className="text-sm text-slate-400">Demo/Observatory</strong>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                  <span className="font-bold text-white block">Soil & Livestock Protective Guidelines:</span>
                  <p className="text-slate-300 text-[11px] leading-relaxed">
                    {analysisReport.mitigation.livestockProtocol}
                  </p>
                  <p className="text-slate-300 text-[11px] leading-relaxed">
                    {analysisReport.mitigation.cropProtection}
                  </p>
                </div>

                <div className="flex justify-end space-x-2 pt-2">
                  <button
                    onClick={() => onNavigate('gov-support', { disaster: 'Volcano' })}
                    className="px-4 py-2 rounded-xl bg-orange-500 hover:bg-orange-400 text-white font-bold text-xs"
                  >
                    Apply for Government Scheme
                  </button>
                  <button
                    onClick={() => onNavigate('crop-soil')}
                    className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-white font-bold text-xs"
                  >
                    Check Soil Health & pH Buffer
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
