import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from app.services.geo_utils import compute_polygon_area_hectares
from app.services.live_hazard_service import LiveHazardService
from app.services.public_hazard_service import PublicHazardService

router = APIRouter(prefix="/live", tags=["Live Geospatial Hazard Pipeline"])
logger = logging.getLogger(__name__)


class PolygonAnalyzeRequest(BaseModel):
    geometry: Dict[str, Any] = Field(..., description="GeoJSON Polygon or Feature")
    include_aerosol: bool = False
    earthquake_radius_km: Optional[float] = Field(default=None, ge=10, le=2000)


@router.get("/earthquakes")
def live_usgs_earthquakes(
    min_magnitude: float = Query(4.0, ge=4.0, le=10.0),
    limit: int = Query(10, ge=1, le=10),
):
    """Fetch recent global M4+ earthquake events from the public USGS feed."""
    try:
        feed = PublicHazardService.fetch_live_earthquakes()
        events = [event for event in feed["events"] if (event.get("magnitude") or 0) >= min_magnitude]
    except Exception as exc:
        logger.warning("USGS live earthquake feed unavailable: %s", exc)
        return {
            "status": "DATA_UNAVAILABLE",
            "source": "https://earthquake.usgs.gov/fdsnws/event/1/query",
            "total_events": 0,
            "events": [],
            "error": str(exc),
        }
    events.sort(key=lambda e: e.get("magnitude") or 0, reverse=True)
    return {
        "status": feed["status"],
        "source": feed["source"],
        "total_events": len(events[:limit]),
        "events": events[:limit],
    }


@router.get("/events")
def live_natural_events():
    """Return currently open NASA EONET flood, landslide, volcano, and storm events."""
    try:
        return PublicHazardService.fetch_eonet_events()
    except Exception as exc:
        logger.warning("NASA EONET event feed unavailable: %s", exc)
        return {
            "status": "DATA_UNAVAILABLE",
            "source": "https://eonet.gsfc.nasa.gov/api/v3/events?status=open",
            "total_events": 0,
            "events": [],
            "error": str(exc),
        }


@router.get("/hazards")
def live_hazard_dashboard(
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
):
    """Fetch live public event, earthquake, weather, and hydrology feeds concurrently."""
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both latitude and longitude.")
    return PublicHazardService.fetch_live_dashboard(lat=lat, lon=lon)


@router.post("/analyze-polygon")
def analyze_drawn_polygon(req: PolygonAnalyzeRequest):
    """
    Analyze polygon-local weather and earthquake hazards first, then retrieve
    satellite observations and match location-aware relief schemes. If an
    upstream analysis fails, return explicitly unavailable telemetry as JSON.
    """
    polygon_area_ha = compute_polygon_area_hectares(req.geometry)
    if not polygon_area_ha or polygon_area_ha <= 0:
        raise HTTPException(
            status_code=400,
            detail="A valid GeoJSON Polygon or Feature is required.",
        )

    try:
        return LiveHazardService.analyze_drawn_polygon(
            geometry=req.geometry,
            include_aerosol=req.include_aerosol,
            earthquake_radius_km=req.earthquake_radius_km,
        )
    except Exception:
        logger.exception("Live polygon analysis failed; returning unavailable telemetry")
        unavailable = "DATA_UNAVAILABLE"
        unavailable_message = (
            "Live analysis could not be completed. No estimated or synthetic metrics are shown."
        )
        return {
            "status": unavailable,
            "location": {"geometry": req.geometry},
            "soil_context": {"status": unavailable, "message": unavailable_message},
            "satellite": {
                "status": unavailable,
                "analysis_status": unavailable,
                "satellite_data_available": False,
                "imagery_retrieved": False,
                "satellite_image_url": None,
                "message": unavailable_message,
            },
            "before_image_url": None,
            "after_image_url": None,
            "historical_peak_image_url": None,
            "historical_disaster_peak_image_url": None,
            "current_condition_image_url": None,
            "imagery_comparison": {"status": unavailable},
            "telemetry": {
                "flood": {
                    "status": unavailable,
                    "ndwi_mean": None,
                    "sar_vv_db_mean": None,
                    "flood_percentage": None,
                    "soil_moisture": None,
                },
                "soil": {"status": unavailable, "metrics": None},
                "weather": {"status": unavailable, "metrics": None},
                "landslide": {"status": unavailable, "message": unavailable_message},
            },
            "earthquakes": {"status": unavailable, "events_within_radius": []},
            "anomaly_triggers": {
                "flood": {"triggered": None, "status": unavailable},
                "earthquake": {"triggered": None, "status": unavailable},
                "heavy_rain_forecast": {"triggered": None, "status": unavailable},
                "heavy_rain_polygon": {"triggered": None, "status": unavailable},
                "drought": {"triggered": None, "status": unavailable},
                "landslide": {"triggered": None, "status": unavailable},
                "volcano": {"triggered": None, "status": unavailable},
            },
            "schemes": {"status": unavailable, "recommended_schemes": []},
            "map_overlays": {"images": {}},
            "message": unavailable_message,
        }


@router.post("/seed-analyze")
async def live_seed_analyze(
    seed_crop_type: str = Form("Wheat"),
    file: UploadFile = File(...),
):
    """Dashboard seed scan using MobileNetV3 + albumentations field-lighting pipeline."""
    import os
    import tempfile

    from app.services.seed_condition_service import SeedConditionService

    suffix = os.path.splitext(file.filename or "seed.jpg")[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        payload = await file.read()
        tmp.write(payload)
        path = tmp.name
    try:
        result = SeedConditionService.predict_image(path, seed_crop_type=seed_crop_type)
        return {"status": "success", "crop": seed_crop_type, "assessment": result}
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
