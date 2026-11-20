import React, { useState, useEffect, useRef, useCallback } from 'react';
import { api } from '../services/api';
import FieldMapModal from './FieldMapModal';
import AnalysisReportView from './AnalysisReportView';
import CameraModal from './CameraModal';
import DataTransparencyBadge from './DataTransparencyBadge';
import SingleSatelliteMultiHazardPanel from './SingleSatelliteMultiHazardPanel';
import { useLanguage } from '../context/LanguageContext';
import {
  MapPin,
  Plus,
  Satellite,
  Upload,
  Camera,
  Layers,
  Calendar,
  AlertTriangle,
  CheckCircle2,
  Trash2,
  ArrowRight,
  Droplets,
  Sprout,
  Navigation,
  RefreshCw,
  Sliders,
  Compass,
  HelpCircle,
  Check,
  TrendingUp,
  BookmarkPlus,
  Search,
  X
} from 'lucide-react';
import L from 'leaflet';
import { geocodeIndianLocations } from '../utils/geocoder';

function getSaveFieldErrorMessage(error) {
  const detail = error?.response?.data?.detail ?? error?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const location = Array.isArray(item.loc) ? item.loc.join('.') : '';
      return [location, item.msg || JSON.stringify(item)].filter(Boolean).join(': ');
    }).join('; ');
  }
  if (detail && typeof detail === 'object') return JSON.stringify(detail);
  return error?.message || 'Could not save field';
}

const FULL_ANALYSIS_STORAGE_KEY = 'agriguard_full_analysis';

function resolvePreviewUrl(url) {
  if (!url || /^(https?:|data:|blob:|\/\/)/i.test(url)) return url;
  return url.startsWith('/') ? url : `/${url}`;
}

function readCachedFullAnalysis(fieldId = null) {
  try {
    const stored = JSON.parse(localStorage.getItem(FULL_ANALYSIS_STORAGE_KEY) || 'null');
    if (!stored?.result || !stored.field_id) return null;
    if (fieldId != null && String(stored.field_id) !== String(fieldId)) return null;
    return stored;
  } catch (storageError) {
    console.warn('Could not restore cached field analysis:', storageError);
    return null;
  }
}

function hasSoilTelemetry(analysis) {
  if (!analysis || analysis.soil_data_available === false) return false;
  const values = [
    analysis.nutrients?.ph?.value,
    analysis.nutrients?.nitrogen?.value,
    analysis.nutrients?.phosphorus?.value,
    analysis.nutrients?.potassium?.value,
    analysis.nutrients?.moisture?.value,
    analysis.soil_context?.soil_ph,
    analysis.soil_context?.soil_moisture,
    analysis.soil_context?.nitrogen,
    analysis.soil_ph,
    analysis.soil_moisture,
    analysis.nitrogen
  ];
  return values.some((value) => typeof value === 'number' && Number.isFinite(value));
}

export default function MyFieldView({ initialSelectedFieldId = null, onNavigate }) {
  const { t } = useLanguage();
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState(null);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);

  // Add these state hooks with your other useState declarations:
  const [analysisTriggered, setAnalysisTriggered] = useState(false);

  // Analysis viewing & Canonical State
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [showFullReport, setShowFullReport] = useState(false);
  const [fieldAnalysesHistory, setFieldAnalysesHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const [uploadImageType, setUploadImageType] = useState('soil');
  const [polygonAnalysis, setPolygonAnalysis] = useState(null);
  const [failedPreviewUrls, setFailedPreviewUrls] = useState({});

  // Multi-Hazard Risk & Disaster Assessment State
  const [fieldDisasterRisk, setFieldDisasterRisk] = useState(null);
  const [disasterImpactReport, setDisasterImpactReport] = useState(null);
  const [runningDisasterAnalysis, setRunningDisasterAnalysis] = useState(false);

  // ==========================================
  // Interactive Location Map State
  // ==========================================
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markerRef = useRef(null);
  const polygonRef = useRef(null);
  const fieldPolygonsRef = useRef({});

  const [selectedSchemeCategory, setSelectedSchemeCategory] = useState('ALL');
  const [isSchemesFilterOpen, setIsSchemesFilterOpen] = useState(false);

  const [selectedLocation, setSelectedLocation] = useState({
    lat: null,
    lon: null,
    location_name: '',
    area_hectares: null,
    boundary_geojson: null,
    is_building: false,
    land_category: 'Agricultural Farmland / Open Soil',
    can_cultivate: true,
    warning_message: null
  });

  const [isDrawingPolygon, setIsDrawingPolygon] = useState(false);
  const isDrawingPolygonRef = useRef(isDrawingPolygon);
  useEffect(() => {
    isDrawingPolygonRef.current = isDrawingPolygon;
  }, [isDrawingPolygon]);
  const [drawnPoints, setDrawnPoints] = useState([]);
  const [detectingLocation, setDetectingLocation] = useState(false);
  const [loadingGps, setLoadingGps] = useState(false);

  // Direct Land Analysis State
  const [analyzingLand, setAnalyzingLand] = useState(false);
  const [landAnalysisResult, setLandAnalysisResult] = useState(() => {
    const cached = readCachedFullAnalysis();
    const selectedId = sessionStorage.getItem('agriguard_selected_field_id');
    return cached && (!selectedId || String(cached.field_id) === selectedId)
      ? cached.result
      : null;
  });
  const [soilGridContext, setSoilGridContext] = useState(null);
  const [savedFieldNotification, setSavedFieldNotification] = useState(null);

  // Location Search State
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearchingLocation, setIsSearchingLocation] = useState(false);
  const [searchResults, setSearchResults] = useState([]);
  const [showSearchDropdown, setShowSearchDropdown] = useState(false);
  const searchContainerRef = useRef(null);

  // Close search dropdown on click outside
  useEffect(() => {
    function handleClickOutside(event) {
      if (searchContainerRef.current && !searchContainerRef.current.contains(event.target)) {
        setShowSearchDropdown(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSearchSubmit = async (e) => {
    if (e) e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    setIsSearchingLocation(true);
    setShowSearchDropdown(true);
    try {
      const results = await geocodeIndianLocations(q);
      setSearchResults(results || []);
      if (results && results.length > 0) {
        selectSearchResult(results[0]);
      }
    } catch (err) {
      console.error("Search failed:", err);
      setSearchResults([]);
    } finally {
      setIsSearchingLocation(false);
    }
  };

  const selectSearchResult = (item) => {
    setShowSearchDropdown(false);
    setSearchQuery(item.location_name || item.display_name);
    setSearchResults([]);
    setDrawnPoints([]);
    if (mapInstanceRef.current) {
      mapInstanceRef.current.setView([item.lat, item.lon], 16);
      if (markerRef.current) {
        markerRef.current.setLatLng([item.lat, item.lon]);
      }
    }
    handleDetectLocation(item.lat, item.lon, selectedLocation.area_hectares, null, item.location_name || item.display_name);
    setLandAnalysisResult(null);
  };

  useEffect(() => {
    loadFields();
  }, []);

  const loadFields = async () => {
    setLoading(true);
    try {
      const fieldResponse = await api.getFields();
      const responseData = Array.isArray(fieldResponse?.data)
        ? fieldResponse.data
        : Array.isArray(fieldResponse)
          ? fieldResponse
          : null;
      if (!responseData) {
        throw new Error("The server returned an invalid field list.");
      }
      const data = responseData.filter(
        (field) =>
          field &&
          typeof field === "object" &&
          (typeof field.id === "number" || typeof field.id === "string")
      );
      if (data.length !== responseData.length) {
        throw new Error("The server returned an invalid field record.");
      }
      setFields(data);
      if (data.length > 0) {
        const cached = readCachedFullAnalysis();
        const savedFieldId = initialSelectedFieldId ||
          sessionStorage.getItem('agriguard_selected_field_id') ||
          cached?.field_id;
        if (savedFieldId) {
          const match = data.find(f => String(f.id) === String(savedFieldId));
          if (match) selectFieldAndSyncMap(match);
          else selectFieldAndSyncMap(data[0]);
        } else if (!selectedField) {
          selectFieldAndSyncMap(data[0]);
        }
      }
    } catch (err) {
      setError(err.message || "Failed to load fields");
    } finally {
      setLoading(false);
    }
  };

  const selectFieldAndSyncMap = (f) => {
    if (!f || typeof f !== 'object') {
      setSelectedField(null);
      sessionStorage.removeItem('agriguard_selected_field_id');
      setCurrentAnalysis(null);
      setFieldAnalysesHistory([]);
      setPolygonAnalysis(null);
      return;
    }
    setSelectedField(f);
    sessionStorage.setItem('agriguard_selected_field_id', String(f.id));
    setCurrentAnalysis(null);
    const cached = readCachedFullAnalysis(f.id);
    setLandAnalysisResult(cached?.result || null);
    setSoilGridContext(cached?.result?.soil_context || null);
    setPolygonAnalysis(cached
      ? { fieldId: f.id, data: cached.result.live_polygon_analysis || cached.result }
      : null);
    setShowFullReport(false);
    setAnalysisTriggered(false);
    setSelectedLocation({
      lat: f.latitude,
      lon: f.longitude,
      location_name: f.location_name || f.name,
      area_hectares: f.area_hectares ?? null,
      boundary_geojson: f.boundary_geojson,
      is_building: false,
      land_category: "Agricultural Farmland / Open Soil",
      can_cultivate: true,
      warning_message: null
    });

    if (f.boundary_geojson) {
      try {
        const parsed = JSON.parse(f.boundary_geojson);
        if (parsed.coordinates && parsed.coordinates[0]) {
          const pts = parsed.coordinates[0].map(pt => [pt[1], pt[0]]);
          setDrawnPoints(pts);
        }
      } catch (e) {
        setDrawnPoints([]);
      }
    } else {
      setDrawnPoints([]);
    }

    if (mapInstanceRef.current) {
      mapInstanceRef.current.setView([f.latitude, f.longitude], 15);
      if (markerRef.current) {
        markerRef.current.setLatLng([f.latitude, f.longitude]);
      }
    }

    loadDisasterRisk(f.id);
    loadFieldAnalysis(f.id);
  };

 const loadFieldAnalysis = async (fieldId) => {
    setLoadingHistory(true);
    try {
      const [latestResponse, historyResponse] = await Promise.all([
        api.getFieldLatestAnalysis(fieldId),
        api.getFieldAnalysisHistory(fieldId)
      ]);
      const latest = latestResponse?.data ?? latestResponse ?? null;
      const history = Array.isArray(historyResponse?.data)
        ? historyResponse.data
        : Array.isArray(historyResponse)
          ? historyResponse
          : [];

      if (latest) {
        setCurrentAnalysis(latest);
        const backendPayload = latest.analysis_payload || latest;
        const cached = readCachedFullAnalysis(fieldId)?.result;
        const payload = cached
          ? {
              ...cached,
              ...backendPayload,
              nutrients: Object.keys(backendPayload.nutrients || {}).length
                ? backendPayload.nutrients
                : cached.nutrients,
              soil_context: Object.keys(backendPayload.soil_context || {}).length
                ? backendPayload.soil_context
                : cached.soil_context,
              recommended_crops: backendPayload.recommended_crops?.length
                ? backendPayload.recommended_crops
                : cached.recommended_crops,
              crops_to_avoid: backendPayload.crops_to_avoid?.length
                ? backendPayload.crops_to_avoid
                : cached.crops_to_avoid,
              live_polygon_analysis: backendPayload.telemetry
                ? (backendPayload.live_polygon_analysis || backendPayload)
                : cached.live_polygon_analysis
            }
          : backendPayload;
        setLandAnalysisResult(payload);
        try {
          localStorage.setItem(FULL_ANALYSIS_STORAGE_KEY, JSON.stringify({
            field_id: String(fieldId),
            result: payload
          }));
        } catch (storageError) {
          console.warn('Could not cache restored field analysis:', storageError);
        }
      } else {
        setLandAnalysisResult(readCachedFullAnalysis(fieldId)?.result || null);
      }
      setFieldAnalysesHistory(history);
    } catch (e) {
      console.error("Failed to restore field analysis:", e);
      setError(`Failed to restore saved field analysis: ${e.message || 'Unknown error'}`);
      setLandAnalysisResult(readCachedFullAnalysis(fieldId)?.result || null);
    } finally {
      setLoadingHistory(false);
    }
  };

  const loadDisasterRisk = async (fieldId) => {
    try {
      const res = await api.getFieldRisk(fieldId);
      setFieldDisasterRisk(res?.risk_profile ?? res?.data?.risk_profile ?? null);
    } catch (e) {
      console.warn("Disaster risk load warning:", e);
    }
  };

  const handleRunDisasterAnalysis = async () => {
    if (!selectedField) return;
    setRunningDisasterAnalysis(true);
    try {
      const report = await api.analyzeFieldDisaster(selectedField.id, "Flood");
      setDisasterImpactReport(report);
    } catch (e) {
      alert("Disaster analysis failed: " + e.message);
    } finally {
      setRunningDisasterAnalysis(false);
    }
  };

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
  const handleDetectLocation = async (lat, lon, currentArea = 2.1, boundaryJSON = null, hint = '') => {
    setDetectingLocation(true);
    try {
      const data = await api.detectLocation(lat, lon, hint);
      const locationData = data?.data ?? data ?? {};
      setSelectedLocation({
        lat,
        lon,
        location_name: locationData?.location_name || `Farmland (${lat.toFixed(4)}°, ${lon.toFixed(4)}°)`,
        area_hectares: currentArea,
        boundary_geojson: boundaryJSON,
        is_building: Boolean(locationData?.is_building),
        land_category: locationData?.land_category || (locationData?.is_building ? "Building / Built-up Structure" : "Agricultural Farmland / Open Soil"),
        can_cultivate: locationData?.can_cultivate !== false && !locationData?.is_building,
        warning_message: locationData?.warning_message || (locationData?.is_building ? "This is a building / built-up structure. We cannot grow crops here. Please choose agricultural land or an open field only." : null)
      });
      if (locationData?.is_building) {
        setLandAnalysisResult(null);
      }
    } catch (e) {
      setSelectedLocation(prev => ({
        ...prev,
        lat,
        lon,
        location_name: `Agricultural Plot (${lat.toFixed(4)}°, ${lon.toFixed(4)}°)`,
        area_hectares: currentArea,
        boundary_geojson: boundaryJSON,
        is_building: false,
        land_category: "Agricultural Farmland / Open Soil",
        can_cultivate: true,
        warning_message: null
      }));
    } finally {
      setDetectingLocation(false);
    }
  };

  // Initialize interactive Leaflet map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const initialLat = selectedField?.latitude ?? selectedLocation.lat ?? 20.5937;
    const initialLon = selectedField?.longitude ?? selectedLocation.lon ?? 78.9629;

    const map = L.map(mapContainerRef.current, {
      zoomControl: true,
      scrollWheelZoom: true
    }).setView([initialLat, initialLon], 14);
    mapInstanceRef.current = map;

    // Satellite imagery tiles (Esri World Imagery)
    const satLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 18,
      attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community',
    });

    // Street layer (OpenStreetMap)
    const osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap contributors',
    });

    satLayer.addTo(map);

    L.control.layers({ "Satellite Imagery": satLayer, "Street Map": osmLayer }).addTo(map);

    // Custom marker icon
    const icon = L.divIcon({
      className: 'custom-pin',
      html: `<div style="background-color: #10b981; width: 18px; height: 18px; border: 3px solid white; border-radius: 50%; box-shadow: 0 0 14px rgba(16,185,129,0.8);"></div>`,
      iconSize: [18, 18],
      iconAnchor: [9, 9]
    });

    const marker = L.marker([initialLat, initialLon], { icon, draggable: true }).addTo(map);
    markerRef.current = marker;

    marker.on('dragend', (e) => {
      const pos = e.target.getLatLng();
      const newLat = Number(pos.lat.toFixed(6));
      const newLon = Number(pos.lng.toFixed(6));
      handleDetectLocation(newLat, newLon, selectedLocation.area_hectares, selectedLocation.boundary_geojson);
      setLandAnalysisResult(null);
    });

    // Map click handler for selecting land or drawing polygon points
    map.on('click', (e) => {
      const clickLat = Number(e.latlng.lat.toFixed(6));
      const clickLng = Number(e.latlng.lng.toFixed(6));

      if (isDrawingPolygonRef.current) {
        setDrawnPoints(prev => {
          const next = [...prev, [clickLat, clickLng]];
          return next;
        });
      } else {
        marker.setLatLng([clickLat, clickLng]);
        handleDetectLocation(clickLat, clickLng, selectedLocation.area_hectares, null);
        setLandAnalysisResult(null);
      }
    });

    setTimeout(() => {
      map.invalidateSize();
    }, 250);

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // Sync drawn polygon on map
  useEffect(() => {
    if (!mapInstanceRef.current) return;
    const map = mapInstanceRef.current;

    if (polygonRef.current) {
      map.removeLayer(polygonRef.current);
      polygonRef.current = null;
    }

    if (drawnPoints.length > 2) {
      const poly = L.polygon(drawnPoints, {
        color: '#39FF14',
        fillColor: '#39FF14',
        fillOpacity: 0.25,
        weight: 3
      }).addTo(map);
      polygonRef.current = poly;

      const calcHectares = calculatePolygonArea(drawnPoints);
      const roundedHectares = Number(Math.max(0.1, calcHectares).toFixed(2));

      // Calculate centroid
      const centroidLat = Number((drawnPoints.reduce((acc, p) => acc + p[0], 0) / drawnPoints.length).toFixed(6));
      const centroidLon = Number((drawnPoints.reduce((acc, p) => acc + p[1], 0) / drawnPoints.length).toFixed(6));

      if (markerRef.current) {
        markerRef.current.setLatLng([centroidLat, centroidLon]);
      }

      const boundaryGeoJSON = JSON.stringify({
        type: "Polygon",
        coordinates: [[...drawnPoints.map(c => [c[1], c[0]]), [drawnPoints[0][1], drawnPoints[0][0]]]]
      });

      handleDetectLocation(centroidLat, centroidLon, roundedHectares, boundaryGeoJSON);
    }
  }, [drawnPoints]);

  // Sync map pin icon and popup based on building vs farmland detection
  useEffect(() => {
    if (!markerRef.current) return;
    const isBuilding = selectedLocation.is_building;
    const iconColor = isBuilding ? '#f43f5e' : '#10b981';
    const shadowColor = isBuilding ? 'rgba(244,63,94,0.9)' : 'rgba(16,185,129,0.8)';
    const newIcon = L.divIcon({
      className: 'custom-pin',
      html: `<div style="background-color: ${iconColor}; width: 20px; height: 20px; border: 3px solid white; border-radius: 50%; box-shadow: 0 0 16px ${shadowColor};"></div>`,
      iconSize: [20, 20],
      iconAnchor: [10, 10]
    });
    markerRef.current.setIcon(newIcon);

    const popupContent = isBuilding
      ? `<div style="font-family: sans-serif; font-size: 12px; color: #1e293b; padding: 2px;">
           <strong style="color: #e11d48;">⚠️ Building / Built Structure</strong><br/>
           We cannot grow crops here.<br/>
           <span style="color: #059669; font-weight: 600;">Please choose agricultural land only.</span>
         </div>`
      : `<div style="font-family: sans-serif; font-size: 12px; color: #1e293b; padding: 2px;">
           <strong style="color: #059669;">🌱 Open Agricultural Land</strong><br/>
           Ready for soil & crop analysis.
         </div>`;
    markerRef.current.bindPopup(popupContent);
    if (isBuilding) {
      markerRef.current.openPopup();
    }
  }, [selectedLocation.is_building, selectedLocation.lat, selectedLocation.lon]);

  // GPS / Use Current Location
  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser");
      return;
    }
    setLoadingGps(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const curLat = Number(pos.coords.latitude.toFixed(6));
        const curLon = Number(pos.coords.longitude.toFixed(6));
        if (mapInstanceRef.current) {
          mapInstanceRef.current.setView([curLat, curLon], 16);
          if (markerRef.current) markerRef.current.setLatLng([curLat, curLon]);
        }
        handleDetectLocation(curLat, curLon, 1.8, null);
        setDrawnPoints([]);
        setLoadingGps(false);
      },
      (err) => {
        setLoadingGps(false);
        alert("Could not retrieve current GPS position. Please click directly on the map.");
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  // ==========================================
  // Save the polygon before requesting Copernicus SAR analysis.
  // ==========================================
  const handleRunLandAnalysis = async () => {
    if (!selectedField?.boundary_geojson) {
      setError("Save a field with a closed polygon boundary before running SAR analysis.");
      return;
    }
    setAnalyzingLand(true);
    setError(null);
    try {
      const geometry = typeof selectedField.boundary_geojson === 'string'
        ? JSON.parse(selectedField.boundary_geojson)
        : selectedField.boundary_geojson;
      const live = await api.analyzeDrawnPolygon(geometry, { include_aerosol: true });
      const polygonResult = live?.data ?? live ?? {};
      const satellite = polygonResult?.satellite || {};
      const landAnalysis = satellite.land_analysis || {};
      const smap = landAnalysis.soil_moisture || {};
      const sarFlood = satellite.flood_percentage;
      const smapMoisture = smap.value_m3_m3;
      const payload = {
        latitude: selectedField.latitude,
        longitude: selectedField.longitude,
        location_name: selectedField.location_name || selectedField.name,
        area_hectares: selectedField.area_hectares,
        boundary_geojson: geometry,
        field_id: selectedField.id,
        save_to_field: false,
        is_building: false,
        live_sar_flood_percentage: typeof sarFlood === 'number' ? sarFlood : null,
        live_smap_soil_moisture_m3_m3: smap.status === 'LIVE' && typeof smapMoisture === 'number'
          ? smapMoisture
          : null,
        live_anomaly_triggers: polygonResult?.anomaly_triggers || {},
        resolved_soil_properties: polygonResult?.soil_context || null,
        region_or_state: polygonResult?.location?.location_label || polygonResult?.location?.state_name || null
      };
      const cropResult = await api.analyzeLand(payload);
      const cropAnalysis = cropResult?.data ?? cropResult ?? {};
      const completeAnalysis = {
        ...polygonResult,
        ...cropAnalysis,
        analysis_type: 'live_polygon',
        soil_context: polygonResult?.soil_context || null,
        satellite,
        telemetry: polygonResult?.telemetry || {},
        anomaly_triggers: polygonResult?.anomaly_triggers || {},
        schemes: polygonResult?.schemes || {},
        live_polygon_analysis: polygonResult
      };
      await api.createFieldAnalysis(selectedField.id, completeAnalysis);
      try {
        localStorage.setItem(FULL_ANALYSIS_STORAGE_KEY, JSON.stringify({
          field_id: String(selectedField.id),
          result: completeAnalysis
        }));
      } catch (storageError) {
        console.warn('Could not cache completed field analysis:', storageError);
      }
      setPolygonAnalysis({ fieldId: selectedField.id, data: polygonResult });
      setSoilGridContext(polygonResult?.soil_context || null);
      setLandAnalysisResult(completeAnalysis);
      setCurrentAnalysis(polygonResult);
    } catch (err) {
      setError(err.message || "Polygon satellite analysis or crop recommendation failed");
    } finally {
      setAnalyzingLand(false);
    }
  };

  // Save the currently analyzed land as a permanent field
  const handleSaveCurrentLandAsField = async () => {
    try {
      if (drawnPoints.length < 3) {
        alert("Draw a polygon with at least three boundary points before saving the field.");
        return;
      }
      const defaultName = selectedLocation.location_name.split(',')[0] || "My Agricultural Plot";
      const customName = window.prompt("Enter a name for this Farm / Field:", defaultName);
      
      if (!customName) return; // User cancelled

      const ring = drawnPoints.map(([lat, lon]) => [lon, lat]);
      ring.push(ring[0]);
      const boundary = { type: "Polygon", coordinates: [ring] };
      const latitude = drawnPoints.reduce((sum, [lat]) => sum + lat, 0) / drawnPoints.length;
      const longitude = drawnPoints.reduce((sum, [, lon]) => sum + lon, 0) / drawnPoints.length;
      const fieldPayload = {
        name: customName,
        location_name: selectedLocation.location_name,
        latitude,
        longitude,
        area_hectares: selectedLocation.area_hectares,
        boundary_geojson: boundary
      };
      const created = await api.createField(fieldPayload);
      const createdField = created?.data ?? created;
      if (!createdField || typeof createdField !== 'object') {
        throw new Error("The server returned no field record after saving.");
      }
      setSavedFieldNotification(`Saved as permanent field "${createdField.name || 'field'}"`);
      await loadFields();
      selectFieldAndSyncMap(createdField);
      setTimeout(() => setSavedFieldNotification(null), 4000);
    } catch (err) {
      alert(`Error saving field: ${getSaveFieldErrorMessage(err)}`);
    }
  };

  // Option A & Option B Existing Handlers
  const handleSaveField = async (fieldData) => {
    try {
      const created = await api.createField(fieldData);
      const createdField = created?.data ?? created;
      if (!createdField || typeof createdField !== 'object') {
        throw new Error("The server returned no field record after saving.");
      }
      setIsAddModalOpen(false);
      await loadFields();
      selectFieldAndSyncMap(createdField);
    } catch (err) {
      alert(getSaveFieldErrorMessage(err));
    }
  };

  const handleDeleteField = async (fieldId) => {
    if (!window.confirm("Are you sure you want to delete this field and its associated records?")) return;
    try {
      await api.deleteField(fieldId);
      if (selectedField?.id === fieldId) {
        setSelectedField(null);
        setCurrentAnalysis(null);
      }
      loadFields();
    } catch (err) {
      alert(err.message || "Delete failed");
    }
  };

  const handleRunSatelliteAnalysis = async () => {
    if (!selectedField?.boundary_geojson) {
      setError("Save a field boundary before running SAR analysis.");
      return;
    }
    await handleRunLandAnalysis();
  };

  const executeSoilUpload = async (file) => {
    if (!selectedField) return;
    setActionLoading(true);
    setError(null);
    try {
      const result = await api.uploadSoilAndAnalyze(selectedField.id, uploadImageType, file);
      const analysisResult = result?.data ?? result ?? {};
      setCurrentAnalysis(analysisResult);
      setIsCameraOpen(false);
      try {
        const history = await api.getFieldAnalyses(selectedField.id);
        setFieldAnalysesHistory(
          Array.isArray(history?.data)
            ? history.data
            : Array.isArray(history)
              ? history
              : []
        );
      } catch (e) {}
      loadFields();
    } catch (err) {
      setError(err.message || "Soil image analysis failed");
    } finally {
      setActionLoading(false);
    }
  };

  const soilTelemetry = landAnalysisResult || soilGridContext || currentAnalysis?.soil_context || currentAnalysis || {};
  const soilTelemetryAvailable = hasSoilTelemetry(landAnalysisResult);
  const soilNutrients = soilTelemetry.nutrients || {};
  const soilSummaryValue = (value, suffix = '') => (
    value === null || value === undefined ? '—' : `${value}${suffix}`
  );
  const handlePolygonAnalysisResult = useCallback((fieldId, data) => {
    setPolygonAnalysis({ fieldId, data });
  }, []);
  const uploadWorkflow = (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/70 p-4 space-y-3">
      <div className="flex items-center gap-2">
        <Upload className="w-4 h-4 text-emerald-400" />
        <div>
          <h3 className="text-xs font-bold text-white">{t("Upload Field Image")}</h3>
          <p className="text-[11px] text-slate-400">
            {t("Add a ground-level photo to this field's scan workflow.")}
          </p>
        </div>
      </div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {['soil', 'land', 'field'].map((subjectType) => (
            <button
              key={subjectType}
              type="button"
              onClick={() => setUploadImageType(subjectType)}
              className={`py-1.5 px-3 rounded-lg text-xs font-semibold capitalize border ${
                uploadImageType === subjectType
                  ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                  : 'bg-slate-900 text-slate-400 border-slate-800'
              }`}
            >
              {subjectType} Image
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setIsCameraOpen(true)}
            disabled={actionLoading}
            className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold border border-slate-700 flex items-center gap-2 disabled:opacity-50"
          >
            <Camera className="w-4 h-4 text-emerald-400" />
            {t("Take Photo")}
          </button>
          <label className="px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-2 cursor-pointer">
            <Upload className="w-4 h-4" />
            {t("Upload Image")}
            <input
              type="file"
              accept="image/*"
              disabled={actionLoading}
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) executeSoilUpload(file);
                event.target.value = '';
              }}
              className="hidden"
            />
          </label>
        </div>
      </div>
    </div>
  );
  const activePolygonAnalysis = polygonAnalysis?.fieldId === selectedField?.id
    ? polygonAnalysis?.data ?? null
    : null;
  const imageryComparison = activePolygonAnalysis?.imagery_comparison || {};

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-2">
            <MapPin className="w-8 h-8 text-emerald-400" />
            <span>{t("Interactive Location Map & Soil Analysis")}</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Select any agricultural land directly on the satellite map or draw boundaries. Detect location parameters and run real-time soil and crop suitability analysis.
          </p>
        </div>

        <button
          onClick={() => setIsAddModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-black text-xs shadow-lg shadow-emerald-500/20 flex items-center justify-center space-x-2 transition-all self-start sm:self-center shrink-0"
        >
          <Plus className="w-4 h-4 stroke-[2.5]" />
          <span>+ Manually Add Field</span>
        </button>
      </div>

      {/* Field Selector Grid / Cards */}
      {fields.length > 0 ? (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-400">
            <span>{t("Your Registered Agricultural Plots")} ({fields.length}):</span>
            <span className="text-[11px] text-emerald-400">{t("Click any plot to focus on the map")}</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {fields.map((f) => {
              const isSelected = selectedField?.id === f.id;
              return (
                <div
                  key={f.id}
                  onClick={() => selectFieldAndSyncMap(f)}
                  className={`p-4 rounded-2xl border transition-all cursor-pointer relative flex flex-col justify-between ${
                    isSelected
                      ? 'bg-slate-900 border-emerald-500 shadow-lg shadow-emerald-500/10'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div>
                    <div className="flex items-start justify-between">
                      <h3 className="font-bold text-sm text-white truncate max-w-[160px]">{f.name}</h3>
                      <span className="text-[10px] font-mono text-emerald-400 font-bold bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                        {f.area_hectares} ha
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1 truncate">{f.location_name}</p>
                    <p className="text-[11px] font-mono text-slate-500 mt-0.5">
                      {f.latitude.toFixed(4)}°, {f.longitude.toFixed(4)}°
                    </p>
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      f.latest_analysis_status
                        ? 'bg-slate-800 text-slate-300'
                        : 'bg-slate-950 text-slate-500'
                    }`}>
                      {t(f.latest_analysis_status || "Registered") || f.latest_analysis_status || "Registered"}
                    </span>
                    <button
                      onClick={(e) => { e.stopPropagation(); handleDeleteField(f.id); }}
                      className="text-slate-500 hover:text-rose-400 p-1"
                      title="Delete field"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="bg-slate-900/60 border border-dashed border-slate-800 rounded-2xl p-6 text-center space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center mx-auto">
            <Sprout className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">No Agricultural Plots Registered Yet</h3>
            <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
              You can search any location on the map below, select an agricultural plot, or click below to load your primary farm field.
            </p>
          </div>
          <button
            onClick={async () => {
              setLoading(true);
              try {
                const created = await api.initializePrimaryField();
                await loadFields();
                if (created) selectFieldAndSyncMap(created);
              } catch (e) {
                console.error(e);
              } finally {
                setLoading(false);
              }
            }}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl transition-all shadow-md inline-flex items-center space-x-1.5 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Load / Initialize Farm Parcel</span>
          </button>
        </div>
      )}

      {/* ============================================================== */}
      {/* 1. INTERACTIVE LOCATION MAP & DETECTED LAND RIGHT PANEL SECTION */}
      {/* ============================================================== */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1.5">
              <Compass className="w-4 h-4" />
              <span>{t("Interactive Land Selection & Soil Analysis Engine")}</span>
            </span>
            <h2 className="text-xl font-black text-white mt-0.5">
              {t("Select Specific Land on the Map to Detect & Analyze")}
            </h2>
          </div>

        </div>

        {savedFieldNotification && (
          <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs rounded-xl flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{savedFieldNotification}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* LEFT COLUMN: INTERACTIVE MAP (7 cols) */}
          <div className="lg:col-span-7 flex flex-col space-y-3">
            {/* Location Search Bar to search exact location on map - hidden when modal is open */}
              {!isAddModalOpen && (
                <div ref={searchContainerRef} className="relative z-[2000]">
                  <form onSubmit={handleSearchSubmit} className="relative flex items-center">
                    <div className="relative flex-1">
                      <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => {
                          setSearchQuery(e.target.value);
                          if (!e.target.value) {
                            setSearchResults([]);
                            setShowSearchDropdown(false);
                          }
                        }}
                        onFocus={() => {
                          if (searchResults.length > 0) setShowSearchDropdown(true);
                        }}
                        placeholder="Search exact location (village, town, district, address, or lat, lon)..."
                        className="w-full pl-10 pr-10 py-2.5 bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl text-white text-xs placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-emerald-500 shadow-md transition-all"
                      />
                      {searchQuery && (
                        <button
                          type="button"
                          onClick={() => {
                            setSearchQuery('');
                            setSearchResults([]);
                            setShowSearchDropdown(false);
                          }}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                          title="Clear search"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                    <button
                      type="submit"
                      disabled={isSearchingLocation || !searchQuery.trim()}
                      className="ml-2 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold rounded-xl shadow-md transition-all flex items-center space-x-1.5 shrink-0"
                    >
                      {isSearchingLocation ? (
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Search className="w-3.5 h-3.5" />
                      )}
                      <span>Search</span>
                    </button>
                  </form>

                  {/* Suggestions / Dropdown Results */}
                  {showSearchDropdown && searchResults.length > 0 && (
                    <div className="absolute left-0 right-0 top-full mt-1.5 bg-slate-900/98 backdrop-blur-md border border-slate-700 rounded-xl shadow-2xl overflow-hidden z-50 max-h-60 overflow-y-auto">
                      {searchResults.map((res, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => selectSearchResult(res)}
                          className="w-full text-left px-3.5 py-2.5 hover:bg-slate-800/90 border-b border-slate-800 last:border-none flex items-start space-x-2.5 transition-colors"
                        >
                          <MapPin className={`w-4 h-4 shrink-0 mt-0.5 ${res.is_building ? 'text-rose-400' : 'text-emerald-400'}`} />
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center justify-between">
                              <span className="text-xs font-semibold text-white truncate">{res.location_name}</span>
                              <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded border ml-2 shrink-0 ${
                                res.is_building
                                  ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                                  : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                              }`}>
                                {res.is_building ? "🏛️ Building" : "🌱 Land"}
                              </span>
                            </div>
                            <div className="text-[11px] text-slate-400 truncate">{res.display_name}</div>
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}

            <div className="relative w-full h-[480px] rounded-2xl overflow-hidden border border-slate-700 bg-slate-950 shadow-inner">
              <div ref={mapContainerRef} className="w-full h-full" />

              {/* Floating Toolbar on Map */}
              <div className="absolute top-3 left-3 z-[1000] flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={handleUseCurrentLocation}
                  disabled={loadingGps}
                  className="px-3 py-1.5 rounded-lg bg-slate-900/95 hover:bg-slate-800 text-emerald-400 text-xs font-semibold border border-slate-700 shadow-md backdrop-blur-md flex items-center space-x-1.5"
                >
                  <Navigation className="w-3.5 h-3.5" />
                  <span>{loadingGps ? "Locating..." : "Use Current GPS"}</span>
                </button>

                <button
                  type="button"
                  onClick={() => setIsDrawingPolygon(!isDrawingPolygon)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold border shadow-md backdrop-blur-md flex items-center space-x-1.5 transition-colors ${
                    isDrawingPolygon
                      ? 'bg-emerald-500 text-white border-emerald-400 font-bold'
                      : 'bg-slate-900/95 text-slate-300 border-slate-700 hover:bg-slate-800'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" />
                  <span>{isDrawingPolygon ? "Done Drawing Boundary" : "Draw Land Boundary"}</span>
                </button>

                {drawnPoints.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setDrawnPoints([])}
                    className="px-2.5 py-1.5 rounded-lg bg-rose-500/20 text-rose-300 hover:bg-rose-500/30 text-xs font-semibold border border-rose-500/40"
                    title="Clear Boundary Points"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              {/* Helper Banner when in drawing mode */}
              {isDrawingPolygon && (
                <div className="absolute bottom-3 left-3 right-3 z-[1000] bg-emerald-950/95 border border-emerald-500/50 text-emerald-200 text-xs p-2.5 rounded-xl text-center backdrop-blur-md shadow-lg flex items-center justify-center space-x-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping inline-block" />
                  <span>Click 3 or more corners around your agricultural land to outline the plot boundary.</span>
                </div>
              )}
            </div>

            <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
              <span>💡 Click anywhere on the map to pinpoint land or drag the green marker.</span>
              <span>{drawnPoints.length > 2 ? `Boundary: ${drawnPoints.length} vertices` : "Single point selected"}</span>
            </div>
          </div>

          {/* RIGHT SIDE PANEL: DETECTED LAND DATA & RUN ANALYSIS (5 cols) */}
          <div className="lg:col-span-5 flex flex-col justify-between space-y-4 bg-slate-950/90 border border-slate-800 rounded-2xl p-5">
            {/* 2. DISPLAY DETECTED LAND DATA */}
            <div className="space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <span>Detected Land Data</span>
                </span>
                
                <div className="flex items-center space-x-2">
                  {detectingLocation && (
                    <span className="text-[10px] text-slate-400 flex items-center space-x-1">
                      <RefreshCw className="w-3 h-3 animate-spin text-emerald-400" />
                      <span>Detecting location...</span>
                    </span>
                  )}
                  {!selectedLocation.is_building && (
                    <button
                      type="button"
                      onClick={handleSaveCurrentLandAsField}
                      disabled={drawnPoints.length < 3}
                      className="px-4 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-white font-bold text-xs shadow-lg shadow-emerald-500/20 flex items-center space-x-1.5 transition-all disabled:opacity-50"
                    >
                      <BookmarkPlus className="w-3.5 h-3.5" />
                      <span>Save Farm Field</span>
                    </button>
                  )}
                </div>
              </div>

              {/* 1. WARNING ALERT IF BUILDING DETECTED VS SELECTION BADGE */}
              {selectedLocation.is_building ? (
                <div className="p-4 bg-rose-500/15 border-2 border-rose-500/50 rounded-2xl space-y-2.5 animate-in fade-in duration-200 shadow-lg shadow-rose-950/30">
                  <div className="flex items-center space-x-2 text-rose-400 font-black text-xs uppercase tracking-wider">
                    <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400 animate-pulse" />
                    <span>Building / Built-Up Structure Detected</span>
                  </div>
                  <p className="text-xs text-rose-200 font-semibold leading-relaxed">
                    {selectedLocation.warning_message || "This is a building / built-up structure. We cannot grow crops here. Please choose agricultural land or an open field only."}
                  </p>
                  <div className="text-[11px] text-rose-300/90 pt-1.5 border-t border-rose-500/20">
                    💡 <strong>Notice:</strong> Crop cultivation is not feasible on buildings. Please click on open agricultural land or empty field on the map.
                  </div>
                </div>
              ) : (
                <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center justify-between text-xs text-emerald-300 font-bold">
                  <span className="flex items-center space-x-1.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    <span>Agricultural Land Selected</span>
                  </span>
                  <span className="text-[10px] bg-emerald-500/20 px-2 py-0.5 rounded text-emerald-200 border border-emerald-500/30">
                    Cultivable Open Field
                  </span>
                </div>
              )}

              {/* Detected Location Card */}
              <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase text-slate-400 tracking-wider">
                    Selected Land / Location
                  </span>
                  <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold border ${
                    selectedLocation.is_building
                      ? 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                      : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                  }`}>
                    {selectedLocation.is_building ? "🏛️ Built Structure" : "🌱 Arable Farmland"}
                  </span>
                </div>
                <p className="text-sm font-bold text-white leading-snug">
                  {selectedLocation.location_name}
                </p>

                <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800 text-[11px] font-mono">
                  <div>
                    <span className="text-slate-500 block text-[10px]">Latitude</span>
                    <span className={selectedLocation.is_building ? "text-rose-400 font-bold" : "text-emerald-400 font-bold"}>
                      {selectedLocation.lat?.toFixed(6) || "—"}°
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">Longitude</span>
                    <span className={selectedLocation.is_building ? "text-rose-400 font-bold" : "text-emerald-400 font-bold"}>
                      {selectedLocation.lon?.toFixed(6) || "—"}°
                    </span>
                  </div>
                </div>
              </div>

              {/* Area & Boundary Specs */}
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="bg-slate-900/60 border border-slate-800 p-3 rounded-xl">
                  <span className="text-[10px] text-slate-400 uppercase font-semibold block">Calculated Area</span>
                  <span className="text-base font-extrabold text-white font-mono block mt-0.5">
                    {selectedLocation.area_hectares ?? "—"} ha
                  </span>
                  {selectedLocation.area_hectares != null && (
                    <span className="text-[10px] text-slate-500">~{(selectedLocation.area_hectares * 2.471).toFixed(1)} acres</span>
                  )}
                </div>

                <div className="bg-slate-900/60 border border-slate-800 p-3 rounded-xl">
                  <span className="text-[10px] text-slate-400 uppercase font-semibold block">Land Boundary</span>
                  <span className="text-xs font-bold text-emerald-400 block mt-1">
                    {drawnPoints.length > 2 ? `Polygon (${drawnPoints.length} points)` : "Point coordinate"}
                  </span>
                  <span className="text-[10px] text-slate-500">Auto-detected from map</span>
                </div>
              </div>

              {/* Available Soil / Remote Sensing Telemetry Baseline */}
              <div className="bg-slate-900/40 border border-slate-800/80 p-3 rounded-xl space-y-1.5 text-[11px] text-slate-400">
                <span className="text-[10px] font-bold uppercase text-slate-400 tracking-wider block">
                  Available Land & Soil Telemetry
                </span>
                <div className="flex justify-between">
                  <span>Land Classification:</span>
                  <span className={selectedLocation.is_building ? "text-rose-400 font-bold" : "text-emerald-400 font-bold"}>
                    {selectedLocation.land_category || (selectedLocation.is_building ? "Building / Built-up Area" : "Agricultural Arable Plot")}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Cultivation Feasibility:</span>
                  <span className={selectedLocation.is_building ? "text-rose-400 font-bold" : "text-emerald-400 font-bold"}>
                    {selectedLocation.is_building ? "❌ Not Feasible (Building)" : "✅ Ready for Cultivation"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>ISRIC SoilGrids Data:</span>
                  <span className="text-slate-300 font-medium">
                    {soilTelemetryAvailable ? "Soil telemetry returned" : "Not verified"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Sentinel-2 STAC Pass:</span>
                  <span className="text-slate-300 font-medium">
                    {currentAnalysis?.satellite?.status || "Not verified"}
                  </span>
                </div>
              </div>

            </div>

            {/* Quick helper when analysis not run yet */}
            {selectedLocation.is_building ? (
              <div className="text-center p-3 text-[11px] text-rose-300/90 bg-rose-500/10 border border-rose-500/25 rounded-xl">
                ⚠️ This location is a building or built-up structure. We cannot grow crops here. Please select an empty agricultural plot on the map to view pH, chemicals, and recommended crops.
              </div>
            ) : (
              !landAnalysisResult && !analyzingLand && (
                <div className="text-center p-3 text-[11px] text-slate-500 border border-dashed border-slate-800 rounded-xl">
                  Click "Run Analysis" to retrieve soil nutrients, moisture, pH, and crop suitability for this plot.
                </div>
              )
            )}

            {/* IN-PANEL SOIL ANALYSIS (SUMMARY LINK TO DETAILED REPORT BELOW) */}
            {landAnalysisResult && soilTelemetryAvailable && (
              <div className="mt-3 pt-3 border-t border-slate-800 space-y-3.5 animate-in fade-in duration-300">
                {/* Soil & pH Overview */}
                <div className="p-3 bg-slate-900/90 border border-slate-800 rounded-xl space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center space-x-1.5">
                      <Droplets className="w-3.5 h-3.5" />
                      <span>{t("Soil Telemetry Ready")}</span>
                    </span>
                    <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/30">
                      {landAnalysisResult.nutrients?.ph?.value != null
                        ? `pH ${landAnalysisResult.nutrients.ph.value}`
                        : "Soil telemetry returned"}
                    </span>
                  </div>
                  <div className="text-xs text-slate-300 flex items-center justify-between">
                    <span>{t("Status")}: <strong className="text-emerald-400">{t(landAnalysisResult.soil_condition_category) || landAnalysisResult.soil_condition_category}</strong></span>
                    <span className="text-[11px] text-slate-500">ISRIC SoilGrids</span>
                  </div>
                </div>

                {/* SINGLE NON-DUPLICATED COMPACT LINK TO FULL NUTRIENT REPORT & CROPS BELOW */}
                <div className="pt-1">
                  <a
                    href="#recommended-crops-section"
                    className="p-3 bg-emerald-950/40 hover:bg-emerald-900/40 border border-emerald-500/30 hover:border-emerald-500/60 rounded-xl transition-all flex items-center justify-between group"
                  >
                    <div className="flex items-center space-x-2">
                      <Sprout className="w-4 h-4 text-emerald-400 group-hover:scale-110 transition-transform" />
                      <span className="text-xs font-bold text-white">
                        {t("View 7-Metric Soil Report & Crops Below")} ({landAnalysisResult.recommended_crops?.length || 0})
                      </span>
                    </div>
                    <span className="text-[11px] font-semibold text-emerald-400 flex items-center space-x-1">
                      <span>{t("Scroll Down")}</span>
                      <ArrowRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
                    </span>
                  </a>
                </div>
              </div>
            )}
            {landAnalysisResult && !soilTelemetryAvailable && (
              <div className="mt-3 p-3 text-center text-[11px] text-amber-200 bg-amber-500/10 border border-amber-500/25 rounded-xl">
                Soil data is unavailable for this location. Select an adjacent agricultural field to retrieve soil telemetry.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Selected Field Section */}
      {/* Selected Field Section */}
      {selectedField && (
        <div className="space-y-6">
          {/* Field Details Header */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-6">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">Selected Active Plot</span>
                <h2 className="text-2xl font-black text-white mt-1">{selectedField.name}</h2>
                <p className="text-xs text-slate-400 mt-1">
                  Location: {selectedField.location_name} • Coordinates: {selectedField.latitude}°, {selectedField.longitude}° • Size: {selectedField.area_hectares} Hectares
                </p>
              </div>
              <div className="flex items-center">
                {selectedField.boundary_geojson && (
                  <span className="inline-flex items-center space-x-1 px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-xs font-semibold">
                    <Layers className="w-3.5 h-3.5" />
                    <span>Polygon Boundary Saved</span>
                  </span>
                )}
              </div>
            </div>

            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {/* ========================================================================= */}
            {/* 1. MANUAL START HAZARD ANALYSIS BUTTON & PERMANENT 6-HAZARD DASHBOARD     */}
            {/* ========================================================================= */}
            <div className="bg-slate-950/90 border border-slate-800 rounded-2xl p-6 text-center space-y-3 mb-4">
              <h3 className="text-sm font-bold text-white">Field Ready: {selectedField.name}</h3>
              <p className="text-xs text-slate-400 max-w-md mx-auto">
                Click below to explicitly run the multi-hazard and telemetry scan.
              </p>
            </div>

            {/* THE 6-HAZARD PANEL IS DISPLAYED HERE PERMANENTLY FOR THE FIELD */}
            <SingleSatelliteMultiHazardPanel
              selectedField={selectedField}
              fields={fields}
              onSelectField={selectFieldAndSyncMap}
              onNavigate={onNavigate}
              onSoilContext={setSoilGridContext}
              onAnalysisResult={handlePolygonAnalysisResult}
              uploadWorkflow={uploadWorkflow}
              initialData={landAnalysisResult}
            />

            {/* 2. RUN SAR ANALYSIS & CROP RECOMMENDATIONS BLUE BUTTON */}

            {/* 3. BEFORE / AFTER SATELLITE IMAGERY COMPARISON */}
            {activePolygonAnalysis && (
              <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5 space-y-4">
                <div>
                  <h3 className="text-sm font-bold text-white">
                    Before-and-After Satellite Image Comparison
                  </h3>
                  <p className="text-[11px] text-slate-400 mt-1">
                    Polygon-clipped real Sentinel imagery. Baseline is approximately 60 days before the recent observation window.
                  </p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {[
                    {
                      label: "Before — Baseline",
                      url: activePolygonAnalysis?.before_image_url,
                      date: imageryComparison.before_date || imageryComparison.before_window?.start,
                      source: imageryComparison.before_source
                    },
                    {
                      label: "After — Recent",
                      url: activePolygonAnalysis?.after_image_url,
                      date: imageryComparison.after_date || imageryComparison.after_window?.end,
                      source: imageryComparison.after_source
                    }
                  ].map(({ label, url, date, source }) => (
                    <figure key={label} className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950">
                      {typeof url === 'string' && url && !failedPreviewUrls[url] ? (
                        <img
                          src={resolvePreviewUrl(url)}
                          alt={`${label} satellite image for ${selectedField.name}`}
                          className="w-full aspect-video object-cover"
                          loading="lazy"
                          onError={() => setFailedPreviewUrls((failed) => ({ ...failed, [url]: true }))}
                        />
                      ) : (
                        <div className="aspect-video flex flex-col items-center justify-center gap-2 bg-slate-950 px-4 text-center text-xs text-slate-400">
                          <Satellite className="h-6 w-6 text-slate-600" />
                          <span>
                            {url
                              ? 'Preview could not be loaded. Satellite analysis data is still available.'
                              : 'No satellite preview is available for this period.'}
                          </span>
                        </div>
                      )}
                      <figcaption className="px-3 py-2 space-y-0.5">
                        <span className="block text-xs font-semibold text-white">{label}</span>
                        <span className="block text-[10px] text-slate-400">
                          {[date, source].filter(Boolean).join(' · ') || "Satellite scene not available"}
                        </span>
                      </figcaption>
                    </figure>
                  ))}
                </div>
              </section>
            )}

             <button
              type="button"
              onClick={handleRunSatelliteAnalysis}
              disabled={analyzingLand || actionLoading}
              className="w-full py-4 px-5 rounded-2xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-700 hover:to-cyan-600 text-white font-bold text-sm shadow-lg shadow-blue-500/20 flex items-center justify-center space-x-2 transition-all disabled:opacity-50 cursor-pointer"
            >
              {analyzingLand ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  <span>Running SAR Analysis & Crop Recommendations...</span>
                </>
              ) : (
                <>
                  <Satellite className="w-4 h-4" />
                  <span>Run SAR Analysis & Crop Recommendations</span>
                </>
              )}
            </button>

             {landAnalysisResult && (
          <div className="pt-6 border-t border-slate-800 space-y-8 animate-in fade-in duration-300">
            {/* If Soil Data Unavailable */}
            {!soilTelemetryAvailable ? (
              <div className="p-6 bg-rose-500/10 border border-rose-500/30 rounded-2xl text-center space-y-2">
                <AlertTriangle className="w-8 h-8 text-rose-400 mx-auto" />
                <h3 className="text-base font-bold text-rose-300">
                  Soil data unavailable for this location
                </h3>
                <p className="text-xs text-slate-400 max-w-md mx-auto">
                  {landAnalysisResult.message || "No valid soil telemetry was returned for the selected location. Please select an adjacent agricultural field."}
                </p>
                {landAnalysisResult.recommended_crops?.length ? (
                  <div className="max-w-xl mx-auto pt-2 text-left space-y-2">
                    <p className="text-xs text-slate-300">Crop recommendations returned by the analysis:</p>
                    {landAnalysisResult.recommended_crops.map((crop, index) => (
                      <div key={`${crop.crop_name || 'crop'}-${index}`} className="rounded-lg bg-slate-950/70 border border-slate-800 px-3 py-2 text-xs">
                        <span className="font-semibold text-white">{crop.crop_name || 'Crop recommendation'}</span>
                        {typeof crop.suitability_score === 'number' && Number.isFinite(crop.suitability_score) && (
                          <span className="ml-2 text-emerald-300">{crop.suitability_score}%</span>
                        )}
                        {crop.reason && <p className="mt-1 text-slate-400">{crop.reason}</p>}
                      </div>
                    ))}
                    <p className="text-[11px] text-slate-400">Valid soil telemetry is required for precise crop matching. No additional scores are inferred.</p>
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">Valid soil telemetry is required for precise crop matching. No crop scores are displayed.</p>
                )}
              </div>
            ) : (
              <>
                {/* 4. SOIL COMPOSITION VISUALIZATION */}
                <div className="space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
                          {t("Soil Analysis Report")}
                        </span>
                        <span className="text-xs text-slate-500">•</span>
                        <span className="text-xs font-bold text-white">
                          {t("Status")}: <span className="text-emerald-400">{t(landAnalysisResult.soil_condition_category) || landAnalysisResult.soil_condition_category}</span>
                        </span>
                      </div>
                      <h3 className="text-xl font-black text-white mt-0.5">
                        {t("Soil Chemical & Nutrient Composition")}
                      </h3>
                    </div>

                    <div className="flex items-center space-x-2">
                      <DataTransparencyBadge source="ISRIC SoilGrids 2.0 & Open-Meteo Land Surface" />
                    </div>
                  </div>

                  {/* Nutrient Cards & Progress Bars Grid */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    {/* Nitrogen (N) */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-emerald-400" />
                          <span>{t("Total Nitrogen (N)")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-emerald-400">
                          {landAnalysisResult.nutrients?.nitrogen?.percentage != null ? `${landAnalysisResult.nutrients.nitrogen.percentage}%` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-emerald-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.nitrogen?.percentage || 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.nitrogen?.value != null ? `${landAnalysisResult.nutrients.nitrogen.value} ${landAnalysisResult.nutrients.nitrogen.unit || 'cg/kg'}` : "No data"}</span>
                        <span className="font-semibold text-emerald-400">{landAnalysisResult.nutrients?.nitrogen?.rating ? (t(landAnalysisResult.nutrients.nitrogen.rating) || landAnalysisResult.nutrients.nitrogen.rating) : "—"}</span>
                      </div>
                    </div>

                    {/* Phosphorus (P) */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-amber-400" />
                          <span>{t("Phosphorus (P, Est.)")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-amber-400">
                          {landAnalysisResult.nutrients?.phosphorus?.percentage != null ? `${landAnalysisResult.nutrients.phosphorus.percentage}%` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-amber-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.phosphorus?.percentage || 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.phosphorus?.value != null ? `${landAnalysisResult.nutrients.phosphorus.value} ${landAnalysisResult.nutrients.phosphorus.unit || 'kg/ha (est.)'}` : "No data"}</span>
                        <span className="font-semibold text-amber-400">{landAnalysisResult.nutrients?.phosphorus?.rating ? (t(landAnalysisResult.nutrients.phosphorus.rating) || landAnalysisResult.nutrients.phosphorus.rating) : "—"}</span>
                      </div>
                    </div>

                    {/* Potassium (K) */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-purple-400" />
                          <span>{t("Potassium (K, Est.)")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-purple-400">
                          {landAnalysisResult.nutrients?.potassium?.percentage != null ? `${landAnalysisResult.nutrients.potassium.percentage}%` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-purple-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.potassium?.percentage || 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.potassium?.value != null ? `${landAnalysisResult.nutrients.potassium.value} ${landAnalysisResult.nutrients.potassium.unit || 'kg/ha (est.)'}` : "No data"}</span>
                        <span className="font-semibold text-purple-400">{landAnalysisResult.nutrients?.potassium?.rating ? (t(landAnalysisResult.nutrients.potassium.rating) || landAnalysisResult.nutrients.potassium.rating) : "—"}</span>
                      </div>
                    </div>

                    {/* Organic Carbon (SOC) */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-teal-400" />
                          <span>{t("Organic Matter (SOC)")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-teal-400">
                          {landAnalysisResult.nutrients?.organic_carbon?.percentage != null ? `${landAnalysisResult.nutrients.organic_carbon.percentage}%` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-teal-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.organic_carbon?.percentage || 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.organic_carbon?.value != null ? `${landAnalysisResult.nutrients.organic_carbon.value}% SOM` : "No data"}</span>
                        <span className="font-semibold text-teal-400">{landAnalysisResult.nutrients?.organic_carbon?.rating ? (t(landAnalysisResult.nutrients.organic_carbon.rating) || landAnalysisResult.nutrients.organic_carbon.rating) : "—"}</span>
                      </div>
                    </div>

                    {/* Soil Moisture */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <Droplets className="w-3.5 h-3.5 text-blue-400" />
                          <span>{t("Soil Moisture")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-blue-400">
                          {landAnalysisResult.nutrients?.moisture?.percentage != null ? `${landAnalysisResult.nutrients.moisture.percentage}%` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-blue-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.moisture?.percentage || 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.moisture?.value != null ? `Volumetric: ${landAnalysisResult.nutrients.moisture.value}%` : "No data"}</span>
                        <span className="font-semibold text-blue-400">{t(landAnalysisResult.nutrients?.moisture?.rating || "Adequate") || landAnalysisResult.nutrients?.moisture?.rating}</span>
                      </div>
                    </div>

                    {/* Soil pH */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-emerald-300" />
                          <span>{t("Soil pH")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-emerald-300">
                          {landAnalysisResult.nutrients?.ph?.value != null ? `pH ${landAnalysisResult.nutrients.ph.value}` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-emerald-400 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.ph?.value != null ? ((landAnalysisResult.nutrients.ph.value / 14) * 100) : 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>Scale: 0 - 14</span>
                        <span className="font-semibold text-emerald-300">{t(landAnalysisResult.nutrients?.ph?.rating || "Neutral") || landAnalysisResult.nutrients?.ph?.rating}</span>
                      </div>
                    </div>

                    {/* Salinity / EC */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <span className="w-2 h-2 rounded-full bg-cyan-400" />
                          <span>{t("Salinity (EC)")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-cyan-400">
                          {landAnalysisResult.nutrients?.salinity?.value != null ? `${landAnalysisResult.nutrients.salinity.value} dS/m` : "—"}
                        </span>
                      </div>
                      <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className="bg-cyan-500 h-full rounded-full transition-all duration-700"
                          style={{ width: `${landAnalysisResult.nutrients?.salinity?.value != null ? Math.min(100, (landAnalysisResult.nutrients.salinity.value / 3) * 100) : 0}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] text-slate-400">
                        <span>{landAnalysisResult.nutrients?.salinity?.unit || "Electrical conductivity"}</span>
                        <span className="font-semibold text-cyan-400">
                          {landAnalysisResult.nutrients?.salinity?.rating || "—"}
                        </span>
                      </div>
                    </div>

                    {/* Recovery Window */}
                    <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-2 flex flex-col justify-between">
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-bold text-slate-300 flex items-center space-x-1">
                          <Calendar className="w-3.5 h-3.5 text-emerald-400" />
                          <span>{t("Recovery Period")}</span>
                        </span>
                        <span className="text-xs font-bold font-mono text-emerald-400">
                          {typeof landAnalysisResult.recovery_days_min === 'number'
                            ? landAnalysisResult.recovery_days_min === 0
                              ? t("Ready")
                              : `${landAnalysisResult.recovery_days_min}d`
                            : "—"}
                        </span>
                      </div>
                      <div className="text-xs text-white font-bold font-mono">
                        {typeof landAnalysisResult.recovery_days_min === 'number' &&
                        typeof landAnalysisResult.recovery_days_max === 'number'
                          ? `${landAnalysisResult.recovery_days_min}-${landAnalysisResult.recovery_days_max} Days`
                          : "Recovery period unavailable"}
                      </div>
                      <span className="text-[11px] text-slate-400 truncate">
                        {landAnalysisResult.waiting_period_summary || "No recovery-period guidance was returned."}
                      </span>
                    </div>
                  </div>
                </div>

                {/* 5. CROP RECOMMENDATION BASED ON SOIL ANALYSIS (ONLY DISPLAYED ONCE HERE) */}
                <div id="recommended-crops-section" className="space-y-4 scroll-mt-24">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-lg font-black text-white flex items-center space-x-2">
                        <Sprout className="w-5 h-5 text-emerald-400" />
                        <span>{t("Recommended Crops for Analyzed Land")} ({landAnalysisResult.recommended_crops?.length || 0})</span>
                      </h3>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {t("Generated dynamically by evaluating nitrogen, phosphorus, potassium, pH, moisture, and soil texture requirements.")}
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {landAnalysisResult.recommended_crops && landAnalysisResult.recommended_crops.length > 0 ? (
                      landAnalysisResult.recommended_crops.map((crop, idx) => (
                        <div
                          key={idx}
                          className="bg-slate-950/80 border border-slate-800 rounded-2xl p-5 hover:border-emerald-500/40 transition-all space-y-3 flex flex-col justify-between"
                        >
                          <div>
                            <div className="flex items-start justify-between gap-2">
                              <h4 className="text-sm font-bold text-white flex items-center space-x-1.5">
                                <span>{t(crop.crop_name) || crop.crop_name}</span>
                              </h4>
                              {typeof crop.suitability_score === 'number' && Number.isFinite(crop.suitability_score) && (
                                <span className="flex items-center space-x-1 bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-2.5 py-0.5 rounded-full text-xs font-bold font-mono shrink-0">
                                  <TrendingUp className="w-3 h-3" />
                                  <span>{crop.suitability_score}% {t("suitable")}</span>
                                </span>
                              )}
                            </div>

                            <p className="text-xs text-emerald-200/90 bg-emerald-950/30 p-2 rounded-lg border border-emerald-500/20 mt-2">
                              <strong>{t("Reason")}: </strong>{t(crop.reason) || crop.reason}
                            </p>

                            <div className="space-y-1 mt-3 text-[11px] text-slate-400">
                              <p>
                                <strong className="text-slate-300">{t("Soil Requirement")}: </strong>
                                {t(crop.required_soil_condition) || crop.required_soil_condition}
                              </p>
                              {crop.expected_growing_conditions && (
                                <p>
                                  <strong className="text-slate-300">{t("Growing Conditions")}: </strong>
                                  {t(crop.expected_growing_conditions) || crop.expected_growing_conditions}
                                </p>
                              )}
                            </div>
                          </div>

                          {crop.important_precautions && (
                            <div className="bg-amber-500/10 border border-amber-500/20 text-amber-300 p-2 rounded-lg text-[11px] mt-2">
                              <strong>{t("Precaution")}: </strong>{t(crop.important_precautions) || crop.important_precautions}
                            </div>
                          )}
                        </div>
                      ))
                    ) : (
                      <div className="p-6 bg-slate-950 text-slate-400 rounded-xl text-center text-xs col-span-3">
                        No crop recommendations were returned for this analysis.
                      </div>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        )}

            {/* 4. CROP & SOIL ANALYSIS SECTION */}
            {landAnalysisResult && soilTelemetryAvailable && (
              <div className="pt-6 border-t border-slate-800 space-y-6">
                <div>
                  <h3 className="text-lg font-black text-white flex items-center space-x-2">
                    <Sprout className="w-5 h-5 text-emerald-400" />
                    <span>Crop and Soil Analysis</span>
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    ISRIC SoilGrids & Open-Meteo Land Surface Telemetry
                  </p>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4">
                    <div className="text-[11px] text-slate-400 font-medium">Soil Condition</div>
                    <div className="text-base font-extrabold text-white mt-1">
                      {landAnalysisResult.soil_condition_category}
                    </div>
                  </div>
                  <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4">
                    <div className="text-[11px] text-slate-400 font-medium">Soil pH</div>
                    <div className="text-base font-extrabold text-emerald-300 font-mono mt-1">
                      {soilSummaryValue(landAnalysisResult.nutrients?.ph?.value)}
                    </div>
                  </div>
                  <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4">
                    <div className="text-[11px] text-slate-400 font-medium">Total Nitrogen (N)</div>
                    <div className="text-base font-extrabold text-emerald-400 font-mono mt-1">
                      {soilSummaryValue(landAnalysisResult.nutrients?.nitrogen?.value, ' kg/ha')}
                    </div>
                  </div>
                  <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4">
                    <div className="text-[11px] text-slate-400 font-medium">Soil Moisture</div>
                    <div className="text-base font-extrabold text-blue-400 font-mono mt-1">
                      {soilSummaryValue(landAnalysisResult.nutrients?.moisture?.value, '% Vol.')}
                    </div>
                  </div>
                </div>
              </div>
            )}
         {/* ========================================================================= */}
{/* APPLICABLE GOVERNMENT RELIEF & SUBSIDIES (LOCATION-AWARE)                 */}
{/* ========================================================================= */}
{landAnalysisResult && landAnalysisResult.soil_context && landAnalysisResult.schemes?.schemes && (
  <div className="bg-slate-950/90 border border-slate-800 rounded-2xl p-6 space-y-4 mt-6 shadow-xl">
    <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-slate-800 pb-3 gap-3">
      <div>
        <h4 className="text-sm font-bold text-white flex items-center space-x-2">
          <span>🌾 Applicable Government Relief & Subsidies</span>
        </h4>
        <p className="text-xs text-slate-400 mt-0.5">
          Detected active disaster criteria for {selectedField?.name} ({landAnalysisResult.schemes.hazards?.join(', ') || 'General'}).
        </p>
      </div>

      <div className="flex items-center space-x-2">
        <select
          value={selectedSchemeCategory}
          onChange={(e) => setSelectedSchemeCategory(e.target.value)}
          className="bg-slate-900 border border-slate-700 text-white text-xs rounded-xl px-3 py-2 focus:outline-none focus:border-emerald-500 cursor-pointer"
        >
          <option value="ALL">All Categories ({landAnalysisResult.schemes.schemes.length})</option>
          <option value="CENTRAL">Central Schemes</option>
          <option value="Crop Insurance">Crop Insurance</option>
          <option value="Disaster Relief">Disaster Relief</option>
        </select>
      </div>
    </div>

    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {landAnalysisResult.schemes.schemes
        .filter(scheme => {
          if (selectedSchemeCategory === 'ALL') return true;
          if (selectedSchemeCategory === 'CENTRAL') return scheme.scope === 'CENTRAL';
          return scheme.category?.includes(selectedSchemeCategory);
        })
        .map((scheme, idx) => (
          <div key={idx} className="p-4 bg-slate-900/80 border border-slate-800 hover:border-slate-700 rounded-xl space-y-2 flex flex-col justify-between transition-all">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-white">{scheme.scheme_name}</span>
                <span className="text-[10px] font-mono bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded border border-blue-500/20">
                  {scheme.scheme_code}
                </span>
              </div>
              <p className="text-[11px] text-slate-300 mt-1 line-clamp-2">{scheme.summary}</p>
            </div>
            <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between">
              <span className="text-[10px] text-slate-400">Helpline: {scheme.helpline || '14447'}</span>
              <button
                type="button"
                onClick={() => {
                  const schemeCode = String(scheme.scheme_code || '').trim();
                  if (!schemeCode) {
                    setError('This scheme does not have a scheme code to open in Government Support.');
                    return;
                  }
                  try {
                    localStorage.setItem('agriguard_selected_scheme_code', schemeCode);
                  } catch (storageError) {
                    console.warn('Could not cache the selected scheme code:', storageError);
                  }
                  onNavigate?.('gov-support', { schemeCode });
                }}
                className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-semibold transition-all cursor-pointer shadow-sm"
              >
                Apply / Claim
              </button>
            </div>
          </div>
        ))}
    </div>
  </div>
)}
            {/* History Section */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 sm:p-8 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div className="flex items-center space-x-2">
                  <Calendar className="w-5 h-5 text-emerald-400" />
                  <h3 className="text-base font-bold text-white">
                    Previous Scans & History for {selectedField.name}
                  </h3>
                </div>
                <span className="text-xs text-slate-400">
                  {fieldAnalysesHistory.length} {fieldAnalysesHistory.length === 1 ? "scan on record" : "scans on record"}
                </span>
              </div>

              {loadingHistory ? (
                <div className="py-8 text-center text-xs text-slate-400">
                  <div className="w-5 h-5 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                  <span>Loading previous scans for Field #{selectedField.id}...</span>
                </div>
              ) : fieldAnalysesHistory.length === 0 ? (
                <div className="py-6 text-center text-xs text-slate-400">
                  No past scan records found for this field. Run a scan above to create the initial baseline.
                </div>
              ) : (
                <div className="space-y-2">
                  {fieldAnalysesHistory.map((scan, idx) => (
                    <div
                      key={scan.id || idx}
                      className="p-4 rounded-2xl border border-slate-800 bg-slate-950/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                    >
                      <div className="flex items-center space-x-3">
                        <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                          <Satellite className="w-4 h-4" />
                        </div>
                        <div>
                          <div className="flex items-center space-x-2">
                            <span className="text-xs font-bold text-white">Field Scan Record #{scan.field_id}</span>
                          </div>
                          <div className="text-[11px] text-slate-400 mt-0.5">
                            {new Date(scan.created_at).toLocaleString()} • Flood: {scan.flood_percentage != null ? `${scan.flood_percentage}%` : "Unavailable"} • Soil: {scan.soil_condition_category}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center space-x-2">
                        <button
                          type="button"
                          onClick={() => {
                            setCurrentAnalysis(scan);
                            setShowFullReport(true);
                          }}
                          className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-all cursor-pointer"
                        >
                          Inspect This Scan
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
      {/* Add Field Modal */}
      {isAddModalOpen && (
        <FieldMapModal
          onClose={() => setIsAddModalOpen(false)}
          onSaveField={handleSaveField}
        />
      )}

      {/* Live Camera Modal */}
      {isCameraOpen && (
        <CameraModal
          title={`Capture ${uploadImageType} Photo for ${selectedField?.name}`}
          onClose={() => setIsCameraOpen(false)}
          onCapture={(file) => executeSoilUpload(file)}
        />
      )}

    </div>
  );
}
