from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.sentinel_service import fetch_sentinel_image_bytes

router = APIRouter()

class SatelliteImageRequest(BaseModel):
    polygon: dict
    band_type: str = "true_color"

@router.post("/api/satellite/fetch-image")
async def fetch_satellite_image(req: SatelliteImageRequest):
    try:
        image_url = fetch_sentinel_image_bytes(req.polygon, req.band_type)
        return {"success": True, "image_url": image_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))