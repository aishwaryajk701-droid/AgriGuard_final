from __future__ import annotations

import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import requests

from app.config import settings
from app.services.disaster_service import haversine_distance_km
from app.services.geo_utils import polygon_contains_point
from app.services.usgs_earthquake_service import USGSEarthquakeService

logger = logging.getLogger(__name__)

EONET_EVENTS_URL = "https://eonet.gsfc.nasa.gov/api/v3/events"
USGS_LIVE_EVENTS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
RETRYABLE_STATUS_CODES = {408, 425, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3


class PublicHazardService:
    """Free public event and weather feeds used by dashboard hazard views."""

    @staticmethod
    def _request_json(
        url: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: Tuple[float, float] = (5.0, 20.0),
    ) -> Dict[str, Any]:
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = requests.get(
                    url,
                    params=params,
                    headers={"User-Agent": "AgriGuard/6.0 (public hazard data)"},
                    timeout=timeout,
                )
            except requests.RequestException:
                if attempt + 1 == MAX_ATTEMPTS:
                    raise
                time.sleep((2**attempt) * 0.5 + random.uniform(0.0, 0.2))
                continue

            if response.status_code in RETRYABLE_STATUS_CODES:
                if attempt + 1 < MAX_ATTEMPTS:
                    retry_after = response.headers.get("Retry-After")
                    try:
                        delay = min(float(retry_after), 8.0) if retry_after else 0.5 * (2**attempt)
                    except ValueError:
                        delay = 0.5 * (2**attempt)
                    time.sleep(delay + random.uniform(0.0, 0.2))
                    continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError(f"Expected a JSON object from {url}")
            return payload

        raise RuntimeError(f"Request failed after {MAX_ATTEMPTS} attempts: {url}")

    @classmethod
    def fetch_eonet_events(cls) -> Dict[str, Any]:
        payload = cls._request_json(EONET_EVENTS_URL, params={"status": "open"})
        categories = {
            "volcano": ("volcano",),
            "landslide": ("landslide",),
            "flood": ("flood",),
            "severe_storm": ("severe storm", "severe storms", "storm"),
        }
        events: List[Dict[str, Any]] = []
        for raw in payload.get("events") or []:
            if not isinstance(raw, dict):
                continue
            raw_categories = raw.get("categories") or []
            category_names = [
                str(item.get("title", ""))
                for item in raw_categories
                if isinstance(item, dict)
            ]
            category_text = " ".join(category_names).lower()
            hazard_type = next(
                (
                    name
                    for name, needles in categories.items()
                    if any(needle in category_text for needle in needles)
                ),
                None,
            )
            if hazard_type is None:
                continue

            geometries = raw.get("geometry") or []
            latest_geometry = geometries[-1] if geometries else {}
            coordinates = cls._representative_coordinates(
                latest_geometry.get("coordinates")
                if isinstance(latest_geometry, dict)
                else None
            )
            events.append(
                {
                    "id": raw.get("id"),
                    "title": raw.get("title") or "Unnamed natural hazard",
                    "hazard_type": hazard_type,
                    "category": category_names,
                    "status": "ACTIVE",
                    "date": latest_geometry.get("date")
                    if isinstance(latest_geometry, dict)
                    else None,
                    "coordinates": coordinates,
                    "geometry": latest_geometry,
                    "source": "NASA EONET",
                    "source_url": raw.get("link") or EONET_EVENTS_URL,
                }
            )
        return {
            "status": "LIVE",
            "source": EONET_EVENTS_URL + "?status=open",
            "events": events,
            "total_events": len(events),
        }

    @staticmethod
    def _representative_coordinates(coordinates: Any) -> Optional[List[float]]:
        points: List[Tuple[float, float]] = []

        def collect(value: Any) -> None:
            if (
                isinstance(value, (list, tuple))
                and len(value) >= 2
                and isinstance(value[0], (int, float))
                and isinstance(value[1], (int, float))
            ):
                points.append((float(value[0]), float(value[1])))
            elif isinstance(value, (list, tuple)):
                for child in value:
                    collect(child)

        collect(coordinates)
        if not points:
            return None
        return [
            sum(point[0] for point in points) / len(points),
            sum(point[1] for point in points) / len(points),
        ]

    @classmethod
    def fetch_live_earthquakes(cls) -> Dict[str, Any]:
        payload = cls._request_json(
            USGS_LIVE_EVENTS_URL,
            params={
                "format": "geojson",
                "minmagnitude": 4.0,
                "limit": 10,
                "orderby": "time",
            },
        )
        events = []
        for feature in payload.get("features") or []:
            event = USGSEarthquakeService.parse_feature(feature)
            if event is not None:
                event["source"] = "USGS Earthquake Hazards Program (live M4+ query)"
                events.append(event)
        return {
            "status": "LIVE",
            "source": USGS_LIVE_EVENTS_URL,
            "total_events": len(events),
            "events": events,
        }

    @classmethod
    def fetch_weather(cls, lat: float, lon: float) -> Dict[str, Any]:
        payload = cls._request_json(
            settings.OPEN_METEO_FORECAST_URL,
            params={
                "latitude": f"{lat:.5f}",
                "longitude": f"{lon:.5f}",
                "hourly": "precipitation,soil_moisture_0_to_1cm,soil_moisture_1_to_3cm",
                "forecast_hours": 24,
                "timezone": "UTC",
            },
        )
        hourly = payload.get("hourly") or {}
        rain_values = cls._valid_values(hourly.get("precipitation"))
        soil_values = cls._valid_values(hourly.get("soil_moisture_0_to_1cm")) + cls._valid_values(
            hourly.get("soil_moisture_1_to_3cm")
        )
        rain_total = sum(rain_values) if len(rain_values) == 24 else None
        soil_moisture_pct = (
            sum(soil_values) / len(soil_values) * 100.0 if soil_values else None
        )
        has_values = rain_total is not None or soil_moisture_pct is not None
        return {
            "status": "LIVE" if has_values else "DATA_UNAVAILABLE",
            "precipitation_24h_mm": round(rain_total, 1) if rain_total is not None else None,
            "precipitation_data_kind": "FORECAST_24H",
            "soil_moisture_pct": (
                round(soil_moisture_pct, 1) if soil_moisture_pct is not None else None
            ),
            "source": "Open-Meteo Forecast API",
        }

    @staticmethod
    def _valid_values(values: Any) -> List[float]:
        if not isinstance(values, list):
            return []
        valid = []
        for value in values[:24]:
            try:
                numeric = float(value)
            except (TypeError, ValueError):
                continue
            if numeric == numeric and abs(numeric) != float("inf"):
                valid.append(numeric)
        return valid

    @classmethod
    def fetch_flood_data(cls, lat: float, lon: float) -> Dict[str, Any]:
        payload = cls._request_json(
            settings.OPEN_METEO_FLOOD_URL,
            params={
                "latitude": f"{lat:.5f}",
                "longitude": f"{lon:.5f}",
                "daily": "river_discharge,river_discharge_mean,river_discharge_median,river_discharge_max",
                "forecast_days": 7,
                "past_days": 14,
            },
        )
        daily = payload.get("daily") or {}
        dates = daily.get("time") or []
        discharge = daily.get("river_discharge") or []
        samples = []
        for index, value in enumerate(discharge):
            try:
                numeric = float(value)
            except (TypeError, ValueError):
                continue
            if numeric == numeric and abs(numeric) != float("inf"):
                samples.append((dates[index] if index < len(dates) else None, numeric))
        discharge_series = [
            PublicHazardService._valid_unbounded_values(daily.get(key))
            for key in (
                "river_discharge",
                "river_discharge_mean",
                "river_discharge_median",
                "river_discharge_max",
            )
        ]
        return {
            "status": "LIVE" if any(discharge_series) else "DATA_UNAVAILABLE",
            "source": "Open-Meteo Flood API (GloFAS)",
            "daily": daily,
            "latest_discharge_date": samples[-1][0] if samples else None,
            "latest_discharge_m3_s": samples[-1][1] if samples else None,
            "maximum_discharge_m3_s": (
                max(value for _, value in samples) if samples else None
            ),
            "maximum_forecast_discharge_m3_s": (
                max(discharge_series[3]) if discharge_series[3] else None
            ),
        }

    @staticmethod
    def _valid_unbounded_values(values: Any) -> List[float]:
        if not isinstance(values, list):
            return []
        valid = []
        for value in values:
            try:
                numeric = float(value)
            except (TypeError, ValueError):
                continue
            if numeric == numeric and abs(numeric) != float("inf"):
                valid.append(numeric)
        return valid

    @classmethod
    def events_near_polygon(
        cls, geometry: Dict[str, Any], centroid_lat: float, centroid_lon: float, radius_km: float = 350.0
    ) -> Dict[str, Any]:
        try:
            feed = cls.fetch_eonet_events()
        except Exception as exc:
            logger.warning("NASA EONET event feed unavailable: %s", exc)
            return {
                "status": "DATA_UNAVAILABLE",
                "source": EONET_EVENTS_URL,
                "events": [],
                "error": str(exc),
            }

        nearby = []
        for event in feed["events"]:
            point = event.get("coordinates")
            if not point:
                continue
            lon, lat = point
            event = dict(event)
            event["distance_km"] = round(
                haversine_distance_km(centroid_lat, centroid_lon, lat, lon), 1
            )
            event["inside_polygon"] = polygon_contains_point(geometry, lat, lon)
            if event["inside_polygon"] or event["distance_km"] <= radius_km:
                nearby.append(event)
        return {**feed, "events": nearby, "total_events": len(nearby), "radius_km": radius_km}

    @classmethod
    def fetch_live_dashboard(cls, lat: Optional[float] = None, lon: Optional[float] = None) -> Dict[str, Any]:
        tasks = {
            "events": cls.fetch_eonet_events,
            "earthquakes": cls.fetch_live_earthquakes,
        }
        if lat is not None and lon is not None:
            tasks["weather"] = lambda: cls.fetch_weather(lat, lon)
            tasks["hydrology"] = lambda: cls.fetch_flood_data(lat, lon)

        result: Dict[str, Any] = {}
        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            futures = {key: executor.submit(task) for key, task in tasks.items()}
            for key, future in futures.items():
                try:
                    result[key] = future.result()
                except Exception as exc:
                    logger.warning("Public %s feed unavailable: %s", key, exc)
                    result[key] = {
                        "status": "DATA_UNAVAILABLE",
                        "events": [] if key in ("events", "earthquakes") else None,
                        "error": str(exc),
                    }
        result["status"] = (
            "LIVE"
            if any(value.get("status") == "LIVE" for value in result.values() if isinstance(value, dict))
            else "DATA_UNAVAILABLE"
        )
        return result