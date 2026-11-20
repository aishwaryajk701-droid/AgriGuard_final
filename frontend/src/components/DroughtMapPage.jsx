import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useLanguage } from '../context/LanguageContext';
import {
  Sun,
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

const droughtZones = [
  {
    id: 'dz-1',
    name: 'Marathwada Drought Zone - Maharashtra',
    severity: 'Severe Drought',
    color: '#92400e',
    fillOpacity: 0.35,
    spi3: -2.3,
    soilMoisture: 11.4,
    coordinates: [
      [19.8, 75.0],
      [19.8, 77.0],
      [18.8, 77.0],
      [18.8, 75.0]
    ]
  },
  {
    id: 'dz-2',
    name: 'Interior Karnataka Moisture Deficit',
    severity: 'Moderate Drought',
    color: '#f59e0b',
    fillOpacity: 0.3,
    spi3: -1.4,
    soilMoisture: 18.2,
    coordinates: [
      [15.5, 75.0],
      [15.5, 77.5],
      [14.0, 77.5],
      [14.0, 75.0]
    ]
  },
  {
    id: 'dz-3',
    name: 'Rayalaseema Root-Zone Deficit - Andhra Pradesh',
    severity: 'Severe Drought',
    color: '#b45309',
    fillOpacity: 0.32,
    spi3: -2.0,
    soilMoisture: 12.1,
    coordinates: [
      [15.2, 77.8],
      [15.2, 79.2],
      [13.8, 79.2],
      [13.8, 77.8]
    ]
  }
];

export default function DroughtMapPage({ onNavigate }) {
  const { t } = useLanguage();
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const [mapType, setMapType] = useState('satellite');
  const [selectedZone, setSelectedZone] = useState(droughtZones[0]);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    const map = L.map(mapContainerRef.current, {
      center: [16.5, 81.0],
      zoom: 7,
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

    droughtZones.forEach((zone) => {
      const polygon = L.polygon(zone.coordinates, {
        color: zone.color,
        weight: 2,
        fillColor: zone.color,
        fillOpacity: zone.fillOpacity
      }).addTo(layerGroup);

      polygon.bindPopup(
        `<strong>${zone.name}</strong><br/>Severity: ${zone.severity}<br/>SPI-3: ${zone.spi3}<br/>Soil moisture: ${zone.soilMoisture}%`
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
        <div style="font-weight:700;margin-bottom:6px;">Drought Severity</div>
        <div><span style="background:#92400e;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Severe Drought (&lt;15%)</div>
        <div><span style="background:#f59e0b;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Moderate Drought (15-25%)</div>
        <div><span style="background:#22c55e;display:inline-block;width:12px;height:12px;margin-right:6px;"></span>Normal (&gt;25%)</div>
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
              <Sun className="w-6 h-6 text-amber-400" />
              <span>Drought Map</span>
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              SPI-3 anomaly and root-zone soil moisture deficit zones.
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
              <span className="text-xs font-bold text-slate-300">Interactive Drought Risk Map</span>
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
            <h2 className="text-sm font-black text-white">Selected Drought Zone</h2>
            <div className="space-y-2 text-xs text-slate-300">
              <div className="font-bold text-amber-400">{selectedZone.name}</div>
              <div>Severity: {selectedZone.severity}</div>
              <div>SPI-3: {selectedZone.spi3}</div>
              <div>Root-zone soil moisture: {selectedZone.soilMoisture}%</div>
            </div>

            <div className="border-t border-slate-800 pt-3">
              <h3 className="text-xs font-bold text-slate-400 uppercase mb-2">Legend</h3>
              <div className="space-y-1 text-xs text-slate-300">
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#ef4444' }} />Severe Drought</div>
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#f59e0b' }} />Moderate Drought</div>
                <div><span className="inline-block w-3 h-3 mr-2 align-middle" style={{ backgroundColor: '#22c55e' }} />Normal</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

