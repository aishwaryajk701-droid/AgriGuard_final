"""Extract bounding box and Indian state/district context from a drawn farm polygon."""
from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Union

from app.config import settings
from app.services.geo_utils import compute_bounding_box, compute_centroid, parse_geojson_geometry

logger = logging.getLogger(__name__)

# Approximate WGS84 bounding boxes used when Nominatim is unreachable.
INDIA_STATE_BBOXES = [
    ("Andaman & Nicobar Islands", 92.20, 6.70, 94.00, 13.70),
    ("Andhra Pradesh", 76.75, 12.60, 84.80, 19.20),
    ("Arunachal Pradesh", 91.55, 26.55, 97.42, 29.45),
    ("Assam", 89.70, 24.10, 96.02, 27.98),
    ("Bihar", 83.32, 24.28, 88.30, 27.52),
    ("Chandigarh", 76.68, 30.66, 76.84, 30.80),
    ("Chhattisgarh", 80.25, 17.78, 84.40, 24.10),
    ("Dadra & Nagar Haveli and Daman & Diu", 72.80, 20.15, 73.22, 20.55),
    ("Delhi", 76.84, 28.40, 77.35, 28.88),
    ("Goa", 73.68, 14.90, 74.35, 15.80),
    ("Gujarat", 68.15, 20.10, 74.50, 24.70),
    ("Haryana", 74.45, 27.65, 77.60, 30.93),
    ("Himachal Pradesh", 75.55, 30.38, 79.05, 33.22),
    ("Jammu & Kashmir", 73.25, 32.25, 80.30, 37.10),
    ("Jharkhand", 83.32, 21.95, 87.95, 25.35),
    ("Karnataka", 74.05, 11.50, 78.60, 18.45),
    ("Kerala", 74.85, 8.18, 77.40, 12.80),
    ("Ladakh", 75.90, 32.25, 80.20, 36.10),
    ("Lakshadweep", 72.00, 8.15, 74.00, 12.50),
    ("Madhya Pradesh", 74.03, 21.07, 82.80, 26.87),
    ("Maharashtra", 72.60, 15.60, 80.90, 22.10),
    ("Manipur", 93.03, 23.83, 94.78, 25.68),
    ("Meghalaya", 89.80, 25.02, 92.80, 26.12),
    ("Mizoram", 92.15, 21.93, 93.45, 24.52),
    ("Nagaland", 93.32, 25.20, 95.25, 27.03),
    ("Odisha", 81.37, 17.78, 87.53, 22.57),
    ("Puducherry", 79.75, 11.75, 79.90, 12.05),
    ("Punjab", 73.88, 29.52, 76.90, 32.52),
    ("Rajasthan", 69.48, 23.03, 78.27, 30.20),
    ("Sikkim", 88.02, 27.08, 88.92, 28.13),
    ("Tamil Nadu", 76.23, 8.07, 80.35, 13.58),
    ("Telangana", 77.25, 15.78, 81.77, 19.92),
    ("Tripura", 91.15, 22.95, 92.33, 24.53),
    ("Uttar Pradesh", 77.05, 23.87, 84.63, 30.42),
    ("Uttarakhand", 77.57, 28.70, 81.03, 31.45),
    ("West Bengal", 85.82, 21.53, 89.88, 27.22),
]


class PolygonContextService:
    @classmethod
    def extract(cls, boundary_geojson: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        geom = parse_geojson_geometry(boundary_geojson)
        if not geom:
            raise ValueError("A closed GeoJSON Polygon is required.")

        bbox = compute_bounding_box(geom)
        centroid = compute_centroid(geom)
        if not bbox or not centroid:
            raise ValueError("Could not compute bounding box from the drawn polygon.")

        place = cls.reverse_geocode(centroid["lat"], centroid["lon"])
        return {
            "geometry": geom,
            "bbox": bbox,
            "centroid": centroid,
            "state_name": place.get("state_name"),
            "district_name": place.get("district_name"),
            "location_label": place.get("location_label"),
            "geocode_source": place.get("source"),
            "country": place.get("country") or "India",
        }

    @classmethod
    def reverse_geocode(cls, lat: float, lon: float) -> Dict[str, Optional[str]]:
        nominatim = cls._nominatim(lat, lon)
        if nominatim.get("state_name"):
            return nominatim
        fallback = cls._state_from_bbox(lat, lon)
        fallback["source"] = "india_state_bbox_fallback"
        return fallback

    @classmethod
    def _nominatim(cls, lat: float, lon: float) -> Dict[str, Optional[str]]:
        result: Dict[str, Optional[str]] = {
            "state_name": None,
            "district_name": None,
            "location_label": None,
            "country": None,
            "source": "nominatim",
        }
        try:
            query = urllib.parse.urlencode(
                {
                    "lat": f"{lat:.6f}",
                    "lon": f"{lon:.6f}",
                    "format": "jsonv2",
                    "zoom": 10,
                    "addressdetails": 1,
                }
            )
            url = f"{settings.NOMINATIM_REVERSE_URL}?{query}"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "AgriGuard/6.0 (agricultural-hazard-dashboard)"},
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            addr = payload.get("address") or {}
            state = addr.get("state") or addr.get("state_district")
            district = (
                addr.get("state_district")
                or addr.get("county")
                or addr.get("district")
                or addr.get("city_district")
            )
            result["state_name"] = state
            result["district_name"] = district
            result["country"] = addr.get("country")
            display = payload.get("display_name")
            if district and state:
                result["location_label"] = f"{district}, {state}"
            else:
                result["location_label"] = display or state
        except Exception as exc:
            logger.info("Nominatim reverse geocode unavailable: %s", exc)
        return result

    @classmethod
    def _state_from_bbox(cls, lat: float, lon: float) -> Dict[str, Optional[str]]:
        matches = [
            name
            for name, west, south, east, north in INDIA_STATE_BBOXES
            if west <= lon <= east and south <= lat <= north
        ]
        state = None
        if matches:
            # Prefer the smallest matching box (UTs / smaller states over large neighbours).
            def _area(name: str) -> float:
                for n, w, s, e, nlat in INDIA_STATE_BBOXES:
                    if n == name:
                        return abs((e - w) * (nlat - s))
                return 1e9
            state = sorted(matches, key=_area)[0]
        return {
            "state_name": state,
            "district_name": None,
            "location_label": state,
            "country": "India",
            "source": "india_state_bbox_fallback",
        }
