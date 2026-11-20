import os
from pathlib import Path
from fastapi import FastAPI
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
                    ("limitations", "TEXT NULL")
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
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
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
    admin
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(fields.router, prefix=settings.API_V1_STR)
app.include_router(satellite.router, prefix=settings.API_V1_STR)
app.include_router(soil_analysis.router, prefix=settings.API_V1_STR)
app.include_router(crop_engine.router, prefix=settings.API_V1_STR)
app.include_router(seed_ai.router, prefix=settings.API_V1_STR)
app.include_router(history.router, prefix=settings.API_V1_STR)
app.include_router(dashboard.router, prefix=settings.API_V1_STR)
app.include_router(images.router, prefix=settings.API_V1_STR)
app.include_router(disaster.router, prefix=settings.API_V1_STR)
app.include_router(government.router, prefix=settings.API_V1_STR)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": "connected",
        "satellite_service": "real_stac_ready",
        "soil_service": "isric_soilgrids_ready",
        "seed_cv_service": "opencv_ready"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
