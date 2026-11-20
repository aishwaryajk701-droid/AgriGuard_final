import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.geo_utils import compute_polygon_area_hectares
from app.services.hazard_anomaly_service import HazardAnomalyService

router = APIRouter(prefix="/hazards", tags=["Hazard Anomaly Detection"])
logger = logging.getLogger(__name__)


class HazardAnalyzeRequest(BaseModel):
    geometry: Dict[str, Any] = Field(..., description="GeoJSON Polygon or Feature")
    bbox: Dict[str, Any] | None = None


@router.post("/analyze-polygon")
def analyze_polygon_hazards(req: HazardAnalyzeRequest):
    """Analyze polygon hazards or report unavailable statuses on upstream failure."""
    polygon_area_ha = compute_polygon_area_hectares(req.geometry)
    if not polygon_area_ha or polygon_area_ha <= 0:
        raise HTTPException(
            status_code=400,
            detail="A valid GeoJSON Polygon or Feature is required.",
        )

    try:
        return HazardAnomalyService.analyze_polygon(geometry=req.geometry, bbox=req.bbox)
    except Exception:
        logger.exception("Polygon hazard analysis failed; returning unavailable statuses")
        unavailable = "DATA_UNAVAILABLE"
        return {
            "status": unavailable,
            "hazards": {
                name: {"status": unavailable, "triggered": None}
                for name in (
                    "earthquake",
                    "flood",
                    "landslide",
                    "volcano",
                    "heavy_rain",
                    "drought",
                )
            },
            "peak_date": None,
            "images": {"before": None, "during": None, "after": None},
            "before_image_url": None,
            "during_image_url": None,
            "after_image_url": None,
            "message": "Hazard analysis is temporarily unavailable; no risk scores were generated.",
        }
