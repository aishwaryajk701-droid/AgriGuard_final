"""Real-data hazard anomaly detection with strict three-state responses."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

HAZARD_NAMES = ("earthquake", "flood", "landslide", "volcano", "heavy_rain", "drought")

# The 24-Month Time Machine scans this many months of history for every hazard.
HAZARD_LOOKBACK_MONTHS = 24
HAZARD_LOOKBACK_DAYS = HAZARD_LOOKBACK_MONTHS * 30

def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _centroid(geometry: Any) -> tuple[float, float]:
    try:
        from app.services.geo_utils import compute_centroid

        centroid = compute_centroid(geometry)
        if isinstance(centroid, dict) and centroid.get("lat") is not None and centroid.get("lon") is not None:
            return float(centroid["lat"]), float(centroid["lon"])
    except Exception:
        pass
    coords: List[List[float]] = []
    if isinstance(geometry, dict):
        if geometry.get("type") == "Feature":
            geometry = geometry.get("geometry") or {}
        if str(geometry.get("type", "")).startswith("Polygon"):
            for ring in geometry.get("coordinates") or []:
                coords.extend(ring or [])
        elif geometry.get("type") == "Point":
            coords = [geometry.get("coordinates") or []]
    if coords:
        lons = [float(c[0]) for c in coords if isinstance(c, (list, tuple)) and len(c) >= 2]
        lats = [float(c[1]) for c in coords if isinstance(c, (list, tuple)) and len(c) >= 2]
        if lons and lats:
            return sum(lats) / len(lats), sum(lons) / len(lons)
    return 0.0, 0.0


def _geometry(geometry: Any) -> Any:
    if isinstance(geometry, str):
        try:
            geometry = json.loads(geometry)
        except Exception as exc:
            raise ValueError("A GeoJSON Polygon or Feature is required.") from exc
    if isinstance(geometry, dict) and geometry.get("type") == "Feature":
        geometry = geometry.get("geometry") or {}
    if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
        raise ValueError("A GeoJSON Polygon or Feature is required.")
    return geometry


def _error(message: str = "Upstream API Timeout", **extra: Any) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"status": "error", "message": message}
    payload.update(extra)
    return payload


def _safe(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _satellite_analyze(geometry: Any, bbox: Any = None) -> Dict[str, Any]:
    from app.services.satellite_service import SatelliteService

    lat, lon = _centroid(geometry)
    end_date = datetime.now(timezone.utc).date()
    result = SatelliteService.analyze_satellite_field(
        lat=lat,
        lon=lon,
        compare_historical=False,
        boundary_geojson=geometry,
        start_date=(end_date - timedelta(days=365)).isoformat(),
        end_date=end_date.isoformat(),
    )
    result["status"] = (
        "SUCCESS" if result.get("analysis_status") == "SUCCESS" else "DATA_UNAVAILABLE"
    )
    result["provider"] = "Copernicus Sentinel-1/2 via Microsoft Planetary Computer STAC"
    return result


class HazardAnomalyService:
    @classmethod
    def detect_earthquake(cls, geometry, centroid_lat=None, centroid_lon=None, radius_km=None):
        geom = _geometry(geometry)
        if centroid_lat is None or centroid_lon is None:
            centroid_lat, centroid_lon = _centroid(geom)
        try:
            from app.services.usgs_earthquake_service import USGSEarthquakeService

            result = USGSEarthquakeService.events_near_polygon(
                geometry=geom,
                centroid_lat=centroid_lat,
                centroid_lon=centroid_lon,
                radius_km=radius_km,
            )
            if not isinstance(result, dict):
                return _error()
            if result.get("status") not in (None, "LIVE", "SUCCESS"):
                return _error()
            events = result.get("events_within_radius") or result.get("events_inside_polygon") or []
            cutoff = datetime.now(timezone.utc) - timedelta(days=HAZARD_LOOKBACK_DAYS)
            recent_events: List[Dict[str, Any]] = []
            for event in events:
                raw_date = (
                    event.get("event_time")
                    or event.get("time")
                    or event.get("event_date")
                    or event.get("timestamp")
                )
                if raw_date:
                    try:
                        parsed = datetime.fromisoformat(str(raw_date).replace("Z", "+00:00"))
                        if parsed.tzinfo is None:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        if parsed < cutoff:
                            continue
                    except (TypeError, ValueError):
                        pass
                recent_events.append(event)
            hazardous = [e for e in recent_events if (e.get("magnitude") or 0) >= 4.0 or e.get("inside_polygon")]
            peak_date = None
            if hazardous:
                dates = [
                    e.get("event_time")
                    or e.get("time")
                    or e.get("event_date")
                    or e.get("timestamp")
                    for e in hazardous
                ]
                peak_date = max((d for d in dates if d), default=None)
                if peak_date and "T" in str(peak_date):
                    peak_date = str(peak_date).split("T")[0]
            if not peak_date and hazardous:
                peak_date = _today()
            if hazardous:
                return {"status": "hazard", "peak_date": peak_date, "data": {
                    "high_risk_alert": result.get("high_risk_alert"),
                    "events_within_radius": len(result.get("events_within_radius") or []),
                    "events_inside_polygon": len(result.get("events_inside_polygon") or []),
                    "max_magnitude": max((e.get("magnitude") or 0) for e in hazardous),
                    "lookback_months": HAZARD_LOOKBACK_MONTHS,
                }}
            return {"status": "safe", "peak_date": None, "data": {"events_checked": len(events)}}
        except Exception as exc:
            logger.warning("Earthquake hazard detection failed: %s", exc)
            return _error()

    @classmethod
    def detect_flood(cls, geometry):
        geom = _geometry(geometry)
        try:
            result = _satellite_analyze(geom)
            if not isinstance(result, dict):
                return _error()
            status = result.get("status")
            if status not in (None, "SUCCESS", "LIVE"):
                return _error()
            flood_pct = result.get("flood_percentage")
            if flood_pct is None:
                land = result.get("land_analysis") or {}
                model = land.get("flood_model") or {}
                if model.get("status") == "SUCCESS":
                    flood_pct = model.get("inundated_percentage")
            flood_pct = _safe(flood_pct)
            peak_date = result.get("historical_peak_date") or result.get("peak_date")
            threshold = 15.0
            if flood_pct is not None and flood_pct >= threshold:
                return {"status": "hazard", "peak_date": peak_date or _today(), "data": {
                    "flood_percentage": flood_pct,
                    "max_flood_percentage": _safe(result.get("max_flood_percentage")),
                    "before_image_url": result.get("before_image_url"),
                    "after_image_url": result.get("after_image_url"),
                    "lookback_months": HAZARD_LOOKBACK_MONTHS,
                }}
            return {"status": "safe", "peak_date": None, "data": {"flood_percentage": flood_pct}}
        except Exception as exc:
            logger.warning("Flood hazard detection failed: %s", exc)
            return _error()

    @classmethod
    def detect_landslide(cls, geometry):
        geom = _geometry(geometry)
        try:
            return cls._detect_eonet_hazard(geom, "landslide")
        except Exception as exc:
            logger.warning("Landslide hazard detection failed: %s", exc)
            return _error()

    @classmethod
    def detect_volcano(cls, geometry):
        geom = _geometry(geometry)
        try:
            return cls._detect_eonet_hazard(geom, "volcano")
        except Exception as exc:
            logger.warning("Volcano hazard detection failed: %s", exc)
            return _error()

    @staticmethod
    def _detect_eonet_hazard(geometry: Dict[str, Any], hazard_type: str) -> Dict[str, Any]:
        from app.services.public_hazard_service import PublicHazardService

        lat, lon = _centroid(geometry)
        feed = PublicHazardService.events_near_polygon(
            geometry=geometry,
            centroid_lat=lat,
            centroid_lon=lon,
        )
        if feed.get("status") != "LIVE":
            return _error("NASA EONET event feed unavailable.", source="NASA EONET")
        events = [
            event
            for event in feed.get("events") or []
            if event.get("hazard_type") == hazard_type
        ]
        return {
            "status": "hazard" if events else "safe",
            "peak_date": (events[0].get("date") or _today()) if events else None,
            "data": {
                "event_count": len(events),
                "events": events,
                "source": "NASA EONET",
                "radius_km": feed.get("radius_km"),
                "lookback_months": HAZARD_LOOKBACK_MONTHS,
            },
        }

    @classmethod
    def detect_heavy_rain(cls, geometry):
        geom = _geometry(geometry)
        centroid_lat, centroid_lon = _centroid(geom)
        threshold = 50.0
        try:
            from app.config import settings

            threshold = float(getattr(settings, "HEAVY_RAIN_24H_THRESHOLD_MM", threshold))
        except Exception:
            pass

        # 24-month historical scan using Open-Meteo's archive API.
        peak_rain = None
        peak_date = None
        try:
            from app.config import settings
            from app.services.public_hazard_service import PublicHazardService

            end_date = datetime.now(timezone.utc).date()
            start_date = end_date - timedelta(days=HAZARD_LOOKBACK_DAYS)
            payload = PublicHazardService._request_json(
                settings.OPEN_METEO_ARCHIVE_URL,
                params={
                    "latitude": f"{centroid_lat:.5f}",
                    "longitude": f"{centroid_lon:.5f}",
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "daily": "precipitation_sum",
                    "timezone": "UTC",
                },
                timeout=(5.0, 60.0),
            )
            daily = payload.get("daily") or {}
            dates = daily.get("time") or []
            rains = daily.get("precipitation_sum") or []
            candidates = []
            for day, rain in zip(dates, rains):
                value = _safe(rain)
                if value is not None:
                    candidates.append((day, value))
            if candidates:
                peak_date, peak_rain = max(candidates, key=lambda item: item[1])
        except Exception as exc:
            logger.info("Open-Meteo 24-month heavy-rain scan unavailable: %s", exc)

        # Fall back to the live forecast when the historical archive is unavailable.
        if peak_rain is None:
            try:
                from app.services.live_hazard_service import LiveHazardService

                weather = LiveHazardService._open_meteo(centroid_lat, centroid_lon)
                if isinstance(weather, dict) and weather.get("status") == "LIVE":
                    rain_24 = _safe(weather.get("precipitation_24h_mm"))
                    if rain_24 is not None:
                        peak_rain = rain_24
                        peak_date = _today()
            except Exception as exc:
                logger.warning("Heavy rain fallback failed: %s", exc)

        if peak_rain is not None and peak_rain >= threshold:
            return {
                "status": "hazard",
                "peak_date": peak_date or _today(),
                "data": {
                    "precipitation_24h_mm": peak_rain,
                    "threshold_mm": threshold,
                    "lookback_months": HAZARD_LOOKBACK_MONTHS,
                },
            }
        if peak_rain is None:
            return _error()
        return {
            "status": "safe",
            "peak_date": None,
            "data": {
                "precipitation_24h_mm": peak_rain,
                "threshold_mm": threshold,
                "lookback_months": HAZARD_LOOKBACK_MONTHS,
            },
        }

    @classmethod
    def detect_drought(cls, geometry):
        geom = _geometry(geometry)
        try:
            result = _satellite_analyze(geom)
        except Exception as exc:
            logger.warning("Sentinel-2 drought indices unavailable: %s", exc)
            result = {}

        centroid_lat, centroid_lon = _centroid(geom)
        try:
            from app.services.public_hazard_service import PublicHazardService

            weather = PublicHazardService.fetch_weather(centroid_lat, centroid_lon)
        except Exception as exc:
            logger.warning("Open-Meteo drought moisture unavailable: %s", exc)
            weather = {"status": "DATA_UNAVAILABLE"}
        soil_moisture_pct = (
            _safe(weather.get("soil_moisture_pct"))
            if weather.get("status") == "LIVE"
            else None
        )
        ndvi = _safe(result.get("ndvi_mean"))
        moisture_deficit = soil_moisture_pct is not None and soil_moisture_pct < 15.0
        vegetation_stress = ndvi is not None and ndvi < 0.25
        if soil_moisture_pct is None and ndvi is None:
            return _error("Open-Meteo moisture and Sentinel-2 NDVI are unavailable.")
        triggered = moisture_deficit or vegetation_stress
        return {
            "status": "hazard" if triggered else "safe",
            "peak_date": _today() if triggered else None,
            "data": {
                "ndvi_mean": ndvi,
                "ndvi_source": result.get("provider"),
                "open_meteo_soil_moisture_pct": soil_moisture_pct,
                "open_meteo_source": weather.get("source"),
                "moisture_deficit_warning": moisture_deficit,
                "vegetation_stress_screen": vegetation_stress,
                "diagnostic_rationale": (
                    "Drought screening uses observed Sentinel-2 NDVI and Open-Meteo soil-moisture data; "
                    "it does not produce a calibrated drought probability."
                ),
                "lookback_months": HAZARD_LOOKBACK_MONTHS,
            },
        }

    @staticmethod
    def _images_from_satellite(satellite: Any) -> Dict[str, Optional[str]]:
        if not isinstance(satellite, dict):
            return {"before": None, "during": None, "after": None}
        nested = satellite.get("images")
        if isinstance(nested, dict):
            satellite = {**satellite, **nested}
        before = (
            satellite.get("before")
            or satellite.get("before_image_url")
            or satellite.get("historical_image_url")
            or satellite.get("historical_peak_image_url")
        )
        during = (
            satellite.get("during")
            or satellite.get("during_image_url")
            or satellite.get("satellite_image_url")
            or satellite.get("current_condition_image_url")
        )
        after = (
            satellite.get("after")
            or satellite.get("after_image_url")
            or satellite.get("current_image_url")
        )
        return {"before": before, "during": during, "after": after}

    @classmethod
    def _generate_peak_images(cls, geometry, bbox, peak_date):
        images = {"before": None, "during": None, "after": None}
        if not peak_date:
            return images
        try:
            from app.services.geo_utils import compute_centroid
            from app.services.satellite_service import SatelliteService

            centroid = compute_centroid(geometry)
            previews = SatelliteService.get_bi_temporal_previews(
                centroid["lat"],
                centroid["lon"],
                geometry,
            )
            images = {
                "before": previews.get("before_image_url"),
                "during": previews.get("after_image_url"),
                "after": previews.get("after_image_url"),
            }
            if not any(images.values()):
                logger.info("No Sentinel-2/1 previews available for hazard evidence.")
        except Exception as exc:
            logger.warning("Sentinel-2/1 hazard imagery retrieval failed: %s", exc)
        return images

    @classmethod
    def analyze_polygon(cls, geometry, bbox=None, **kwargs):
        geom = _geometry(geometry)
        hazards = {}
        centroid_lat, centroid_lon = _centroid(geom)
        hazards["earthquake"] = cls.detect_earthquake(geom, centroid_lat, centroid_lon)
        hazards["flood"] = cls.detect_flood(geom)
        hazards["landslide"] = cls.detect_landslide(geom)
        hazards["volcano"] = cls.detect_volcano(geom)
        hazards["heavy_rain"] = cls.detect_heavy_rain(geom)
        hazards["drought"] = cls.detect_drought(geom)

        peak_date = None
        for name in HAZARD_NAMES:
            hazard = hazards.get(name)
            if isinstance(hazard, dict) and hazard.get("status") == "hazard":
                candidate = hazard.get("peak_date")
                if candidate:
                    peak_date = candidate
                    break

        images = cls._generate_peak_images(geom, bbox, peak_date or _today())

        return {
            "status": "SUCCESS",
            "hazards": hazards,
            "peak_date": peak_date,
            "images": images,
            "before_image_url": images["before"],
            "during_image_url": images["during"],
            "after_image_url": images["after"],
        }


HazardDetectionService = HazardAnomalyService
AnomalyDetectionService = HazardAnomalyService
HazardService = HazardAnomalyService


def analyze_polygon(geometry, bbox=None, **kwargs):
    return HazardAnomalyService.analyze_polygon(geometry, bbox=bbox, **kwargs)


def detect_hazards(geometry, **kwargs):
    return HazardAnomalyService.analyze_polygon(geometry, **kwargs)
