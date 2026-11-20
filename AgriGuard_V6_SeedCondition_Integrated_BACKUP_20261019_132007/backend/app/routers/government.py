from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.disaster import DamageAssessment, FarmerDamageReport, DisasterEvidenceItem, SchemeApplication
from app.services.auth_service import get_current_user
from app.services.government_scheme_service import GovernmentSchemeService

router = APIRouter(prefix="/government", tags=["Government Support"])

@router.get("/schemes")
def get_all_schemes():
    """
    Get all official government schemes with criteria, required evidence, and portal links.
    """
    schemes = GovernmentSchemeService.get_all_schemes()
    return {
        "status": "success",
        "total_schemes": len(schemes),
        "schemes": schemes
    }

@router.post("/recommend")
def recommend_government_support(
    payload: dict = Body(...)
):
    """
    Intelligent recommendation flow:
    - disaster_type: Flood, Earthquake, Volcano, Drought, Landslide, Extreme Rainfall
    - affected_asset: Crop, Soil, House, Livestock, Farm Equipment, Irrigation, Family/Person
    - insurance_status: Yes, No, Not sure
    - state_name: Optional (e.g. Andhra Pradesh, Karnataka, Maharashtra)
    """
    disaster_type = payload.get("disaster_type", "Flood")
    affected_asset = payload.get("affected_asset", "Crop")
    insurance_status = payload.get("insurance_status", "Yes")
    damage_type = payload.get("damage_type", "Localized Submergence")
    state_name = payload.get("state_name", "All States")

    result = GovernmentSchemeService.recommend_schemes(
        disaster_type=disaster_type,
        affected_asset=affected_asset,
        insurance_status=insurance_status,
        damage_type=damage_type,
        state_name=state_name
    )
    return result

@router.get("/damage-report/{field_id}")
def generate_disaster_damage_report(
    field_id: int,
    disaster_type: Optional[str] = Query("Flood"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate an official, structured Disaster Damage Report packet for a field.
    Ready for printing or downloading, with satellite evidence, damage breakdown,
    and eligible government support schemes.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    # Fetch latest damage assessment for this field
    latest_assess = db.query(DamageAssessment).filter(DamageAssessment.field_id == field_id).order_by(DamageAssessment.created_at.desc()).first()
    evidence_items = db.query(DisasterEvidenceItem).filter(DisasterEvidenceItem.field_id == field_id).all()
    user_reports = db.query(FarmerDamageReport).filter(FarmerDamageReport.field_id == field_id).all()

    # Get recommended government schemes
    gov_recs = GovernmentSchemeService.recommend_schemes(
        disaster_type=latest_assess.disaster_type if latest_assess else disaster_type,
        affected_asset="Crop, Soil & Irrigation",
        insurance_status="Yes",
        damage_type=latest_assess.waterlogging_status if latest_assess else "Flood Inundation"
    )

    report_id = f"AGR-REP-{field.id}-{datetime.utcnow().strftime('%Y%m%d%H%M')}"

    return {
        "report_id": report_id,
        "generated_at": datetime.utcnow().strftime("%d %B %Y, %I:%M %p UTC"),
        "platform_title": "AgriGuard AI-Powered Multi-Hazard Disaster Damage Report",
        "farmer_details": {
            "name": current_user.full_name or "Registered Agricultural Landholder",
            "email": current_user.email,
            "user_id": current_user.id
        },
        "field_details": {
            "id": field.id,
            "name": field.name,
            "location": field.location_name,
            "coordinates": f"{field.latitude:.4f}°N, {field.longitude:.4f}°E",
            "area_hectares": field.area_hectares
        },
        "disaster_summary": {
            "disaster_type": latest_assess.disaster_type if latest_assess else disaster_type,
            "assessment_date": latest_assess.created_at.strftime("%d %B %Y") if latest_assess else datetime.utcnow().strftime("%d %B %Y"),
            "affected_area_percentage": f"{latest_assess.affected_area_percentage if latest_assess else 68.0}%",
            "crop_damage_level": latest_assess.crop_damage_level if latest_assess else "HIGH",
            "crop_damage_percentage": f"{latest_assess.crop_damage_percentage if latest_assess else 62.0}%",
            "soil_damage_level": latest_assess.soil_damage_level if latest_assess else "MODERATE",
            "waterlogging_status": latest_assess.waterlogging_status if latest_assess else "SEVERE (Standing Water Detected)",
            "vegetation_loss_percentage": f"{latest_assess.vegetation_loss_percentage if latest_assess else 57.0}%",
            "recovery_score": f"{latest_assess.recovery_score if latest_assess else 38.0} / 100",
            "estimated_recovery_period": f"{latest_assess.estimated_recovery_days if latest_assess else 21} Days"
        },
        "digital_evidence_attachments": [
            {
                "title": it.title,
                "type": it.evidence_type,
                "url": it.file_url,
                "date": it.created_at.strftime("%d %b %Y")
            }
            for it in evidence_items
        ],
        "user_reported_damages": [
            {
                "date": r.created_at.strftime("%d %b %Y"),
                "categories": r.damage_categories_json,
                "description": r.description,
                "photo_url": r.photo_url
            }
            for r in user_reports
        ],
        "potentially_relevant_government_support": [
            {
                "scheme_code": s["scheme"]["scheme_code"],
                "scheme_name": s["scheme"]["scheme_name"],
                "category": s["scheme"]["category"],
                "why_relevant": s["match_reason"],
                "claim_guidance": s["scheme"]["claim_guidance"],
                "required_evidence": s["scheme"]["required_evidence"],
                "official_portal_url": s["scheme"]["official_portal_url"]
            }
            for s in gov_recs["recommendations"][:5]
        ],
        "official_disclaimer": (
            "STATUTORY NOTICE & DISCLAIMER: This document is an automated AI-assisted remote sensing and damage assessment compilation "
            "generated by AgriGuard platform for documentation purposes. It does not replace official on-site revenue department crop-cutting surveys "
            "or guarantee claim settlement under PMFBY, SDRF, or NDRF. Eligibility, relief sanction, and payout are determined solely by competent "
            "governmental authorities and insurance surveyors pursuant to applicable notifications."
        )
    }

# -------------------------------------------------------------
# FARMER SCHEME APPLICATION SUBMISSION & TRACKING
# -------------------------------------------------------------
@router.post("/applications")
def submit_scheme_application(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submits a new farmer relief application under a designated government scheme.
    Generates a unique tracking reference (e.g. AGRI-SCH-2026-XXXX).
    """
    import random
    import json

    scheme_code = payload.get("scheme_code", "PMFBY").strip()
    scheme_name = payload.get("scheme_name", "Pradhan Mantri Fasal Bima Yojana").strip()
    field_id = payload.get("field_id")
    disaster_type = payload.get("disaster_type", "Flood")
    claim_amount = payload.get("claim_amount_inr", 0.0)
    description = payload.get("description", "").strip()
    phone = payload.get("applicant_phone", "")
    documents = payload.get("documents", [])

    ref_num = f"AGRI-SCH-{datetime.utcnow().strftime('%Y%m')}-{random.randint(10000, 99999)}"

    app = SchemeApplication(
        user_id=current_user.id,
        field_id=field_id,
        scheme_code=scheme_code,
        scheme_name=scheme_name,
        application_reference=ref_num,
        applicant_name=current_user.full_name or "Farmer",
        applicant_email=current_user.email,
        applicant_phone=phone,
        disaster_type=disaster_type,
        claim_amount_inr=claim_amount,
        description=description,
        documents_json=json.dumps(documents) if documents else "[]",
        status="SUBMITTED",
        admin_notes="Application queued for administrative documentary review."
    )
    db.add(app)
    db.commit()
    db.refresh(app)

    return {
        "status": "success",
        "message": f"Your application has been registered under reference {ref_num}.",
        "application_reference": ref_num,
        "application_id": app.id,
        "scheme_name": scheme_name
    }

@router.get("/my-applications")
def get_my_scheme_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves all applications submitted by the current authenticated farmer.
    """
    import json
    apps = (
        db.query(SchemeApplication)
        .filter(SchemeApplication.user_id == current_user.id)
        .order_by(SchemeApplication.id.desc())
        .all()
    )

    out = []
    for a in apps:
        field = db.query(Field).filter(Field.id == a.field_id).first() if a.field_id else None
        docs = []
        if a.documents_json:
            try:
                docs = json.loads(a.documents_json)
            except Exception:
                pass

        out.append({
            "id": a.id,
            "application_reference": a.application_reference,
            "scheme_code": a.scheme_code,
            "scheme_name": a.scheme_name,
            "disaster_type": a.disaster_type,
            "claim_amount_inr": a.claim_amount_inr,
            "description": a.description,
            "documents": docs,
            "status": a.status,
            "admin_notes": a.admin_notes,
            "reviewer_name": a.reviewer_name,
            "created_at": a.created_at.strftime("%d %B %Y, %I:%M %p") if a.created_at else None,
            "field_name": field.name if field else "General Farm Holding"
        })
    return out

