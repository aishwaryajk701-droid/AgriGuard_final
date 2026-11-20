import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import { floodGisData } from '../data/disasterGisData';
import {
  Droplets,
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
  ChevronRight,
  Sprout,
  Activity,
  LifeBuoy
} from 'lucide-react';

export default function FloodMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);

  // Map Controls State
  const [mapType, setMapType] = useState('satellite');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedZone, setSelectedZone] = useState(floodGisData.floodRiskZones[0]);
  const [showAnalysisModal, setShowAnalysisModal] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisReport, setAnalysisReport] = useState(null);

  // Layer Toggles
  const [layers, setLayers] = useState({
    riskZones: true,
    rivers: true,
    reservoirs: true,
    evacuationRoutes: true,
    facilities: true,
    inundationDepth: true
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
      center: floodGisData.center,
      zoom: floodGisData.zoom,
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
    // 1. Rivers & Drainage Canals
    if (layers.rivers) {
      floodGisData.rivers.forEach((river) => {
        const polyline = L.polyline(river.coordinates, {
          color: river.color,
          weight: 6,
          opacity: 0.85
        }).addTo(group);

        polyline.bindTooltip(
          `<div><b>🌊 ${river.name}</b><br/><span style="font-size:11px; color:#0284c7;">Level: ${river.waterLevelMeters}m (${river.status})</span></div>`,
          { sticky: true }
        );
      });
    }

    // 2. Flood Risk Zones & Inundation Polygons
    if (layers.riskZones) {
      floodGisData.floodRiskZones.forEach((zone) => {
        const polygon = L.polygon(zone.polygon, {
          color: zone.fillColor,
          weight: 2,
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
              🌊 ${zone.name}
            </div>
            <div><b>Category:</b> ${zone.riskLevel}</div>
            <div><b>Est. Water Depth:</b> <span style="font-weight:bold; color:#0284c7;">${zone.waterDepthMeters} meters</span></div>
            <div><b>Flooded Crops:</b> ${zone.affectedCropsHa} hectares</div>
            <div><b>At-Risk Population:</b> ${zone.affectedPopulation} residents</div>
            <div style="margin-top: 6px; padding-top: 6px; border-top: 1px solid #e2e8f0; font-size: 11px; color: #475569;">
              Click zone to view post-flood soil recovery & suitable crops.
            </div>
          </div>
        `);
      });
    }

    // 3. Water-Level Barrages & Reservoirs
    if (layers.reservoirs) {
      floodGisData.reservoirs.forEach((res) => {
        const resIcon = L.divIcon({
          className: 'res-marker',
          html: `
            <div style="background-color: #0284c7; color: white; border: 2.5px solid white; border-radius: 50%; width: 30px; height: 30px; display: flex; align-items: center; justify-content: center; font-size: 14px; box-shadow: 0 0 10px rgba(2,132,199,0.7);">
              💧
            </div>
          `,
          iconSize: [30, 30],
          iconAnchor: [15, 15]
        });

        L.marker([res.lat, res.lon], { icon: resIcon })
          .bindTooltip(`<b>${res.name}</b><br/>Discharge: <b>${res.currentDischargeCusecs.toLocaleString()} cusecs</b><br/>${res.status}`, { sticky: true })
          .addTo(group);
      });
    }

    // 4. Safe Evacuation Routes
    if (layers.evacuationRoutes) {
      floodGisData.evacuationRoutes.forEach((route) => {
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

    // 5. Emergency Shelters & Hospitals
    if (layers.facilities) {
      floodGisData.emergencyFacilities.forEach((fac) => {
        const facIcon = L.divIcon({
          className: 'fac-flood-marker',
          html: `
            <div style="background-color: #10b981; color: white; border: 2px solid white; border-radius: 8px; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 13px; box-shadow: 0 2px 5px rgba(0,0,0,0.4);">
              ${fac.type === 'Hospital' ? '🏥' : fac.type === 'Safe Shelter' ? '⛺' : '🚤'}
            </div>
          `,
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        });

        L.marker([fac.lat, fac.lon], { icon: facIcon })
          .bindTooltip(`<b>${fac.name}</b><br/><span style="font-size:11px;">${fac.beds} • Ph: ${fac.phone}</span>`, { sticky: true })
          .addTo(group);
      });
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim() || !mapInstanceRef.current) return;
    const query = searchQuery.toLowerCase();

    const foundZone = floodGisData.floodRiskZones.find(
      (z) => z.name.toLowerCase().includes(query) || z.category.toLowerCase().includes(query)
    );
    if (foundZone) {
      mapInstanceRef.current.flyTo(foundZone.polygon[0], 13, { duration: 1.5 });
      setSelectedZone(foundZone);
      return;
    }

    const locations = {
      prakasam: [16.5075, 80.6040],
      vijayawada: [16.5062, 80.6480],
      gannavaram: [16.54, 80.72],
      tadepalli: [16.48, 80.61]
    };

    for (const [key, coords] of Object.entries(locations)) {
      if (query.includes(key)) {
        mapInstanceRef.current.flyTo(coords, 13, { duration: 1.5 });
        return;
      }
    }

    alert(`Location "${searchQuery}" not found in current flood basin map. Centering on active delta.`);
  };

  const handleCurrentLocation = () => {
    if (!navigator.geolocation || !mapInstanceRef.current) {
      mapInstanceRef.current.flyTo(floodGisData.center, 12);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        mapInstanceRef.current.flyTo([latitude, longitude], 13, { duration: 1.5 });
        L.marker([latitude, longitude], {
          icon: L.divIcon({
            html: '<div style="background:#0284c7; width:16px; height:16px; border-radius:50%; border:3px solid white; box-shadow:0 0 10px #0284c7;"></div>',
            iconSize: [16, 16],
            iconAnchor: [8, 8]
          })
        })
          .bindTooltip("<b>Your Current Location</b>", { permanent: true, direction: "top" })
          .addTo(mapInstanceRef.current);
      },
      () => {
        mapInstanceRef.current.flyTo(floodGisData.center, 12);
      }
    );
  };

  const runFloodAnalysis = () => {
    setAnalyzing(true);
    setShowAnalysisModal(true);
    setTimeout(() => {
      setAnalyzing(false);
      setAnalysisReport({
        zone: selectedZone,
        inundationDepth: selectedZone.waterDepthMeters,
        cropDamagePercentage: selectedZone.waterDepthMeters > 1.5 ? 78 : selectedZone.waterDepthMeters > 0.8 ? 45 : 18,
        postFlood: floodGisData.postFloodAnalysis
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
              <span className="p-2 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/30 text-lg">
                🌊
              </span>
              <div>
                <h1 className="text-base sm:text-lg font-black text-white tracking-tight flex items-center space-x-2">
                  <span>{t("Flood Detection & Risk Map")}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/40 uppercase">
                    Dedicated GIS Module
                  </span>
                </h1>
                <p className="text-[11px] text-slate-400 hidden sm:block">
                  CWC Water Level Gauges • Inundation Depth • Evacuation Corridors • Post-Flood Soil Recovery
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
              className="px-2.5 py-1 rounded-lg bg-blue-500 text-white font-bold shadow flex items-center space-x-1"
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
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold transition-colors flex items-center space-x-1"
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
              placeholder={t("Search flood zone or basin (e.g. Krishna, Delta, Prakasam)...")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-xs text-white placeholder-slate-400 focus:outline-none w-full"
            />
            <button type="submit" className="text-[11px] font-bold text-blue-400 ml-1 hover:text-blue-300">
              Go
            </button>
          </form>

          <button
            onClick={handleCurrentLocation}
            title={t("Locate my field")}
            className="p-2 rounded-xl bg-slate-900/90 border border-slate-700 hover:border-blue-400 text-slate-200 text-xs font-semibold shadow-xl backdrop-blur-md transition-all flex items-center space-x-1"
          >
            <Compass className="w-4 h-4 text-blue-400" />
            <span className="hidden sm:inline text-[11px]">My Location</span>
          </button>

          <div className="flex items-center bg-slate-900/90 border border-slate-700 rounded-xl p-0.5 shadow-xl backdrop-blur-md">
            <button
              onClick={() => setMapType('satellite')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'satellite' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Satellite
            </button>
            <button
              onClick={() => setMapType('streets')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'streets' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Normal
            </button>
          </div>

          <button
            onClick={runFloodAnalysis}
            className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white font-black text-xs shadow-xl shadow-blue-500/20 flex items-center space-x-1.5 transition-all"
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Run Flood Analysis</span>
          </button>
        </div>

        {/* Floating Layer Controls (Top Right) */}
        <div className="absolute top-4 right-4 z-20 hidden md:block">
          <div className="bg-slate-900/95 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md w-56 space-y-2 text-xs">
            <div className="flex items-center justify-between pb-1.5 border-b border-slate-800 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              <span className="flex items-center space-x-1">
                <Layers className="w-3.5 h-3.5 text-blue-400" />
                <span>Flood Layers</span>
              </span>
            </div>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-2.5 rounded bg-blue-500" />
                <span>Flood-Prone Zones</span>
              </span>
              <input
                type="checkbox"
                checked={layers.riskZones}
                onChange={() => toggleLayer('riskZones')}
                className="accent-blue-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-0.5 bg-sky-500" />
                <span>Rivers & Canals</span>
              </span>
              <input
                type="checkbox"
                checked={layers.rivers}
                onChange={() => toggleLayer('rivers')}
                className="accent-blue-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span>💧 CWC Barrage Telemetry</span>
              </span>
              <input
                type="checkbox"
                checked={layers.reservoirs}
                onChange={() => toggleLayer('reservoirs')}
                className="accent-blue-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-0.5 border-b-2 border-emerald-400 border-dashed" />
                <span>Evacuation Corridors</span>
              </span>
              <input
                type="checkbox"
                checked={layers.evacuationRoutes}
                onChange={() => toggleLayer('evacuationRoutes')}
                className="accent-blue-500 rounded"
              />
            </label>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span>⛺ Safe Shelters & NDRF</span>
              </span>
              <input
                type="checkbox"
                checked={layers.facilities}
                onChange={() => toggleLayer('facilities')}
                className="accent-blue-500 rounded"
              />
            </label>
          </div>
        </div>

        {/* Floating Legend (Bottom Left) */}
        <div className="absolute bottom-6 left-4 z-20 hidden sm:block">
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md text-[11px] space-y-1.5">
            <span className="font-bold text-slate-300 block mb-1">Inundation Depth Legend:</span>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-emerald-500" />
              <span className="text-slate-400">Low (&lt; 0.3m Waterlogging)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-yellow-500" />
              <span className="text-slate-400">Moderate (0.3m–1.0m Standing Water)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-orange-500" />
              <span className="text-slate-400">High (1.0m–1.8m Submergence)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded bg-rose-500" />
              <span className="text-slate-400">Critical (&gt; 1.8m Inundation)</span>
            </div>
          </div>
        </div>

        {/* Map Container */}
        <div className="flex-1 h-[600px] lg:h-[calc(100vh-120px)] w-full">
          <div ref={mapContainerRef} className="w-full h-full" />
        </div>

        {/* Right-Hand Sidebar: Selected Flood Area & Post-Flood Analysis */}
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
              <span className="text-[10px] text-slate-400">CWC & Sentinel-1 SAR</span>
            </div>
            <h2 className="text-lg font-black text-white mt-1.5 flex items-center space-x-2">
              <span>{selectedZone.name}</span>
            </h2>
            <p className="text-xs text-slate-400 flex items-center space-x-1 mt-0.5">
              <MapPin className="w-3.5 h-3.5 text-blue-400 shrink-0" />
              <span>Krishna River Lowland Catchment</span>
            </p>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Est. Water Depth</span>
              <span className="text-xl font-black text-cyan-400 font-mono">
                {selectedZone.waterDepthMeters} m
              </span>
              <span className="text-[10px] text-slate-500">Above Ground Level</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Flooded Crops</span>
              <span className="text-xl font-black text-rose-400 font-mono">
                {selectedZone.affectedCropsHa} ha
              </span>
              <span className="text-[10px] text-slate-500">Paddy & Commercial</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Pop. at Risk</span>
              <span className="text-sm font-bold text-slate-200">
                {selectedZone.affectedPopulation.toLocaleString()} residents
              </span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Cutoff Roads</span>
              <span className="text-xs font-semibold text-rose-300 truncate block">
                {selectedZone.submergedRoads[0]}
              </span>
            </div>
          </div>

          {/* Evacuation Action Notice */}
          <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/30 space-y-1 text-xs">
            <span className="font-bold text-blue-400 flex items-center space-x-1">
              <LifeBuoy className="w-3.5 h-3.5 text-blue-400" />
              <span>Immediate Evacuation Recommendation:</span>
            </span>
            <p className="text-slate-300 text-[11px] leading-relaxed">
              {selectedZone.evacuationAction}
            </p>
          </div>

          {/* Post-Flood Agricultural Telemetry Box */}
          <div className="space-y-3 pt-2 border-t border-slate-800">
            <div className="flex items-center space-x-1.5">
              <Sprout className="w-4 h-4 text-emerald-400" />
              <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-400">
                Post-Flood Soil & Recovery Analysis
              </h3>
            </div>

            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800 space-y-2 text-xs">
              <div>
                <span className="text-[10px] text-slate-400 block">Soil Condition After Flooding:</span>
                <span className="font-semibold text-slate-200 text-[11px]">
                  {floodGisData.postFloodAnalysis.soilCondition}
                </span>
              </div>

              <div>
                <span className="text-[10px] text-slate-400 block mb-1">Suitable Crops After Flood:</span>
                <div className="flex flex-wrap gap-1">
                  {floodGisData.postFloodAnalysis.suitableCropsAfterFlood.map((crop, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-[10px] font-bold">
                      🌾 {crop.name} ({crop.maturityDays}d)
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <span className="text-[10px] text-slate-400 block mb-1">Crops to Avoid Temporarily:</span>
                <div className="flex flex-wrap gap-1">
                  {floodGisData.postFloodAnalysis.cropsToAvoidTemporarily.map((crop, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30 text-[10px] font-bold">
                      ⚠️ {crop.name}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Run Analysis Trigger Button */}
          <button
            onClick={runFloodAnalysis}
            className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs shadow-lg shadow-blue-500/25 transition-all flex items-center justify-center space-x-2"
          >
            <Activity className="w-4 h-4" />
            <span>Generate In-Depth Flood Recovery Report</span>
          </button>
        </div>
      </div>

      {/* Flood Analysis Report Modal */}
      {showAnalysisModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-blue-500/20 text-blue-400 text-xl">
                  🌊
                </span>
                <div>
                  <h3 className="text-lg font-black text-white">
                    Post-Flood Agricultural Recovery & Soil Analysis
                  </h3>
                  <span className="text-xs text-slate-400">
                    Hydrological Basin Model • CWC & Copernicus EMS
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
                <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto" />
                <p className="text-xs text-slate-300">
                  Computing inundation duration, nutrient leaching, and anaerobic soil asphyxiation index...
                </p>
              </div>
            ) : analysisReport && (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Water Depth</span>
                    <strong className="text-sm text-cyan-400">{analysisReport.inundationDepth} meters</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Est. Crop Damage</span>
                    <strong className="text-sm text-rose-400">{analysisReport.cropDamagePercentage}% Loss</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Nitrogen Leaching</span>
                    <strong className="text-sm text-amber-400">~65% Deficit</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Recovery Time</span>
                    <strong className="text-sm text-emerald-400">14–21 Days</strong>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                  <span className="font-bold text-white block">Step-by-Step Post-Flood Field Rehabilitation:</span>
                  <ul className="space-y-1.5 text-slate-300">
                    {analysisReport.postFlood.recoveryActions.map((rec, i) => (
                      <li key={i} className="flex items-start space-x-2">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                        <span>{rec}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="flex justify-end space-x-2 pt-2">
                  <button
                    onClick={() => onNavigate('gov-support', { disaster: 'Flood' })}
                    className="px-4 py-2 rounded-xl bg-blue-500 hover:bg-blue-400 text-white font-bold text-xs"
                  >
                    Apply for Government Scheme
                  </button>
                  <button
                    onClick={() => onNavigate('crop-soil')}
                    className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-white font-bold text-xs"
                  >
                    View Soil Test & Fertilizer Plan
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
