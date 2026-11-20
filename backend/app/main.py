import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
import requests
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
import app.models  # Ensure all models are registered with Base

# Create all database tables
Base.metadata.create_all(bind=engine)

# Safe SQLite schema sync to ensure nullable/new columns exist on existing DBs
def _sync_sqlite_columns():
    try:
        from sqlalchemy import inspect, text
        insp = inspect(engine)
        tables = insp.get_table_names()
        with engine.connect() as conn:
            if "field_analyses" in tables:
                cols = [c["name"] for c in insp.get_columns("field_analyses")]
                new_cols = [
                    ("analysis_status", "VARCHAR(50) DEFAULT 'SUCCESS'"),
                    ("pixels_processed", "INTEGER DEFAULT 0"),
                    ("valid_analyzed_area_hectares", "FLOAT NULL"),
                    ("inundated_area_hectares", "FLOAT NULL"),
                    ("limitations", "TEXT NULL"),
                    ("analysis_payload", "TEXT NULL")
                ]
                for cname, ctype in new_cols:
                    if cname not in cols:
                        conn.execute(text(f"ALTER TABLE field_analyses ADD COLUMN {cname} {ctype}"))
                        conn.commit()
            if "disaster_events" in tables:
                cols = [c["name"] for c in insp.get_columns("disaster_events")]
                new_cols = [
                    ("source_url", "VARCHAR(255) NULL"),
                    ("event_id", "VARCHAR(100) NULL"),
                    ("event_date", "VARCHAR(50) NULL"),
                    ("is_historical_reference", "BOOLEAN DEFAULT 0")
                ]
                for cname, ctype in new_cols:
                    if cname not in cols:
                        conn.execute(text(f"ALTER TABLE disaster_events ADD COLUMN {cname} {ctype}"))
                        conn.commit()
    except Exception:
        pass

_sync_sqlite_columns()

# Ensure upload directory exists
upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
for sub in ["soil", "seeds", "satellite", "fields"]:
    (upload_path / sub).mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AgriGuard Production API: Agricultural Flood, Soil, Crop, and Seed Intelligence"
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving for stored images
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include Routers
from app.routers import (
    auth,
    fields,
    satellite,
    soil_analysis,
    crop_engine,
    seed_ai,
    history,
    dashboard,
    images,
    disaster,
    government,
    admin,
    live_hazard,
    hazard_anomaly,
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(fields.router, prefix=settings.API_V1_STR)
app.include_router(satellite.router, prefix=settings.API_V1_STR)
app.include_router(soil_analysis.router, prefix=settings.API_V1_STR)
app.include_router(crop_engine.router, prefix=settings.API_V1_STR)
app.include_router(seed_ai.router, prefix=f"{settings.API_V1_STR}/seeds", tags=["Seed AI"])
app.include_router(history.router, prefix=settings.API_V1_STR)
app.include_router(dashboard.router, prefix=settings.API_V1_STR)
app.include_router(images.router, prefix=settings.API_V1_STR)
app.include_router(disaster.router, prefix=settings.API_V1_STR)
app.include_router(government.router, prefix=settings.API_V1_STR)
app.include_router(live_hazard.router, prefix=settings.API_V1_STR)
app.include_router(hazard_anomaly.router, prefix=settings.API_V1_STR)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": "connected",
        "satellite_service": "copernicus_sentinel_stac_ready",
        "live_hazard_feeds": "NASA EONET, USGS, Open-Meteo",
        "live_dashboard": "streamlit_folium",
        "soil_service": "isric_soilgrids_ready",
        "seed_cv_service": "opencv_ready"
    }

# ==========================================
# SENTINEL HUB LIVE IMAGE FETCHER ENDPOINT
# ==========================================
import hashlib
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

class SatelliteImageRequest(BaseModel):
    polygon: dict
    band_type: str = "true_color"
    req_id: Optional[str] = None  # Optional request ID

from PIL import Image
import io

@app.post("/api/satellite/fetch-image")
async def fetch_satellite_image(req: SatelliteImageRequest):
    upload_dir = Path(settings.UPLOAD_DIR) / "satellite"
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    if req.req_id:
        identifier = req.req_id
    else:
        poly_str = json.dumps(req.polygon, sort_keys=True)
        identifier = hashlib.md5(poly_str.encode()).hexdigest()[:8]
    
    # --- YAHAN CHANGE: .png ki jagah .webp kar diya ---
    filename = f"sentinel_{req.band_type}_{identifier}.webp"
    file_path = upload_dir / filename
    
    if file_path.exists():
        return {"success": True, "image_url": f"/uploads/satellite/{filename}"}

    client_id = settings.SENTINEL_HUB_CLIENT_ID
    client_secret = settings.SENTINEL_HUB_CLIENT_SECRET
    
    if not client_id or not client_secret:
        raise HTTPException(status_code=500, detail="Sentinel Hub credentials not found in .env")
    
    token_res = requests.post(
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
        data={"client_id": client_id, "client_secret": client_secret, "grant_type": "client_credentials"}
    )
    
    if token_res.status_code != 200:
        raise HTTPException(status_code=500, detail="Sentinel Hub Authentication failed")
        
    token = token_res.json().get("access_token")
    
    evalscripts = {
        "true_color": """//VERSION=3
            function setup() { return { input: ["B04", "B03", "B02"], output: { bands: 3 } }; }
            function evaluatePixel(sample) { return [2.5 * sample.B04, 2.5 * sample.B03, 2.5 * sample.B02]; }""",
        "ndvi": """//VERSION=3
            function setup() { return { input: ["B04", "B08"], output: { bands: 3 } }; }
            function evaluatePixel(sample) {
                let ndvi = (sample.B08 - sample.B04) / (sample.B08 + sample.B04);
                return ndvi < 0.2 ? [1.0, 0.2, 0.2] : ndvi < 0.5 ? [1.0, 0.9, 0.2] : [0.1, 0.7, 0.2];
            }""",
        "ndwi": """//VERSION=3
            function setup() { return { input: ["B03", "B08"], output: { bands: 3 } }; }
            function evaluatePixel(sample) {
                let ndwi = (sample.B03 - sample.B08) / (sample.B03 + sample.B08);
                return ndwi > 0 ? [0.1, 0.3, 0.9] : [0.9, 0.9, 0.9];
            }""",
        "sar": """//VERSION=3
            function setup() { return { input: ["VV", "VH"], output: { bands: 3 } }; }
            function evaluatePixel(sample) {
                return [3.5 * sample.VV, 3.5 * sample.VH, 3.5 * sample.VV];
            }"""
    }
    
    script = evalscripts.get(req.band_type, evalscripts["true_color"])
    
    # SAR ke liye Sentinel-1 aur baaki ke liye Sentinel-2 set karna
    data_source_type = "sentinel-1-grd" if req.band_type == "sar" else "sentinel-2-l2a"
    data_filter = {} if req.band_type == "sar" else {"maxCloudCoverage": 30}

    payload = {
        "input": {
            "bounds": {"geometry": req.polygon},
            "data": [{"type": data_source_type, "dataFilter": data_filter}]
        },
        "output": {
            "width": 512,
            "height": 512,
            "responses": [{"identifier": "default", "format": {"type": "image/png"}}]
        },
        "evalscript": script
    }
    
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    img_res = requests.post("https://sh.dataspace.copernicus.eu/api/v1/process", json=payload, headers=headers)
    
    if img_res.status_code == 200:
        # --- YAHAN CHANGE: PIL se automatic Lossless WebP conversion ---
        image = Image.open(io.BytesIO(img_res.content))
        image.save(file_path, "WEBP", lossless=True)
        
        return {"success": True, "image_url": f"/uploads/satellite/{filename}"}
        
    raise HTTPException(status_code=img_res.status_code, detail=f"Sentinel Hub Process API error: {img_res.text}")
@app.get("/api/satellite/test-connection")
def test_sentinel_connection():
    client_id = settings.SENTINEL_HUB_CLIENT_ID
    client_secret = settings.SENTINEL_HUB_CLIENT_SECRET
    
    if not client_id or not client_secret:
        return {"success": False, "message": "❌ Sentinel Hub Client ID or Secret missing in .env file!"}
        
    try:
        token_res = requests.post(
            "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "client_credentials"
            }
        )
        if token_res.status_code == 200:
            return {
                "success": True, 
                "message": "✅ Success! Connected to Sentinel Hub successfully. Token generated!"
            }
        else:
            return {
                "success": False, 
                "status_code": token_res.status_code, 
                "error": token_res.text
            }
    except Exception as e:
        return {"success": False, "error": str(e)}
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
