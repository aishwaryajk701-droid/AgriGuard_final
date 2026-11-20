import json
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.image import Image
from app.models.analysis import FieldAnalysis
from app.models.seed import SeedAnalysis
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/history", tags=["History"])

@router.get("")
def get_unified_history(
    category: Optional[str] = Query(None, description="filter by 'all', 'satellite', 'soil', 'seed', 'field'"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve unified timeline of all user activities and analyses from the database.
    """
    history_items = []

    # 1. Field analyses (Satellite and Uploaded Soil)
    analyses_query = db.query(FieldAnalysis).filter(FieldAnalysis.user_id == current_user.id)
    if category == "satellite":
        analyses_query = analyses_query.filter(FieldAnalysis.analysis_type == "satellite")
    elif category == "soil":
        analyses_query = analyses_query.filter(FieldAnalysis.analysis_type == "upload")
    
    analyses = analyses_query.order_by(FieldAnalysis.created_at.desc()).all()
    for a in analyses:
        f = db.query(Field).filter(Field.id == a.field_id).first()
        img = db.query(Image).filter(Image.id == a.image_id).first() if a.image_id else None
        
        item_type = "satellite_analysis" if a.analysis_type == "satellite" else "soil_analysis"
        title = f"Satellite Flood & Land Scan - {f.name if f else 'Field'}" if a.analysis_type == "satellite" else f"Soil & Land Photo Analysis - {f.name if f else 'Field'}"
        
        history_items.append({
            "id": a.id,
            "record_type": item_type,
            "title": title,
            "field_id": a.field_id,
            "field_name": f.name if f else "Field",
            "location_name": f.location_name if f else "Unknown",
            "status_badge": a.analysis_status if (a.analysis_status and a.analysis_status != 'SUCCESS') else a.soil_condition_category,
            "analysis_status": a.analysis_status or "SUCCESS",
            "flood_status": a.flood_status,
            "flood_percentage": a.flood_percentage,
            "soil_moisture": a.soil_moisture,
            "soil_ph": a.soil_ph,
            "nitrogen": a.nitrogen,
            "recovery_days": "Unverified" if (a.analysis_status and a.analysis_status != 'SUCCESS') else (f"{a.recovery_days_min}-{a.recovery_days_max} days" if a.recovery_days_min else "Immediate"),
            "image_url": img.file_url if img else None,
            "created_at": a.created_at
        })

    # 2. Seed AI Analyses
    if category in [None, "all", "seed"]:
        seeds = (
            db.query(SeedAnalysis)
            .filter(SeedAnalysis.user_id == current_user.id)
            .order_by(SeedAnalysis.created_at.desc())
            .all()
        )
        for s in seeds:
            img = db.query(Image).filter(Image.id == s.image_id).first()
            history_items.append({
                "id": s.id,
                "record_type": "seed_analysis",
                "title": f"Seed AI Quality Scan - {s.seed_crop_type}",
                "field_id": None,
                "field_name": None,
                "location_name": "Optical Lab Scan",
                "status_badge": s.authenticity_status,
                "confidence_score": s.confidence_score,
                "physical_purity_score": s.physical_purity_score,
                "viability_index": s.viability_index,
                "image_url": img.file_url if img else None,
                "created_at": s.created_at
            })

    # 3. Field Registrations
    if category in [None, "all", "field"]:
        fields = (
            db.query(Field)
            .filter(Field.user_id == current_user.id)
            .order_by(Field.created_at.desc())
            .all()
        )
        for f in fields:
            history_items.append({
                "id": f.id,
                "record_type": "field_created",
                "title": f"Registered Field: {f.name}",
                "field_id": f.id,
                "field_name": f.name,
                "location_name": f.location_name,
                "status_badge": "Field Active",
                "latitude": f.latitude,
                "longitude": f.longitude,
                "area_hectares": f.area_hectares,
                "image_url": None,
                "created_at": f.created_at
            })

    # Sort all unified items by creation timestamp descending
    history_items.sort(key=lambda x: x["created_at"], reverse=True)

    return {
        "total_records": len(history_items),
        "history": history_items
    }
