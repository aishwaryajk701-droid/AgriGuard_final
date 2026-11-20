import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  Layers,
  MapPin,
  AlertTriangle,
  Droplets,
  Activity,
  Flame,
  CloudRain,
  Sprout,
  ShieldAlert,
  Maximize2
} from 'lucide-react';

export default function MultiHazardMap({ fields = [], events = [], onSelectField, onSelectEvent }) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersGroupRef = useRef({});

  // Layer Visibility Controls
  const [layers, setLayers] = useState({
    fields: true,
    flood: true,
    drought: true,
    earthquake: true,
    volcano: true,
    rainfall: true,
    landslide: true,
    cropDamage: true,
    soilHealth: true
  });

  const toggleLayer = (layerKey) => {
    setLayers((prev) => ({ ...prev, [layerKey]: !prev[layerKey] }));
  };

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      // Initialize Leaflet map
      const map = L.map(mapContainerRef.current, {
        center: [16.5062, 80.6480],
        zoom: 7,
        zoomControl: true
      });

      // CartoDB Dark Matter tiles matching dark theme
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors &copy; CARTO',
        maxZoom: 19
      }).addTo(map);

      mapInstanceRef.current = map;
      layersGroupRef.current = {
        fields: L.layerGroup().addTo(map),
        flood: L.layerGroup().addTo(map),
        drought: L.layerGroup().addTo(map),
        earthquake: L.layerGroup().addTo(map),
        volcano: L.layerGroup().addTo(map),
        rainfall: L.layerGroup().addTo(map),
        landslide: L.layerGroup().addTo(map),
        cropDamage: L.layerGroup().addTo(map),
        soilHealth: L.layerGroup().addTo(map)
      };
    }

    return () => {
      // Map cleanup on unmount
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // Update Map Layers whenever fields, events, or layer toggles change
  useEffect(() => {
    const map = mapInstanceRef.current;
    const groups = layersGroupRef.current;
    if (!map || !groups.fields) return;

    // Clear all layer groups
    Object.values(groups).forEach((g) => g.clearLayers());

    // 1. Fields Layer
    if (layers.fields && fields.length > 0) {
      fields.forEach((f) => {
        const marker = L.circleMarker([f.latitude, f.longitude], {
          radius: 9,
          fillColor: '#10b981',
          color: '#ffffff',
          weight: 2,
          opacity: 1,
          fillOpacity: 0.9
        });
        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 160px; color: #0f172a;">
            <strong style="color: #059669; font-size: 13px;">🌾 ${f.name}</strong><br/>
            <span style="font-size: 11px; color: #475569;">${f.location_name}</span><br/>
            <span style="font-size: 11px;">Area: <b>${f.area_hectares} ha</b></span><br/>
            <span style="font-size: 10px; color: #64748b; font-family: monospace;">${f.latitude.toFixed(4)}, ${f.longitude.toFixed(4)}</span>
          </div>
        `);
        marker.addTo(groups.fields);
      });
    }

    // 2. Flood Layer (Blue polygons / buffer circles)
    if (layers.flood) {
      const floodCircle = L.circle([16.5062, 80.6480], {
        radius: 35000,
        fillColor: '#3b82f6',
        color: '#1d4ed8',
        weight: 1.5,
        opacity: 0.8,
        fillOpacity: 0.35,
        dashArray: '4, 4'
      });
      floodCircle.bindPopup(`
        <div style="font-family: sans-serif; min-width: 180px; color: #0f172a;">
          <strong style="color: #1d4ed8; font-size: 13px;">🌊 Krishna Basin Inundation Zone</strong><br/>
          <span style="font-size: 11px; color: #dc2626;">Status: <b>HIGH RISK (Active Alert)</b></span><br/>
          <span style="font-size: 11px;">Affected Radius: <b>35 km</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: Copernicus EMS & CWC</span>
        </div>
      `);
      floodCircle.addTo(groups.flood);
    }

    // 3. Earthquake Layer (Amber/Red seismic waves and epicenter)
    if (layers.earthquake) {
      const eqCenter = [16.7100, 81.0950];
      const eqEpicenter = L.circleMarker(eqCenter, {
        radius: 11,
        fillColor: '#ef4444',
        color: '#ffffff',
        weight: 2.5,
        fillOpacity: 0.95
      });
      eqEpicenter.bindPopup(`
        <div style="font-family: sans-serif; min-width: 180px; color: #0f172a;">
          <strong style="color: #b91c1c; font-size: 13px;">🌎 Seismic Epicenter M 4.6</strong><br/>
          <span style="font-size: 11px;">Depth: <b>12 km (Shallow)</b></span><br/>
          <span style="font-size: 11px;">Felt Radius: <b>60 km</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: NCS / USGS Feed</span>
        </div>
      `);
      eqEpicenter.addTo(groups.earthquake);

      // Seismic wave rings
      L.circle(eqCenter, {
        radius: 60000,
        fillColor: '#f97316',
        color: '#ea580c',
        weight: 1,
        fillOpacity: 0.15,
        dashArray: '6, 6'
      }).addTo(groups.earthquake);
    }

    // 4. Volcano Layer (Volcanic plume & ash fallout)
    if (layers.volcano) {
      const volcCenter = [12.2780, 93.8580];
      const volcMarker = L.circleMarker(volcCenter, {
        radius: 10,
        fillColor: '#f59e0b',
        color: '#78350f',
        weight: 2,
        fillOpacity: 0.95
      });
      volcMarker.bindPopup(`
        <div style="font-family: sans-serif; min-width: 180px; color: #0f172a;">
          <strong style="color: #b45309; font-size: 13px;">🌋 Barren Island Volcanic Arc</strong><br/>
          <span style="font-size: 11px;">Alert Code: <b>YELLOW (Advisory)</b></span><br/>
          <span style="font-size: 11px;">Ash Dispersion Range: <b>250 km SE</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: Darwin VAAC / GSI</span>
        </div>
      `);
      volcMarker.addTo(groups.volcano);
    }

    // 5. Rainfall Layer (Precipitation intensity)
    if (layers.rainfall) {
      const rainArea = L.circle([17.6868, 83.2185], {
        radius: 45000,
        fillColor: '#06b6d4',
        color: '#0891b2',
        weight: 1,
        fillOpacity: 0.25
      });
      rainArea.bindPopup(`
        <div style="font-family: sans-serif; min-width: 180px; color: #0f172a;">
          <strong style="color: #0891b2; font-size: 13px;">🌧️ Heavy Downpour Zone (>120mm/24h)</strong><br/>
          <span style="font-size: 11px; color: #ea580c;">Cloudburst Warning Active</span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: IMD / Open-Meteo</span>
        </div>
      `);
      rainArea.addTo(groups.rainfall);
    }

    // 6. Crop Damage Layer
    if (layers.cropDamage) {
      const dmgArea = L.circle([16.5200, 80.6600], {
        radius: 15000,
        fillColor: '#f43f5e',
        color: '#e11d48',
        weight: 1.5,
        fillOpacity: 0.35,
        dashArray: '3, 3'
      });
      dmgArea.bindPopup(`
        <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
          <strong style="color: #e11d48; font-size: 13px;">🌾 Severe Crop Lodging Zone</strong><br/>
          <span style="font-size: 11px;">Estimated Biomass Loss: <b>57%</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: Sentinel-2 NDVI Diff</span>
        </div>
      `);
      dmgArea.addTo(groups.cropDamage);
    }

    // 7. Soil Health Layer
    if (layers.soilHealth) {
      const soilArea = L.circle([16.4800, 80.6200], {
        radius: 20000,
        fillColor: '#10b981',
        color: '#059669',
        weight: 1,
        fillOpacity: 0.2
      });
      soilArea.bindPopup(`
        <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
          <strong style="color: #059669; font-size: 13px;">🌱 Alluvial Delta Soil Zone</strong><br/>
          <span style="font-size: 11px;">Organic Carbon: <b>0.82%</b></span><br/>
          <span style="font-size: 11px;">pH: <b>7.2 (Neutral / Healthy)</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: ISRIC SoilGrids 250m</span>
        </div>
      `);
      soilArea.addTo(groups.soilHealth);
    }

    // 8. Landslide Layer (GSI NLSM Susceptibility & Debris Flow Slopes)
    if (layers.landslide && groups.landslide) {
      const landslidePoints = [
        { lat: 11.5300, lon: 76.1500, title: 'Wayanad Western Ghats Slope', sev: 'SEVERE (Critical)', rad: 25000 },
        { lat: 17.9250, lon: 82.9500, title: 'Eastern Ghats Terraced Slope', sev: 'MODERATE', rad: 20000 },
        { lat: 31.1048, lon: 77.1734, title: 'Shimla Escarpment Debris Flow', sev: 'HIGH', rad: 22000 }
      ];
      landslidePoints.forEach(pt => {
        const marker = L.circle([pt.lat, pt.lon], {
          radius: pt.rad,
          fillColor: '#047857',
          color: '#065f46',
          weight: 1.5,
          fillOpacity: 0.35,
          dashArray: '5, 5'
        });
        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 175px; color: #0f172a;">
            <strong style="color: #047857; font-size: 13px;">⛰️ ${pt.title}</strong><br/>
            <span style="font-size: 11px; color: #dc2626;">Risk: <b>${pt.sev}</b></span><br/>
            <span style="font-size: 11px;">Trigger Threshold: <b>150mm / 24h</b></span><br/>
            <span style="font-size: 10px; color: #64748b;">Source: GSI NLSM & State SDMA</span>
          </div>
        `);
        marker.addTo(groups.landslide);
      });
    }

    // 9. Drought Layer (Soil Moisture Deficit & Semi-Arid Stress)
    if (layers.drought && groups.drought) {
      const droughtPoints = [
        { lat: 15.8281, lon: 78.0373, title: 'Rayalaseema Semi-Arid Moisture Deficit', sev: 'MODERATE', rad: 45000 },
        { lat: 19.8762, lon: 75.3433, title: 'Marathwada Kharif Moisture Stress Zone', sev: 'HIGH', rad: 40000 },
        { lat: 25.4484, lon: 78.5685, title: 'Bundelkhand Chronic Pre-Kharif Drought', sev: 'MODERATE', rad: 50000 }
      ];
      droughtPoints.forEach(pt => {
        const marker = L.circle([pt.lat, pt.lon], {
          radius: pt.rad,
          fillColor: '#d97706',
          color: '#b45309',
          weight: 1.5,
          fillOpacity: 0.3,
          dashArray: '4, 4'
        });
        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 175px; color: #0f172a;">
            <strong style="color: #d97706; font-size: 13px;">☀️ ${pt.title}</strong><br/>
            <span style="font-size: 11px; color: #ea580c;">Severity: <b>${pt.sev}</b></span><br/>
            <span style="font-size: 11px;">Root-Zone Moisture: <b>< 16% Volumetric</b></span><br/>
            <span style="font-size: 10px; color: #64748b;">Source: NDAMS / ICAR & Open-Meteo LSM</span>
          </div>
        `);
        marker.addTo(groups.drought);
      });
    }

    // 10. Dynamic Events Overlay (render any additional queried events)
    if (events && events.length > 0) {
      events.forEach(ev => {
        const dtype = (ev.disaster_type || '').toLowerCase();
        let targetGroup = null;
        let color = '#3b82f6';
        if (dtype.includes('flood') && layers.flood) { targetGroup = groups.flood; color = '#2563eb'; }
        else if (dtype.includes('drought') && layers.drought) { targetGroup = groups.drought; color = '#d97706'; }
        else if (dtype.includes('earthquake') && layers.earthquake) { targetGroup = groups.earthquake; color = '#ef4444'; }
        else if (dtype.includes('volcano') && layers.volcano) { targetGroup = groups.volcano; color = '#f59e0b'; }
        else if (dtype.includes('rain') && layers.rainfall) { targetGroup = groups.rainfall; color = '#06b6d4'; }
        else if (dtype.includes('landslide') && layers.landslide) { targetGroup = groups.landslide; color = '#059669'; }

        if (targetGroup && ev.latitude && ev.longitude) {
          const marker = L.circleMarker([ev.latitude, ev.longitude], {
            radius: 8,
            fillColor: color,
            color: '#ffffff',
            weight: 2,
            fillOpacity: 0.9
          });
          marker.bindPopup(`
            <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
              <strong style="font-size: 12px; color: ${color};">${ev.title}</strong><br/>
              <span style="font-size: 11px;">Severity: <b>${ev.severity}</b></span><br/>
              <span style="font-size: 10px; color: #64748b;">${ev.location_name}</span>
            </div>
          `);
          marker.addTo(targetGroup);
        }
      });
    }
  }, [layers, fields, events]);

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 sm:p-7 space-y-5">
      {/* Title & Legend Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              Interactive GIS Telemetry & Spatial Intelligence
            </span>
            <span className="text-[10px] px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold uppercase">
              Live Geospatial Overlay
            </span>
          </div>
          <h2 className="text-xl font-black text-white mt-0.5 flex items-center space-x-2">
            <MapPin className="w-5 h-5 text-emerald-400" />
            <span>🗺️ Live Multi-Hazard Agricultural Map</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Toggle multi-hazard layers to visualize flood inundations, seismic zones, volcanic plumes, and field crop damage.
          </p>
        </div>
      </div>

      {/* Layer Toggle Pills */}
      <div className="flex flex-wrap items-center gap-2 bg-slate-950 p-2.5 rounded-2xl border border-slate-800">
        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider pl-2 pr-1 flex items-center space-x-1">
          <Layers className="w-3.5 h-3.5 text-emerald-400" />
          <span>Layers:</span>
        </span>

        {[
          { key: 'fields', label: 'Registered Fields', color: 'bg-emerald-500 text-white' },
          { key: 'flood', label: 'Flood Zones', color: 'bg-blue-500 text-white' },
          { key: 'drought', label: 'Drought Stress', color: 'bg-amber-600 text-white' },
          { key: 'earthquake', label: 'Earthquake Events', color: 'bg-rose-500 text-white' },
          { key: 'volcano', label: 'Volcano Zones', color: 'bg-amber-500 text-white' },
          { key: 'rainfall', label: 'Rainfall Intensity', color: 'bg-cyan-500 text-white' },
          { key: 'landslide', label: 'Landslide Slopes', color: 'bg-emerald-700 text-white' },
          { key: 'cropDamage', label: 'Crop Damage', color: 'bg-rose-600 text-white' },
          { key: 'soilHealth', label: 'Soil Health', color: 'bg-teal-500 text-white' }
        ].map((item) => {
          const isChecked = layers[item.key];
          return (
            <button
              key={item.key}
              onClick={() => toggleLayer(item.key)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center space-x-1.5 border ${
                isChecked
                  ? `${item.color} border-transparent shadow-sm`
                  : 'bg-slate-900 text-slate-500 border-slate-800 hover:text-slate-300'
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${isChecked ? 'bg-white' : 'bg-slate-600'}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* Map Canvas Container */}
      <div className="relative aspect-[16/9] sm:aspect-[21/9] w-full rounded-2xl overflow-hidden border border-slate-800 shadow-xl">
        <div ref={mapContainerRef} className="w-full h-full z-10" />

        {/* Floating Map Legend in bottom right */}
        <div className="absolute bottom-3 right-3 z-20 bg-slate-950/90 border border-slate-800 backdrop-blur-md rounded-xl p-3 text-[11px] space-y-1.5 hidden sm:block text-slate-300 shadow-xl">
          <span className="font-bold text-white block mb-1">Live Map Legend</span>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" />
            <span>Farmer Agricultural Plot</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-blue-500 inline-block" />
            <span>Active Flood Runoff Zone</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" />
            <span>Seismic Event Epicenter</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" />
            <span>Volcanic Hazard Arc</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-700 inline-block" />
            <span>Landslide Susceptibility Zone</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-600 inline-block" />
            <span>Agricultural Drought Zone</span>
          </div>
        </div>
      </div>
    </div>
  );
}
