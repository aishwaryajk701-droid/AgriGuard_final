"""
Geospatial Utilities for AgriGuard.
Provides geodesic area calculation on the WGS84 ellipsoid and boundary-area consistency validation.
"""
import json
import logging
from typing import Optional, Tuple, Union, Dict, Any
from shapely.geometry import shape, Polygon
from pyproj import Geod

logger = logging.getLogger(__name__)

# Standard WGS84 Geodetic model
WGS84_GEOD = Geod(ellps="WGS84")

# Allowable relative discrepancy between declared field area and polygon boundary area (±25%)
MAX_RELATIVE_AREA_DISCREPANCY = 0.25
# Absolute minimum tolerance in hectares for very small fields (< 1 ha)
MIN_ABSOLUTE_AREA_TOLERANCE_HA = 0.5


def compute_polygon_area_hectares(boundary_geojson: Union[str, Dict[str, Any]]) -> Optional[float]:
    """
    Computes the geodesic surface area (in hectares) of a GeoJSON polygon on the WGS84 ellipsoid.
    1 hectare = 10,000 square meters.
    Returns None if boundary_geojson is None, empty, or invalid.
    """
    if not boundary_geojson:
        return None

    try:
        if isinstance(boundary_geojson, str):
            boundary_geojson = json.loads(boundary_geojson)

        geometry = parse_geojson_geometry(boundary_geojson)
        if geometry is None:
            return None

        poly = shape(geometry)
        if poly.geom_type not in ("Polygon", "MultiPolygon"):
            return None
        if not poly.is_valid:
            poly = poly.buffer(0)

        if poly.is_empty:
            return None

        # Calculate geodesic area on WGS84 ellipsoid
        area_m2, _ = WGS84_GEOD.geometry_area_perimeter(poly)
        area_ha = abs(area_m2) / 10000.0
        return round(area_ha, 4)
    except Exception as e:
        logger.warning(f"Failed to compute geodesic polygon area: {e}")
        return None


def validate_field_polygon_area(
    declared_ha: Optional[float],
    boundary_geojson: Union[str, Dict[str, Any]],
    max_relative_diff: float = MAX_RELATIVE_AREA_DISCREPANCY,
    min_abs_tolerance_ha: float = MIN_ABSOLUTE_AREA_TOLERANCE_HA
) -> Tuple[bool, Optional[float], Optional[str]]:
    """
    Validates consistency between a declared field area (hectares) and its boundary polygon.

    Returns:
        (is_valid, computed_polygon_area_ha, error_message)
    """
    if not boundary_geojson:
        return True, None, None

    computed_ha = compute_polygon_area_hectares(boundary_geojson)
    if computed_ha is None:
        return False, None, "Invalid or unparseable boundary GeoJSON polygon."

    if declared_ha is None or declared_ha <= 0:
        # If declared area was not specified, accept computed polygon area
        return True, computed_ha, None

    # Calculate absolute and relative discrepancy
    abs_diff = abs(computed_ha - declared_ha)
    rel_diff = abs_diff / max(declared_ha, 0.001)

    # Allow mismatch if within relative tolerance OR within absolute tolerance for small plots
    if rel_diff <= max_relative_diff or abs_diff <= min_abs_tolerance_ha:
        return True, computed_ha, None

    err_msg = (
        f"Major area mismatch detected: Declared field area is {declared_ha:.2f} ha, "
        f"but polygon boundary represents {computed_ha:.2f} ha "
        f"(discrepancy: {rel_diff * 100.0:.1f}%). "
        f"Allowed tolerance is ±{max_relative_diff * 100.0:.0f}% (or ±{min_abs_tolerance_ha:.1f} ha)."
    )
    return False, computed_ha, err_msg


def compute_geodesic_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes accurate geodesic surface distance in meters between two WGS84 coordinates.
    """
    try:
        _, _, distance_m = WGS84_GEOD.inv(lon1, lat1, lon2, lat2)
        return float(abs(distance_m))
    except Exception as e:
        logger.warning(f"Failed to compute geodesic distance: {e}")
        # Spherical fallback
        import math
        r = 6371000.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlam = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2)**2
        return float(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)))


def parse_geojson_geometry(boundary_geojson: Union[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Return a GeoJSON geometry dict (Polygon / MultiPolygon) or None."""
    if not boundary_geojson:
        return None
    try:
        geom = json.loads(boundary_geojson) if isinstance(boundary_geojson, str) else boundary_geojson
        if not isinstance(geom, dict):
            return None
        if geom.get("type") == "Feature":
            geom = geom.get("geometry") or {}
        if geom.get("type") == "FeatureCollection":
            features = geom.get("features") or []
            if not features:
                return None
            geom = features[0].get("geometry") or {}
        if geom.get("type") not in ("Polygon", "MultiPolygon"):
            return None
        return geom
    except Exception as e:
        logger.warning("Failed to parse GeoJSON geometry: %s", e)
        return None


def compute_bounding_box(boundary_geojson: Union[str, Dict[str, Any]]) -> Optional[Dict[str, float]]:
    """
    Extract WGS84 bounding box from a drawn polygon.
    Returns {west, south, east, north, min_lon, min_lat, max_lon, max_lat}.
    """
    geom = parse_geojson_geometry(boundary_geojson)
    if not geom:
        return None
    try:
        poly = shape(geom)
        if not poly.is_valid:
            poly = poly.buffer(0)
        minx, miny, maxx, maxy = poly.bounds
        return {
            "west": float(minx),
            "south": float(miny),
            "east": float(maxx),
            "north": float(maxy),
            "min_lon": float(minx),
            "min_lat": float(miny),
            "max_lon": float(maxx),
            "max_lat": float(maxy),
        }
    except Exception as e:
        logger.warning("Failed to compute bounding box: %s", e)
        return None


def compute_centroid(boundary_geojson: Union[str, Dict[str, Any]]) -> Optional[Dict[str, float]]:
    """Return polygon centroid as {lat, lon}."""
    geom = parse_geojson_geometry(boundary_geojson)
    if not geom:
        return None
    try:
        poly = shape(geom)
        if not poly.is_valid:
            poly = poly.buffer(0)
        c = poly.centroid
        return {"lat": float(c.y), "lon": float(c.x)}
    except Exception as e:
        logger.warning("Failed to compute centroid: %s", e)
        return None


def polygon_contains_point(boundary_geojson: Union[str, Dict[str, Any]], lat: float, lon: float) -> bool:
    """True if (lat, lon) lies inside the polygon (inclusive of boundary)."""
    geom = parse_geojson_geometry(boundary_geojson)
    if not geom:
        return False
    try:
        from shapely.geometry import Point
        poly = shape(geom)
        if not poly.is_valid:
            poly = poly.buffer(0)
        return bool(poly.covers(Point(float(lon), float(lat))))
    except Exception:
        return False
