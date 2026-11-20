import React, { useState, useEffect, useRef } from 'react';
import { X, MapPin, Navigation, Check, Layers, AlertCircle, Trash2 } from 'lucide-react';
import L from 'leaflet';

export default function FieldMapModal({ onClose, onSaveField }) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markerRef = useRef(null);
  const polygonRef = useRef(null);

  const [fieldName, setFieldName] = useState('');
  const [locationName, setLocationName] = useState('');
  const [lat, setLat] = useState(16.5062); // Default agricultural belt coordinate
  const [lon, setLon] = useState(80.6480);
  const [areaHectares, setAreaHectares] = useState(1.5);
  const [polygonCoords, setPolygonCoords] = useState([]);
  const [isDrawing, setIsDrawing] = useState(false);
  const [loadingGps, setLoadingGps] = useState(false);
  const [error, setError] = useState('');

  // Initialize Leaflet map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    // Create Leaflet map instance
    const map = L.map(mapContainerRef.current).setView([lat, lon], 14);
    mapInstanceRef.current = map;

    // OpenStreetMap standard tile layer
    const osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap contributors',
    });

    // Esri World Imagery (Satellite tiles)
    const satLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 18,
      attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community',
    });

    // Default to satellite tiles for agricultural context
    satLayer.addTo(map);

    const baseMaps = {
      "Satellite": satLayer,
      "Street Map": osmLayer
    };
    L.control.layers(baseMaps).addTo(map);

    // Initial Marker
    const icon = L.divIcon({
      className: 'custom-pin',
      html: `<div style="background-color: #10b981; width: 16px; height: 16px; border: 3px solid white; border-radius: 50%; box-shadow: 0 0 10px rgba(0,0,0,0.5);"></div>`,
      iconSize: [16, 16],
      iconAnchor: [8, 8]
    });
    const marker = L.marker([lat, lon], { icon, draggable: true }).addTo(map);
    markerRef.current = marker;

    marker.on('dragend', (e) => {
      const position = e.target.getLatLng();
      setLat(Number(position.lat.toFixed(6)));
      setLon(Number(position.lng.toFixed(6)));
    });

    // Map click handler for polygon drawing or marker placement
    map.on('click', (e) => {
      const { lat: clickLat, lng: clickLng } = e.latlng;
      if (isDrawing) {
        setPolygonCoords((prev) => [...prev, [clickLat, clickLng]]);
      } else {
        setLat(Number(clickLat.toFixed(6)));
        setLon(Number(clickLng.toFixed(6)));
        marker.setLatLng([clickLat, clickLng]);
      }
    });

    return () => {
      map.remove();
    };
  }, []);

  // Update marker when lat/lon inputs change
  useEffect(() => {
    if (markerRef.current && mapInstanceRef.current) {
      markerRef.current.setLatLng([lat, lon]);
    }
  }, [lat, lon]);

  // Update polygon overlay when points are drawn
  useEffect(() => {
    if (!mapInstanceRef.current) return;
    const map = mapInstanceRef.current;

    if (polygonRef.current) {
      map.removeLayer(polygonRef.current);
      polygonRef.current = null;
    }

    if (polygonCoords.length > 2) {
      const poly = L.polygon(polygonCoords, {
        color: '#39FF14',
        fillColor: '#39FF14',
        fillOpacity: 0.25,
        weight: 2
      }).addTo(map);
      polygonRef.current = poly;

      // Approximate polygon area in hectares
      const calcAreaHectares = calculatePolygonArea(polygonCoords);
      if (calcAreaHectares > 0) {
        setAreaHectares(Number(calcAreaHectares.toFixed(2)));
      }
    }
  }, [polygonCoords]);

  // Shoelace area formula on projected lat/lon coordinates
  function calculatePolygonArea(coords) {
    if (coords.length < 3) return 0;
    const radius = 6378137; // Earth radius in meters
    let total = 0;
    for (let i = 0; i < coords.length; i++) {
      const p1 = coords[i];
      const p2 = coords[(i + 1) % coords.length];
      const lat1 = (p1[0] * Math.PI) / 180;
      const lat2 = (p2[0] * Math.PI) / 180;
      const lon1 = (p1[1] * Math.PI) / 180;
      const lon2 = (p2[1] * Math.PI) / 180;
      total += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
    }
    const areaM2 = Math.abs((total * radius * radius) / 2.0);
    return areaM2 / 10000; // 10,000 m2 = 1 hectare
  }

  // GPS / Geolocation
  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser");
      return;
    }
    setLoadingGps(true);
    setError('');

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const curLat = Number(pos.coords.latitude.toFixed(6));
        const curLon = Number(pos.coords.longitude.toFixed(6));
        setLat(curLat);
        setLon(curLon);
        if (mapInstanceRef.current) {
          mapInstanceRef.current.setView([curLat, curLon], 16);
          if (markerRef.current) markerRef.current.setLatLng([curLat, curLon]);
        }
        setLoadingGps(false);
      },
      (err) => {
        setLoadingGps(false);
        setError("Could not retrieve current GPS position. Please enter manually or click on map.");
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  const handleClearPolygon = () => {
    setPolygonCoords([]);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!fieldName.trim()) {
      setError("Please provide a field name");
      return;
    }
    if (!locationName.trim()) {
      setError("Please provide a location/village/district name");
      return;
    }

    const boundaryGeoJSON = polygonCoords.length >= 3 ? JSON.stringify({
      type: "Polygon",
      coordinates: [[...polygonCoords.map(c => [c[1], c[0]]), [polygonCoords[0][1], polygonCoords[0][0]]]]
    }) : null;

    onSaveField({
      name: fieldName.trim(),
      location_name: locationName.trim(),
      latitude: lat,
      longitude: lon,
      area_hectares: areaHectares,
      boundary_geojson: boundaryGeoJSON
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="relative w-full max-w-4xl bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-950/70">
          <div className="flex items-center space-x-2">
            <MapPin className="w-5 h-5 text-emerald-400" />
            <h3 className="text-base font-bold text-white">Add New Agricultural Field</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="grid grid-cols-1 lg:grid-cols-12 flex-1 overflow-hidden">
          {/* Map Section */}
          <div className="lg:col-span-7 h-72 lg:h-auto relative bg-slate-950 flex flex-col">
            <div ref={mapContainerRef} className="w-full h-full min-h-[300px]" />

            {/* Map Floating Toolbar */}
            <div className="absolute top-3 left-3 z-[1000] flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleUseCurrentLocation}
                disabled={loadingGps}
                className="px-3 py-1.5 rounded-lg bg-slate-900/90 hover:bg-slate-800 text-emerald-400 text-xs font-semibold border border-slate-700 shadow-md backdrop-blur-md flex items-center space-x-1.5"
              >
                <Navigation className="w-3.5 h-3.5" />
                <span>{loadingGps ? "Locating..." : "Use Current GPS"}</span>
              </button>

              <button
                type="button"
                onClick={() => setIsDrawing(!isDrawing)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border shadow-md backdrop-blur-md flex items-center space-x-1.5 transition-colors ${
                  isDrawing
                    ? 'bg-emerald-500 text-white border-emerald-400'
                    : 'bg-slate-900/90 text-slate-300 border-slate-700 hover:bg-slate-800'
                }`}
              >
                <Layers className="w-3.5 h-3.5" />
                <span>{isDrawing ? "Finish Drawing Boundary" : "Draw Field Boundary"}</span>
              </button>

              {polygonCoords.length > 0 && (
                <button
                  type="button"
                  onClick={handleClearPolygon}
                  className="px-2 py-1.5 rounded-lg bg-rose-500/20 text-rose-300 hover:bg-rose-500/30 text-xs font-semibold border border-rose-500/40"
                  title="Clear Boundary Points"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {/* Drawing tip banner */}
            {isDrawing && (
              <div className="absolute bottom-3 left-3 right-3 z-[1000] bg-emerald-950/90 border border-emerald-500/50 text-emerald-200 text-[11px] p-2 rounded-lg text-center backdrop-blur-md">
                Click multiple corners on the map around your field boundary to form a closed polygon.
              </div>
            )}
          </div>

          {/* Form Section */}
          <div className="lg:col-span-5 p-5 bg-slate-900/90 overflow-y-auto flex flex-col justify-between border-t lg:border-t-0 lg:border-l border-slate-800">
            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Field / Farm Name *
                </label>
                <input
                  type="text"
                  required
                  value={fieldName}
                  onChange={(e) => setFieldName(e.target.value)}
                  placeholder="e.g. North Riverbank Paddy Field"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Location / Village / District *
                </label>
                <input
                  type="text"
                  required
                  value={locationName}
                  onChange={(e) => setLocationName(e.target.value)}
                  placeholder="e.g. Krishna Valley, Vijayawada"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Latitude
                  </label>
                  <input
                    type="number"
                    step="0.000001"
                    required
                    value={lat}
                    onChange={(e) => setLat(parseFloat(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm font-mono text-emerald-400 focus:outline-none focus:border-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Longitude
                  </label>
                  <input
                    type="number"
                    step="0.000001"
                    required
                    value={lon}
                    onChange={(e) => setLon(parseFloat(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm font-mono text-emerald-400 focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Estimated Area (Hectares)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={areaHectares}
                  onChange={(e) => setAreaHectares(parseFloat(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500"
                />
                <span className="text-[11px] text-slate-400 mt-1 block">
                  {polygonCoords.length > 2
                    ? `Calculated from ${polygonCoords.length} boundary vertices`
                    : "Approximate 1 hectare ~ 2.47 acres"}
                </span>
              </div>

              <button
                type="submit"
                className="w-full mt-4 py-2.5 px-4 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-bold text-sm shadow-lg shadow-emerald-500/25 flex items-center justify-center space-x-2 transition-all"
              >
                <Check className="w-4 h-4" />
                <span>Save Field Record</span>
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
