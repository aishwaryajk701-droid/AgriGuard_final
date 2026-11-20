import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import { api } from '../services/api';
import {
  Activity,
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
  ExternalLink,
  Info
} from 'lucide-react';

export default function EarthquakeMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);
  const polygonRequestRef = useRef(0);

  // Map Controls State
  const [mapType, setMapType] = useState('satellite'); // 'satellite' | 'streets'
  const [searchQuery, setSearchQuery] = useState('');
  const [liveEpicenters, setLiveEpicenters] = useState([]);
  const [feedStatus, setFeedStatus] = useState('loading');
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [polygonGeometry, setPolygonGeometry] = useState(null);
  const [mapCenter, setMapCenter] = useState([20.5937, 78.9629]);
  const [selectedEpicenter, setSelectedEpicenter] = useState(null);
  const [showAnalysisModal, setShowAnalysisModal] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisReport, setAnalysisReport] = useState(null);

  // Layer Toggles
  const [layers, setLayers] = useState({ epicenters: true });
  const toggleLayer = (layerName) => {
    setLayers((previous) => ({ ...previous, [layerName]: !previous[layerName] }));
  };

  const mapUsgsEvent = (ev) => {
    const mag = ev.magnitude;
    const color = mag >= 6 ? '#ef4444' : mag >= 4.5 ? '#f97316' : '#eab308';
    return {
      id: ev.event_id || ev.id,
      name: ev.title || 'USGS live earthquake',
      latitude: ev.latitude,
      longitude: ev.longitude,
      magnitude: mag,
      depthKm: ev.depth_km,
      magnitudeType: ev.magnitude_type || 'unspecified',
      localMagnitude: ev.local_magnitude,
      centroidDistanceKm: ev.distance_km,
      hypocentralDistanceKm: ev.hypocentral_distance_km,
      dateTime: ev.timestamp,
      severity: ev.severity,
      riskLevel: ev.severity || 'LIVE EVENT',
      color,
      location: ev.location_name,
      sourceUrl: ev.source_url,
      safetyActions: ev.recommended_actions || [],
      seismicDisplacement: ev.seismic_displacement
    };
  };

  const loadFieldEarthquakes = async (field) => {
    const requestId = ++polygonRequestRef.current;
    if (!field?.boundary_geojson) {
      setSelectedField(field || null);
      setPolygonGeometry(null);
      setLiveEpicenters([]);
      setSelectedEpicenter(null);
      setFeedStatus('no-polygon');
      return;
    }
    setSelectedField(field);
    setPolygonGeometry(null);
    setLiveEpicenters([]);
    setFeedStatus('loading');
    setSelectedEpicenter(null);
    try {
      const geometry = typeof field.boundary_geojson === 'string'
        ? JSON.parse(field.boundary_geojson)
        : field.boundary_geojson;
      const analysis = await api.analyzeDrawnPolygon(geometry);
      if (requestId !== polygonRequestRef.current) return;
      const mapped = (analysis.earthquakes?.events_within_radius || []).map(mapUsgsEvent);
      setSelectedField(field);
      setPolygonGeometry(geometry);
      setMapCenter([analysis.location.centroid.lat, analysis.location.centroid.lon]);
      setLiveEpicenters(mapped);
      setFeedStatus(analysis.earthquakes?.status === 'LIVE' ? (mapped.length ? 'live' : 'empty') : 'unavailable');
      if (mapped[0]) setSelectedEpicenter(mapped[0]);
    } catch {
      if (requestId === polygonRequestRef.current) setFeedStatus('unavailable');
    }
  };

  useEffect(() => {
    let cancelled = false;
    api.getFields()
      .then((result) => {
        if (cancelled) return;
        setFields(result);
        const firstPolygon = result.find((field) => field.boundary_geojson);
        if (firstPolygon) loadFieldEarthquakes(firstPolygon);
        else setFeedStatus('no-polygon');
      })
      .catch(() => {
        if (!cancelled) setFeedStatus('unavailable');
      });
    return () => {
      cancelled = true;
      polygonRequestRef.current += 1;
    };
  }, []);

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    const map = L.map(mapContainerRef.current, {
      center: mapCenter,
      zoom: 7,
      zoomControl: false,
      scrollWheelZoom: true
    });

    L.control.zoom({ position: 'topright' }).addTo(map);

    // Tile Layer based on mapType
    const tileUrl =
      mapType === 'satellite'
        ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
        : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

    const attribution =
      mapType === 'satellite'
        ? '&copy; Esri &mdash; Earthstar Geographics'
        : '&copy; CARTO &copy; OpenStreetMap contributors';

    const baseTileLayer = L.tileLayer(tileUrl, { attribution, maxZoom: 19 }).addTo(map);

    // Layer group for dynamic overlays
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
  }, [mapType, mapCenter]);

  // Re-render layers when toggles change
  useEffect(() => {
    if (mapInstanceRef.current && layerGroupRef.current) {
      layerGroupRef.current.clearLayers();
      renderLayers(mapInstanceRef.current, layerGroupRef.current);
    }
  }, [layers, liveEpicenters, polygonGeometry]);

  const renderLayers = (map, group) => {
    if (polygonGeometry) {
      L.geoJSON(polygonGeometry, {
        style: { color: '#10b981', weight: 2, fillOpacity: 0.08 }
      }).addTo(group);
    }

    if (layers.epicenters) {
      const seismicZones = [
        { name: 'Himalayan Seismic Belt', color: '#ef4444', coordinates: [[30.0, 78.0], [31.5, 79.5], [30.8, 81.0], [29.2, 80.0]] },
        { name: 'Northeast India Fault Zone', color: '#f97316', coordinates: [[26.0, 91.0], [27.5, 92.5], [26.8, 94.0], [25.2, 92.5]] },
        { name: 'Peninsular Shield Zone', color: '#eab308', coordinates: [[17.0, 73.0], [18.5, 74.5], [17.8, 76.0], [16.2, 74.5]] }
      ];
      seismicZones.forEach((zone) => {
        L.polygon(zone.coordinates, {
          color: zone.color,
          weight: 2,
          fillColor: zone.color,
          fillOpacity: 0.18
        }).addTo(group).bindPopup(zone.name);
      });

      liveEpicenters.forEach((eq) => {
        const pulseColor = eq.color;
        const iconHtml = `
          <div style="position: relative; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center;">
            <div style="position: absolute; width: 32px; height: 32px; border-radius: 50%; background-color: ${pulseColor}; opacity: 0.4; animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;"></div>
            <div style="position: relative; width: 22px; height: 22px; border-radius: 50%; background-color: ${pulseColor}; border: 2.5px solid #ffffff; box-shadow: 0 0 10px rgba(0,0,0,0.6); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; font-size: 10px;">
              M${eq.magnitude}
            </div>
          </div>
        `;

        const customIcon = L.divIcon({
          className: 'eq-pulse-marker',
          html: iconHtml,
          iconSize: [32, 32],
          iconAnchor: [16, 16]
        });

        const marker = L.marker([eq.latitude, eq.longitude], { icon: customIcon }).addTo(group);

        marker.on('click', () => {
          setSelectedEpicenter(eq);
        });

        marker.bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; min-width: 200px;">
            <div style="font-weight: 800; font-size: 13px; color: ${eq.color}; margin-bottom: 4px;">
              🌍 ${eq.name}
            </div>
            <div><b>USGS magnitude (${eq.magnitudeType}):</b> M ${eq.magnitude}</div>
            <div><b>Depth:</b> ${eq.depthKm ?? 'Unavailable'} km</div>
            <div><b>Distance from polygon centroid:</b> ${typeof eq.centroidDistanceKm === 'number' ? `${eq.centroidDistanceKm} km` : 'Unavailable'}</div>
            <div><b>Time:</b> ${eq.dateTime}</div>
            <div><b>Risk Status:</b> <span style="font-weight: bold; color: ${eq.color};">${eq.riskLevel}</span></div>
          </div>
        `);
      });
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim() || !mapInstanceRef.current) return;
    const query = searchQuery.toLowerCase();

    const foundEq = liveEpicenters.find(
      (eq) => eq.name.toLowerCase().includes(query) || eq.location.toLowerCase().includes(query)
    );
    if (foundEq) {
      mapInstanceRef.current.flyTo([foundEq.latitude, foundEq.longitude], 10, { duration: 1.5 });
      setSelectedEpicenter(foundEq);
      return;
    }

    alert(`No live earthquake event matching "${searchQuery}" is loaded for this field polygon.`);
  };

  const handleCurrentLocation = () => {
    if (!navigator.geolocation || !mapInstanceRef.current) {
      mapInstanceRef.current.flyTo(mapCenter, 9);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        mapInstanceRef.current.flyTo([latitude, longitude], 11, { duration: 1.5 });
        L.marker([latitude, longitude], {
          icon: L.divIcon({
            html: '<div style="background:#10b981; width:16px; height:16px; border-radius:50%; border:3px solid white; box-shadow:0 0 10px #10b981;"></div>',
            iconSize: [16, 16],
            iconAnchor: [8, 8]
          })
        })
          .bindTooltip("<b>Your Current Location</b>", { permanent: true, direction: "top" })
          .addTo(mapInstanceRef.current);
      },
      () => {
        mapInstanceRef.current.flyTo(mapCenter, 9);
      }
    );
  };

  const runEarthquakeAnalysis = () => {
    if (!selectedEpicenter) return;
    setAnalyzing(false);
    setShowAnalysisModal(true);
    setAnalysisReport({
      epicenter: selectedEpicenter,
      epicenterDistanceKm: selectedEpicenter.centroidDistanceKm,
      hypocentralDistanceKm: selectedEpicenter.hypocentralDistanceKm,
      magnitudeType: selectedEpicenter.magnitudeType,
      localMagnitude: selectedEpicenter.localMagnitude,
      displacement: selectedEpicenter.seismicDisplacement
    });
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
              <span className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/30 text-lg">
                🌍
              </span>
              <div>
                <h1 className="text-base sm:text-lg font-black text-white tracking-tight flex items-center space-x-2">
                  <span>{t("Earthquake Risk & Detection Map")}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40 uppercase">
                    Dedicated GIS Module
                  </span>
                </h1>
                <p className="text-[11px] text-slate-400 hidden sm:block">
                  Live USGS earthquakes scoped to the selected field polygon
                </p>
              </div>
            </div>
          </div>

          {/* Quick Disaster Map Switcher */}
          <div className="flex items-center space-x-1 self-start md:self-auto overflow-x-auto text-xs">
            <span className="text-slate-500 text-[11px] mr-1 hidden lg:inline">Switch Map:</span>
            <button
              onClick={() => onNavigate('earthquake-map')}
              className="px-2.5 py-1 rounded-lg bg-amber-500 text-slate-950 font-bold shadow flex items-center space-x-1"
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
          {/* Location Search Bar */}
          <form onSubmit={handleSearch} className="flex-1 min-w-[240px] flex items-center bg-slate-900/90 border border-slate-700 rounded-xl px-3 py-1.5 shadow-xl backdrop-blur-md">
            <Search className="w-4 h-4 text-slate-400 mr-2 shrink-0" />
            <input
              type="text"
              placeholder={t("Search live earthquake event or epicenter...")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-xs text-white placeholder-slate-400 focus:outline-none w-full"
            />
            <button type="submit" className="text-[11px] font-bold text-amber-400 ml-1 hover:text-amber-300">
              Go
            </button>
          </form>

          {fields.some((field) => field.boundary_geojson) && (
            <select
              aria-label="Select field polygon for earthquake analysis"
              value={selectedField?.id || ''}
              onChange={(event) => {
                const field = fields.find((item) => item.id === Number(event.target.value));
                if (field) loadFieldEarthquakes(field);
              }}
              className="max-w-48 bg-slate-900/90 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            >
              {fields.filter((field) => field.boundary_geojson).map((field) => (
                <option key={field.id} value={field.id}>{field.name}</option>
              ))}
            </select>
          )}

          {/* Current Location Button */}
          <button
            onClick={handleCurrentLocation}
            title={t("Locate my farm coordinates")}
            className="p-2 rounded-xl bg-slate-900/90 border border-slate-700 hover:border-amber-400 text-slate-200 text-xs font-semibold shadow-xl backdrop-blur-md transition-all flex items-center space-x-1"
          >
            <Compass className="w-4 h-4 text-amber-400" />
            <span className="hidden sm:inline text-[11px]">My Location</span>
          </button>

          {/* Satellite vs Street Map Switcher */}
          <div className="flex items-center bg-slate-900/90 border border-slate-700 rounded-xl p-0.5 shadow-xl backdrop-blur-md">
            <button
              onClick={() => setMapType('satellite')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'satellite' ? 'bg-amber-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Satellite
            </button>
            <button
              onClick={() => setMapType('streets')}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                mapType === 'streets' ? 'bg-amber-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              Normal
            </button>
          </div>

          {/* Run Earthquake Analysis Quick Trigger */}
          <button
            onClick={runEarthquakeAnalysis}
            className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-rose-600 hover:from-amber-400 hover:to-rose-500 text-slate-950 font-black text-xs shadow-xl shadow-amber-500/20 flex items-center space-x-1.5 transition-all"
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Run Earthquake Analysis</span>
          </button>
        </div>

        {/* Floating Layer Controls (Top Right) */}
        <div className="absolute top-4 right-4 z-20 hidden md:block">
          <div className="bg-slate-900/95 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md w-56 space-y-2 text-xs">
            <div className="flex items-center justify-between pb-1.5 border-b border-slate-800 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              <span className="flex items-center space-x-1">
                <Layers className="w-3.5 h-3.5 text-amber-400" />
                <span>Map Layers</span>
              </span>
            </div>
            <label className="flex items-center justify-between cursor-pointer text-slate-300 hover:text-white">
              <span className="flex items-center space-x-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
                <span>Epicenters & Magnitude</span>
              </span>
              <input
                type="checkbox"
                checked={layers.epicenters}
                onChange={() => toggleLayer('epicenters')}
                className="accent-amber-500 rounded"
              />
            </label>
          </div>
        </div>

        {/* Floating Legend (Bottom Left) */}
        <div className="absolute bottom-6 left-4 z-20 hidden sm:block">
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-3 shadow-2xl backdrop-blur-md text-[11px] space-y-1.5">
            <span className="font-bold text-slate-300 block mb-1">USGS magnitude categories:</span>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
              <span className="text-slate-400">Low Risk (M &lt; 4.0)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-yellow-500" />
              <span className="text-slate-400">Moderate (M 4.0–4.9)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-orange-500" />
              <span className="text-slate-400">High Risk (M 5.0–5.9)</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
              <span className="text-slate-400">Critical (M ≥ 6.0)</span>
            </div>
          </div>
        </div>

        {/* Map Container */}
        <div className="flex-1 h-[600px] lg:h-[calc(100vh-120px)] w-full">
          <div ref={mapContainerRef} className="w-full h-full" />
        </div>

        {/* Right-Hand Sidebar: Selected Epicenter & Seismic Telemetry */}
        <div className="w-full lg:w-96 bg-slate-900 border-t lg:border-t-0 lg:border-l border-slate-800 p-5 overflow-y-auto space-y-5">
            {liveEpicenters.length > 0 && (
              <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3 space-y-2">
                <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider">Recent Earthquake Locations</h3>
                <div className="space-y-1.5 max-h-40 overflow-y-auto">
                  {liveEpicenters.map((event) => (
                    <button
                      key={event.id}
                      onClick={() => setSelectedEpicenter(event)}
                      className={`w-full text-left px-2 py-1.5 rounded-lg text-xs transition-colors ${
                        selectedEpicenter?.id === event.id
                          ? 'bg-amber-500/10 text-amber-300 border border-amber-500/30'
                          : 'text-slate-300 hover:bg-slate-800'
                      }`}
                    >
                      <div className="font-bold">M {event.magnitude?.toFixed?.(1) ?? event.magnitude} — {event.location}</div>
                      <div className="text-[10px] text-slate-500">{event.dateTime}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

          {!selectedEpicenter ? (
            <p className="text-sm text-slate-400">
              {feedStatus === 'loading' && 'Loading live USGS earthquake feed…'}
              {feedStatus === 'empty' && 'No live USGS events in the current 24-hour catalog.'}
              {feedStatus === 'unavailable' && 'USGS all_day.geojson feed is currently unreachable.'}
              {feedStatus === 'no-polygon' && 'Select or save a field polygon to load polygon-specific earthquake telemetry.'}
            </p>
          ) : (
          <>
          <div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded border"
                style={{
                  backgroundColor: `${selectedEpicenter.color}20`,
                  color: selectedEpicenter.color,
                  borderColor: `${selectedEpicenter.color}40`
                }}
              >
                {selectedEpicenter.riskLevel}
              </span>
              <span className="text-[10px] text-slate-400">Live USGS all_day.geojson</span>
            </div>
            <h2 className="text-lg font-black text-white mt-1.5 flex items-center space-x-2">
              <span>{selectedEpicenter.name}</span>
            </h2>
            <p className="text-xs text-slate-400 flex items-center space-x-1 mt-0.5">
              <MapPin className="w-3.5 h-3.5 text-amber-400 shrink-0" />
              <span>{selectedEpicenter.location}</span>
            </p>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Magnitude</span>
              <span className="text-xl font-black text-amber-400 font-mono">
                M {selectedEpicenter.magnitude}
              </span>
              <span className="text-[10px] text-slate-500">{selectedEpicenter.magnitudeType}</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Focal Depth</span>
              <span className="text-xl font-black text-white font-mono">
                {selectedEpicenter.depthKm ?? 'Unavailable'} km
              </span>
              <span className="text-[10px] text-slate-500">USGS reported depth</span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Centroid distance</span>
              <span className="text-sm font-bold text-slate-200">
                {typeof selectedEpicenter.centroidDistanceKm === 'number' ? `${selectedEpicenter.centroidDistanceKm} km` : 'Unavailable'}
              </span>
            </div>
            <div className="bg-slate-950/80 p-3 rounded-xl border border-slate-800">
              <span className="text-[10px] text-slate-400 block">Hypocentral distance</span>
              <span className="text-sm font-bold text-slate-200 font-mono">
                {typeof selectedEpicenter.hypocentralDistanceKm === 'number' ? `${selectedEpicenter.hypocentralDistanceKm} km` : 'Unavailable'}
              </span>
            </div>
          </div>

          {/* Field-specific seismic measurement limitations */}
          <div className="space-y-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-amber-400 block">
              Selected polygon: {selectedField?.name || 'Unavailable'}
            </span>
            <div className="space-y-1.5 text-xs">
              <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800">
                <span className="text-slate-400">Reported local magnitude (Ml)</span>
                <span className="font-semibold text-slate-200">
                  {selectedEpicenter.localMagnitude ?? 'Not reported'}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800">
                <span className="text-slate-400">Measured seismic displacement</span>
                <span className="font-semibold text-amber-400">
                  {selectedEpicenter.seismicDisplacement?.status === 'DATA_UNAVAILABLE' ? 'Not provided by USGS feed' : 'Unavailable'}
                </span>
              </div>
            </div>
          </div>

          {/* Recommended Safety Actions */}
          <div className="space-y-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-rose-400 flex items-center space-x-1">
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
              <span>Recommended Farm Safety Actions:</span>
            </span>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {selectedEpicenter.safetyActions.map((action, i) => (
                <li key={i} className="flex items-start space-x-2 bg-slate-950/70 p-2 rounded-lg border border-slate-800">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{action}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Action Button */}
          <button
            onClick={runEarthquakeAnalysis}
            className="w-full py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-black text-xs shadow-lg shadow-amber-500/25 transition-all flex items-center justify-center space-x-2"
          >
            <Activity className="w-4 h-4" />
            <span>View USGS Event Telemetry</span>
          </button>
          </>
          )}
        </div>
      </div>

      {/* Earthquake Analysis Report Modal */}
      {showAnalysisModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-2xl w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-amber-500/20 text-amber-400 text-xl">
                  🌍
                </span>
                <div>
                  <h3 className="text-lg font-black text-white">
                    USGS Earthquake Telemetry Summary
                  </h3>
                  <span className="text-xs text-slate-400">
                    USGS event reference #{selectedEpicenter.id.toUpperCase()}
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

            {!analyzing && analysisReport && (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">USGS magnitude ({analysisReport.magnitudeType})</span>
                    <strong className="text-sm text-amber-400">M {analysisReport.epicenter.magnitude}</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Centroid distance</span>
                    <strong className="text-sm text-white">{analysisReport.epicenterDistanceKm ?? 'Unavailable'} km</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Hypocentral distance</span>
                    <strong className="text-sm text-rose-400">{analysisReport.hypocentralDistanceKm ?? 'Unavailable'} km</strong>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-xl border border-slate-800">
                    <span className="text-[10px] text-slate-400 block">Ground displacement</span>
                    <strong className="text-sm text-emerald-400">{analysisReport.displacement?.status === 'DATA_UNAVAILABLE' ? 'Not provided' : 'Unavailable'}</strong>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-1.5">
                  <span className="font-bold text-white block">Measurement limits:</span>
                  <p className="text-slate-300">
                    This report contains the selected USGS catalog event and its distance from the selected polygon centroid. The feed does not provide a field-level displacement measurement, PGA, liquefaction estimate, or damage assessment.
                  </p>
                </div>

                <div className="flex justify-end space-x-2 pt-2">
                  <button
                    onClick={() => onNavigate('gov-support', { disaster: 'Earthquake' })}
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
