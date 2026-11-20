"""USGS earthquake GeoJSON history, scoped to a farm polygon."""
from __future__ import annotations

import logging
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.config import settings
from app.services.disaster_service import haversine_distance_km
from app.services.geo_utils import polygon_contains_point

logger = logging.getLogger(__name__)

USGS_EVENT_QUERY = "https://earthquake.usgs.gov/fdsnws/event/1/query"
USGS_HISTORICAL_WINDOW_DAYS = 365  # 1 year historical window for robust coverage


class USGSEarthquakeService:
    @classmethod
    def historical_query_url(cls) -> str:
        end_date = datetime.now(timezone.utc).date()
        start_date = end_date - timedelta(days=USGS_HISTORICAL_WINDOW_DAYS)
        query = urllib.parse.urlencode(
            {
                "format": "geojson",
                "starttime": start_date.isoformat(),
                "endtime": end_date.isoformat(),
                "minmagnitude": 2.0,  # Lowered to 2.0 to capture micro-seismic activity
                "orderby": "time",
                "limit": 1000,
            }
        )
        configured_url = settings.USGS_EARTHQUAKE_FEED_URL
        query_endpoint = (
            configured_url
            if "fdsnws/event/1/query" in configured_url
            else USGS_EVENT_QUERY
        )
        return f"{query_endpoint}?{query}"

    @classmethod
    def fetch_all_day(cls, timeout: int = 20) -> List[Dict[str, Any]]:
        """Fetch the historical catalog while preserving the legacy method name."""
        url = cls.historical_query_url()
        from app.services.public_hazard_service import PublicHazardService

        data = PublicHazardService._request_json(
            url,
            timeout=(5.0, float(timeout)),
        )
        events = []
        for feature in data.get("features") or []:
            parsed = cls.parse_feature(feature)
            if parsed:
                events.append(parsed)
        return events

    @staticmethod
    def parse_feature(feature: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not isinstance(feature, dict):
            return None
        props = feature.get("properties") or {}
        geom = feature.get("geometry") or {}
        coords = geom.get("coordinates") or []
        if len(coords) < 2:
            return None
        lon_ev, lat_ev = float(coords[0]), float(coords[1])
        depth_km = float(coords[2]) if len(coords) > 2 and coords[2] is not None else None
        mag = props.get("mag")
        mag_type = props.get("magType")
        try:
            mag = float(mag) if mag is not None else None
        except (TypeError, ValueError):
            mag = None
        time_epoch = (props.get("time") or 0) / 1000.0
        event_time = datetime.fromtimestamp(time_epoch, tz=timezone.utc) if time_epoch > 0 else None
        is_historical = (
            event_time is not None
            and event_time < datetime.now(timezone.utc) - timedelta(days=1)
        )
        dt = (
            event_time.isoformat().replace("+00:00", "Z")
            if event_time is not None
            else datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        )
        mag_val = mag if mag is not None else 0.0
        sev = "SEVERE" if mag_val >= 6.5 else ("HIGH" if mag_val >= 5.5 else ("MODERATE" if mag_val >= 4.5 else "LOW"))
        place = props.get("place") or "Unknown epicenter"
        return {
            "id": f"USGS-{props.get('code') or feature.get('id')}",
            "event_id": str(feature.get("id") or props.get("code") or "USGS-LIVE"),
            "disaster_type": "Earthquake",
            "title": f"USGS live earthquake (M {mag_val:.1f})",
            "severity": sev,
            "latitude": lat_ev,
            "longitude": lon_ev,
            "location_name": place,
            "magnitude": mag,
            "magnitude_type": mag_type,
            "local_magnitude": mag if isinstance(mag_type, str) and mag_type.lower() == "ml" else None,
            "depth_km": depth_km,
            "alert_status": "HISTORICAL_REFERENCE" if is_historical else "ACTIVE",
            "event_date": dt[:10],
            "timestamp": dt,
            "source": "USGS Earthquake Hazards Program FDSN event query",
            "source_url": props.get("url") or "https://earthquake.usgs.gov",
            "is_official": True,
            "is_historical_reference": is_historical,
            "is_demo": False,
            "affected_radius_km": round(min(250.0, max(25.0, mag_val * 25.0)), 1),
            "summary": (
                f"Live USGS detection of M {mag_val:.1f} at "
                f"{depth_km if depth_km is not None else 'unknown'} km depth near {place}."
            ),
            "recommended_actions": [
                "Inspect underground PVC irrigation pipelines for pressure drops or sheared joints.",
                "Check tubewell and borewell motors for silt/sand intrusion before powering on.",
                "Survey farm boundary retaining walls and grain storage silos for diagonal structural cracks.",
                "Report confirmed farm infrastructure losses through AgriGuard Damage Reporting.",
            ],
        }

    @classmethod
    def events_near_polygon(
        cls,
        geometry: Dict[str, Any],
        centroid_lat: float,
        centroid_lon: float,
        radius_km: Optional[float] = None,
        min_magnitude: float = 2.0,  # Lowered default min magnitude for farm proximity checks
    ) -> Dict[str, Any]:
        radius = float(radius_km if radius_km is not None else 2000.0)  # Expanded default radius to 200km
        try:
            from app.services.public_hazard_service import PublicHazardService

            catalog = PublicHazardService.fetch_live_earthquakes()["events"]
            source_status = "LIVE"
            error = None
        except Exception as exc:
            logger.info("USGS event query unavailable: %s", exc)
            catalog = []
            source_status = "UNAVAILABLE"
            error = str(exc)

        nearby: List[Dict[str, Any]] = []
        inside: List[Dict[str, Any]] = []
        for event in catalog:
            mag = event.get("magnitude")
            if mag is None or mag < min_magnitude:
                continue
            dist = haversine_distance_km(centroid_lat, centroid_lon, event["latitude"], event["longitude"])
            event = dict(event)
            event["distance_km"] = dist
            depth_km = event.get("depth_km")
            event["hypocentral_distance_km"] = (
                round((dist**2 + depth_km**2) ** 0.5, 2)
                if depth_km is not None
                else None
            )
            event["distance_reference"] = "polygon centroid"
            event["seismic_displacement"] = {
                "status": "DATA_UNAVAILABLE",
                "reason": "The USGS event feed does not provide measured ground displacement.",
            }
            event["inside_polygon"] = polygon_contains_point(geometry, event["latitude"], event["longitude"])
            if event["inside_polygon"]:
                inside.append(event)
            if dist <= radius:
                nearby.append(event)

        nearby.sort(key=lambda e: (e["distance_km"], -(e.get("magnitude") or 0)))
        high_risk = any(
            not e.get("is_historical_reference")
            and (
                (e.get("magnitude") or 0) >= 4.5
                or e.get("inside_polygon")
                or (e["distance_km"] <= 75.0 and (e.get("magnitude") or 0) >= 2.5)
            )
            for e in nearby
        )
        return {
            "status": source_status,
            "feed_url": USGS_EVENT_QUERY,
            "error": error,
            "radius_km": radius,
            "high_risk_alert": high_risk,
            "events_within_radius": nearby,
            "events_inside_polygon": inside,
            "total_feed_events": len(catalog),
        }