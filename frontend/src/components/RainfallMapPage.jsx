import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import {
  CloudRain,
  Layers,
  MapPin,
  AlertTriangle,
  ShieldAlert,
  Building,
  CheckCircle2,
  X,
  Maximize2,
  TrendingUp,
  FileText,
  Activity,
  Droplets
} from 'lucide-react';

const rainfallZones = [
  {
    id: 'rz-1',
    name: 'Western Ghats Heavy Rain Corridor',
    severity: 'Cloudburst Warning',
    color: '#06b6d4',
    fillOpacity: 0.35,
    rainfall24h: 135,
    runoffRisk: 'High',
    coordinates: [
      [19.5, 73.4],
      [19.5, 74.0],
      [19.0, 74.0],
      [19.0, 73.4]
    ]
  },
  {
    id: 'rz-2',
    name: 'Coastal Odisha Accumulation Zone',
    severity: 'Heavy Rain',
    color: '#3b82f6',
    fillOpacity: 0.3,
    rainfall24h: 95,
    runoffRisk: 'Moderate',
    coordinates: [
      [20.5, 85.5],
      [20.5, 87.0],
      [19.5, 87.0],
      [19.5, 85.5]
    ]
  },
  {
    id: 'rz-3',
    name: 'Coastal Andhra Pradesh Rainfall Zone',
    severity: 'Heavy Rain',
    color: '#2563eb',
    fillOpacity: 0.28,
    rainfall24h: 78,
    runoffRisk: 'Moderate',
    coordinates: [
      [16.5, 81.5],
      [16.5, 82.5],
      [15.5, 82.5],
      [15.5, 81.5]
    ]
  }
];

export default function RainfallMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const [mapType, setMapType] = useState('satellite');
  const [selectedZone, setSelectedZone] = useState(rainfallZones[0]);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    const map = L.map(mapContainerRef.current, {
      center: [18.5, 79.5],
      zoom: 6,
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
        : '&copy; OpenStreetMap contributors';

    L.tileLayer(tileUrl, { attribution, maxZoom: 19 }).addTo(map);

    const layerGroup = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;

    rainfallZones.forEach((zone) => {
      const polygon = L.polygon(zone.coordinates, {
        color: zone.color,
        weight: 2,
        fillColor: zone.color,
        fillOpacity: zone.fillOpacity
      }).addTo(layerGroup);

      polygon.bindPopup(
        `<strong>${zone.name}</strong><br/>Severity: ${zone.severity}<br/>24h rainfall: ${zone.rainfall24h} mm<br/>Runoff risk: ${zone.runoffRisk}`
      );

      polygon.on('click', () => setSelectedZone(zone));
    });

    const legend = L.control({ position: 'bottomright' });
    legend.onAdd = function () {
      const div = L.DomUtil.create('div', 'info legend');
      div.style.background = 'rgba(15, 23, 42, 0.9)';
      div.style.padding = '10px';
      div.style.borderRadius = '8px';
      div.style.color = '#e2e8f0';
      div.style.fontSize = '12px';
      div.innerHTML = `
        <div style="font-weight:700;margin-bottom:6px;">Rainfall Severity</div>
        <div><span style="background:#06b6d4;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Cloudburst Warning (&gt;100mm)</div>
        <div><span style="background:#3b82f6;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Heavy Rain (50-100mm)</div>
        <div><span style="background:#22c55e;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Moderate Rain (&lt;50mm)</div>
      `;
      return div;
    };
    legend.addTo(map);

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

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="max-w-7xl mx-auto px-4 py-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-black text-white flex items-center space-x-2">
              <CloudRain className="w-6 h-6 text-cyan-400" />
              <span>Rainfall Map</span>
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Precipitation accumulation, cloudburst risk, and runoff zones.
            </p>
          </div>
          <button
            onClick={() => onNavigate('dashboard')}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold"
          >
            Back to Dashboard
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
            <div className="flex items-center justify-between px-4 py-2 border-b border-slate-800">
              <span className="text-xs font-bold text-slate-300">Interactive Rainfall Risk Map</span>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setMapType('satellite')}
                  className={`px-2 py-1 text-[10px] rounded ${mapType === 'satellite' ? 'bg-emerald-500 text-white' : 'bg-slate-800 text-slate-300'}`}
                >
                  Satellite
                </button>
                <button
                  onClick={() => setMapType('streets')}
                  className={`px-2 py-1 text-[10px] rounded ${mapType === 'streets' ? 'bg-emerald-500 text-white' : 'bg-slate-800 text-slate-300'}`}
                >
                  Streets
                </button>
              </div>
            </div>
            <div ref={mapContainerRef} className="h-[520px] w-full" />
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-4">
            <h2 className="text-sm font-black text-white">Selected Rainfall Zone</h2>
            <div className="space-y-2 text-xs text-slate-300">
              <div className="font-bold text-cyan-400">{selectedZone.name}</div>
              <div>Severity: {selectedZone.severity}</div>
              <div>24h rainfall: {selectedZone.rainfall24h} mm</div>
              <div>Runoff risk: {selectedZone.runoffRisk}</div>
            </div>

            <div className="border-t border-slate-800 pt-3">
              <h3 className="text-xs font-bold text-slate-400 uppercase mb-2">Legend</h3>
              <div className="space-y-1 text-xs text-slate-300">
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#06b6d4' }} />Severe Rainfall</div>
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#3b82f6' }} />Heavy Rain</div>
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#22c55e' }} />Moderate Rain</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

