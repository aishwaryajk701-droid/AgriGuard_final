import os
import json
import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.analysis import FieldAnalysis
from app.models.disaster import (
    DisasterEvent,
    FieldRisk,
    DamageAssessment,
    FarmerDamageReport,
    DisasterEvidenceItem
)
from app.services.auth_service import get_current_user, get_optional_current_user
from app.services.disaster_service import DisasterService
from app.config import settings

router = APIRouter(prefix="/disasters", tags=["Disaster Management"])

@router.get("")
def list_disasters(
    field_id: Optional[int] = Query(None, description="Field ID for distance calculation"),
    disaster_type: Optional[str] = Query(None, description="Filter by disaster type (Flood, Earthquake, Volcano, Extreme Rainfall, Landslide, Drought)"),
    severity: Optional[str] = Query(None, description="Filter by severity (LOW, MODERATE, HIGH, SEVERE)"),
    state_name: Optional[str] = Query(None, description="Filter by Indian state or region name"),
    alert_status: Optional[str] = Query(None, description="Filter by alert status (ACTIVE, WATCH, ADVISORY, HISTORICAL_BASELINE)"),
    limit: Optional[int] = Query(None, description="Maximum number of events to return"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    Get all active and reference disaster alerts with multi-criteria filtering.
    Filters: disaster_type, severity, state_name, alert_status, limit.
    If field_id provided, calculates exact distance from user's farm field.
    """
    field_lat = None
    field_lon = None
    if current_user and field_id:
        field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
        if field:
            field_lat = field.latitude
            field_lon = field.longitude

    # Default to user's first field if available
    if field_lat is None and current_user:
        first_field = db.query(Field).filter(Field.user_id == current_user.id).first()
        if first_field:
            field_lat = first_field.latitude
            field_lon = first_field.longitude

    events = DisasterService.get_all_disasters(
        user_lat=field_lat,
        user_lon=field_lon,
        db=db,
        disaster_type=disaster_type,
        severity=severity,
        state_name=state_name,
        alert_status=alert_status,
        limit=limit
    )
    return {
        "status": "success",
        "reference_location": {"lat": field_lat, "lon": field_lon} if field_lat else None,
        "filters_applied": {
            "disaster_type": disaster_type,
            "severity": severity,
            "state_name": state_name,
            "alert_status": alert_status,
            "limit": limit
        },
        "total_events": len(events),
        "events": events
    }

@router.get("/fields/{field_id}/risk")
def get_field_risk(
    field_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get multi-hazard risk profile and recovery score for a specific field.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    risk_eval = DisasterService.evaluate_field_risk(field.latitude, field.longitude)

    # Persist or update in database
    existing_risk = db.query(FieldRisk).filter(FieldRisk.field_id == field_id).first()
    if not existing_risk:
        existing_risk = FieldRisk(
            field_id=field_id,
            flood_risk_score=risk_eval["flood_risk_score"],
            earthquake_exposure_score=risk_eval["earthquake_exposure_score"],
            volcanic_exposure_score=risk_eval["volcanic_exposure_score"],
            extreme_rainfall_score=risk_eval["extreme_rainfall_score"],
            drought_risk_score=risk_eval["drought_risk_score"],
            overall_risk_category=risk_eval["overall_risk_category"],
            recovery_score=risk_eval["recovery_score"],
            last_updated=datetime.utcnow()
        )
        db.add(existing_risk)
    else:
        existing_risk.flood_risk_score = risk_eval["flood_risk_score"]
        existing_risk.earthquake_exposure_score = risk_eval["earthquake_exposure_score"]
        existing_risk.volcanic_exposure_score = risk_eval["volcanic_exposure_score"]
        existing_risk.extreme_rainfall_score = risk_eval["extreme_rainfall_score"]
        existing_risk.drought_risk_score = risk_eval["drought_risk_score"]
        existing_risk.overall_risk_category = risk_eval["overall_risk_category"]
        existing_risk.recovery_score = risk_eval["recovery_score"]
        existing_risk.last_updated = datetime.utcnow()
    db.commit()

    return {
        "field_id": field.id,
        "field_name": field.name,
        "location_name": field.location_name,
        "latitude": field.latitude,
        "longitude": field.longitude,
        "risk_profile": risk_eval
    }

@router.post("/fields/{field_id}/analyze")
def run_disaster_analysis(
    field_id: int,
    disaster_type: str = Query("Flood"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Trigger end-to-end multi-hazard disaster assessment for a selected field.
    Returns damage assessment, recovery score breakdown, and 4-phase recovery plan.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    assessment = DisasterService.generate_disaster_impact_assessment(
        field_id=field.id,
        field_name=field.name,
        field_lat=field.latitude,
        field_lon=field.longitude,
        disaster_type=disaster_type
    )

    # Save to database
    db_assessment = DamageAssessment(
        field_id=field.id,
        disaster_type=disaster_type,
        affected_area_percentage=assessment["affected_area_percentage"],
        crop_damage_level=assessment["crop_damage_level"],
        crop_damage_percentage=assessment["crop_damage_percentage"],
        soil_damage_level=assessment["soil_damage_level"],
        waterlogging_status=assessment["waterlogging_status"],
        vegetation_loss_percentage=assessment["vegetation_loss_percentage"],
        infrastructure_damage_json=json.dumps(assessment["infrastructure_damage"]),
        recovery_score=assessment["recovery_score_breakdown"]["overall_score"],
        estimated_recovery_days=assessment["estimated_recovery_days"],
        recovery_plan_json=json.dumps(assessment["recovery_plan"]),
        is_demo_data=False,
        created_at=datetime.utcnow()
    )
    db.add(db_assessment)
    db.commit()
    db.refresh(db_assessment)

    assessment["assessment_id"] = db_assessment.id

    # Enrich assessment with parcel-level satellite observations if available
    latest_sat = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.field_id == field.id, FieldAnalysis.analysis_type == 'satellite')
        .order_by(FieldAnalysis.created_at.desc())
        .first()
    )
    if latest_sat:
        assessment['flood_percentage'] = latest_sat.flood_percentage
        assessment['flood_status'] = latest_sat.flood_status
        assessment['satellite_data_available'] = latest_sat.flood_percentage is not None
        assessment['imagery_retrieved'] = latest_sat.flood_percentage is not None
        assessment['valid_analyzed_area_hectares'] = latest_sat.valid_analyzed_area_hectares
        assessment['analysis_status'] = latest_sat.analysis_status
        if latest_sat.satellite_metadata_json:
            try:
                assessment['satellite_metadata'] = json.loads(latest_sat.satellite_metadata_json)
            except Exception:
                pass
        if latest_sat.before_flood_comparison_json:
            try:
                assessment['before_flood_comparison'] = json.loads(latest_sat.before_flood_comparison_json)
            except Exception:
                pass
    else:
        assessment['analysis_status'] = 'MISSING_ANALYSIS'
        assessment['flood_status'] = 'Pending Observation'
        assessment['flood_percentage'] = None

    return assessment

@router.post("/simulate")
def run_demo_simulation(
    scenario: str = Query("flood", regex="^(flood|earthquake|volcano)$"),
    field_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    One-click demonstration scenario (Flood, Earthquake, or Volcano).
    Clearly labeled with DEMO / SIMULATION DATA markers.
    """
    scenario_key = scenario.lower()
    sim_data = DisasterService.DEMO_SCENARIOS.get(scenario_key)
    if not sim_data:
        raise HTTPException(status_code=400, detail="Invalid scenario")

    field = None
    if current_user and field_id:
        field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field and current_user:
        field = db.query(Field).filter(Field.user_id == current_user.id).first()

    field_name = field.name if field else "Demonstration Plot A"
    f_id = field.id if field else 999

    metrics = sim_data["metrics"]

    # 4-Phase Recovery plan adapted to scenario
    plan = [
        {
            "phase": 1,
            "title": f"Phase 1 – Immediate {sim_data['disaster_type']} Safety (Day 1 - 3)",
            "actions": sim_data["recommended_actions"]
        },
        {
            "phase": 2,
            "title": "Phase 2 – Soil & Infrastructure Remediation (Day 4 - 10)",
            "actions": [
                "Execute composite soil testing with AgriGuard Soil Analysis module.",
                "Inspect underground and surface farm infrastructure for fractures or blockages.",
                "Apply corrective amendments according to Soil Health Card guidelines."
            ]
        },
        {
            "phase": 3,
            "title": "Phase 3 – Resowing & Crop Selection (Day 11 - 18)",
            "actions": [
                "Select resilient, certified replacement seed lots.",
                "Verify seed purity and germination rate using AgriGuard Seed AI.",
                "Avail KCC disaster loan restructuring and PMFBY insurance assistance."
            ]
        },
        {
            "phase": 4,
            "title": "Phase 4 – Satellite Recovery Auditing (Day 19 - 30)",
            "actions": [
                "Track vegetative vigor with Sentinel-2 L2A STAC multispectral change detection.",
                "File final damage verification packet from AgriGuard Evidence Locker with District Relief Officer."
            ]
        }
    ]

    return {
        "status": "DEMO_SIMULATION_ACTIVE",
        "is_demo_data": True,
        "simulation_label": "DEMO / SIMULATED DATA (For Presentation & Verification)",
        "scenario": scenario_key,
        "disaster_type": sim_data["disaster_type"],
        "title": sim_data["title"],
        "severity": sim_data["severity"],
        "location_name": sim_data["location_name"],
        "summary": sim_data["summary"],
        "field_id": f_id,
        "field_name": field_name,
        "assessment_timestamp": datetime.utcnow().isoformat(),
        "affected_area_percentage": metrics["affected_area_percentage"],
        "crop_damage_level": metrics["crop_damage_level"],
        "crop_damage_percentage": metrics["crop_damage_percentage"],
        "soil_damage_level": metrics["soil_damage_level"],
        "waterlogging_status": metrics["waterlogging_status"],
        "vegetation_loss_percentage": metrics["vegetation_loss_percentage"],
        "recovery_score_breakdown": {
            "overall_score": metrics["recovery_score"],
            "status_label": "CRITICAL" if metrics["recovery_score"] < 40 else ("POOR" if metrics["recovery_score"] < 55 else "MODERATE"),
            "crop_health_pct": round(100.0 - metrics["crop_damage_percentage"], 1),
            "soil_health_pct": 52.0 if "MODERATE" in metrics["soil_damage_level"] else 40.0,
            "waterlogging_stress_pct": 68.0 if "SEVERE" in metrics["waterlogging_status"] else 10.0,
            "vegetation_integrity_pct": round(100.0 - metrics["vegetation_loss_percentage"], 1)
        },
        "estimated_recovery_days": metrics["estimated_recovery_days"],
        "infrastructure_damage": metrics["infrastructure_damage"],
        "recovery_plan": plan,
        "disclaimer": "SIMULATION NOTICE: This is high-fidelity demo data created for project demonstration and testing. Never treat simulated information as an official emergency bulletin."
    }

@router.post("/report-damage")
async def report_farm_damage(
    field_id: int = Form(...),
    disaster_type: str = Form(...),
    damage_categories: str = Form(...), # JSON string or comma-separated
    description: str = Form(...),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Allow a farmer to submit on-ground disaster damage observations with optional photo.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    photo_url = None
    if photo:
        upload_dir = os.path.join(settings.UPLOAD_DIR, "fields")
        os.makedirs(upload_dir, exist_ok=True)
        ext = os.path.splitext(photo.filename)[1] or ".jpg"
        filename = f"damage_{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(upload_dir, filename)
        content = await photo.read()
        with open(filepath, "wb") as f:
            f.write(content)
        photo_url = f"/uploads/fields/{filename}"

    # Parse damage categories
    try:
        categories_list = json.loads(damage_categories)
    except:
        categories_list = [c.strip() for c in damage_categories.split(",") if c.strip()]

    
    import json
    import datetime
    
    app_ref = f"APP-{uuid.uuid4().hex[:8].upper()}"
    initial_audit = [{
        "action": "SUBMITTED",
        "actor": "farmer",
        "actor_id": current_user.id,
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "notes": "Application created."
    }]
    
    report = FarmerDamageReport(
        user_id=current_user.id,
        field_id=field_id,
        application_reference=app_ref,
        disaster_type=disaster_type,
        damage_categories_json=json.dumps(categories_list),
        description=description,
        photo_url=photo_url,
        status="PENDING",
        audit_history_json=json.dumps(initial_audit)
    )
    db.add(report)
    db.commit()
    db.refresh(report)


    return {
        "status": "success",
        "message": "Farm damage report submitted and archived in Evidence Locker.",
        "report_id": report.id,
        "photo_url": photo_url
    }

@router.get("/timeline/{field_id}")
def get_field_timeline(
    field_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve chronological field disaster & condition timeline.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    # Combine assessments and field creation
    assessments = db.query(DamageAssessment).filter(DamageAssessment.field_id == field_id).order_by(DamageAssessment.created_at.desc()).all()
    user_reports = db.query(FarmerDamageReport).filter(FarmerDamageReport.field_id == field_id).order_by(FarmerDamageReport.created_at.desc()).all()

    timeline = []
    for a in assessments:
        timeline.append({
            "id": f"assess_{a.id}",
            "date": a.created_at.strftime("%d %b %Y"),
            "timestamp": a.created_at.isoformat(),
            "status_color": "rose" if a.recovery_score < 50 else ("amber" if a.recovery_score < 75 else "emerald"),
            "event_title": f"{a.disaster_type} Impact Assessment",
            "badge": f"{a.affected_area_percentage}% Area Affected",
            "description": f"Recovery Score {a.recovery_score}/100. Crop damage: {a.crop_damage_level}. Soil damage: {a.soil_damage_level}."
        })

    for r in user_reports:
        timeline.append({
            "id": f"report_{r.id}",
            "date": r.created_at.strftime("%d %b %Y"),
            "timestamp": r.created_at.isoformat(),
            "status_color": "amber",
            "event_title": f"Farmer Damage Observation: {r.disaster_type}",
            "badge": "Ground Report",
            "description": r.description[:120] + ("..." if len(r.description) > 120 else "")
        })

    # If timeline is empty, add realistic default baseline progression
    if not timeline:
        now = datetime.utcnow()
        timeline = [
            {
                "id": "base_1",
                "date": (now - timedelta(days=14)).strftime("%d %b %Y"),
                "timestamp": (now - timedelta(days=14)).isoformat(),
                "status_color": "emerald",
                "event_title": "Normal Agricultural Conditions",
                "badge": "Healthy Baseline",
                "description": "Vegetative canopy index normal (NDVI 0.68). No environmental hazard active."
            },
            {
                "id": "base_2",
                "date": (now - timedelta(days=9)).strftime("%d %b %Y"),
                "timestamp": (now - timedelta(days=9)).isoformat(),
                "status_color": "amber",
                "event_title": "Heavy Rainfall & Runoff Watch",
                "badge": "Pre-Monsoon Alert",
                "description": "Precipitation exceedance detected (82mm/24h). Soil saturation reached 85%."
            },
            {
                "id": "base_3",
                "date": (now - timedelta(days=5)).strftime("%d %b %Y"),
                "timestamp": (now - timedelta(days=5)).isoformat(),
                "status_color": "rose",
                "event_title": "Disaster Inundation Detected",
                "badge": "Active Impact",
                "description": "Surface flood runoff inundated low-lying parcels. Emergency advisory generated."
            },
            {
                "id": "base_4",
                "date": (now - timedelta(days=1)).strftime("%d %b %Y"),
                "timestamp": (now - timedelta(days=1)).isoformat(),
                "status_color": "amber",
                "event_title": "Water Receding & Drainage Active",
                "badge": "Recovery Stage 2",
                "description": "Standing water receding. Soil moisture at 34%. Ready for soil pH and nutrient assessment."
            }
        ]

    return {
        "field_id": field_id,
        "field_name": field.name,
        "total_events": len(timeline),
        "timeline": timeline
    }

@router.get("/fields/{field_id}/evidence")
def get_field_evidence(
    field_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve stored items in the Disaster Evidence Locker for this field.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    items = db.query(DisasterEvidenceItem).filter(DisasterEvidenceItem.field_id == field_id).order_by(DisasterEvidenceItem.created_at.desc()).all()
    
    evidence_list = []
    for it in items:
        evidence_list.append({
            "id": it.id,
            "title": it.title,
            "disaster_type": it.disaster_type,
            "evidence_type": it.evidence_type,
            "file_url": it.file_url,
            "notes": it.notes,
            "created_at": it.created_at.isoformat()
        })

    return {
        "field_id": field.id,
        "field_name": field.name,
        "total_items": len(evidence_list),
        "evidence_items": evidence_list
    }


from pydantic import BaseModel
class AdminReviewRequest(BaseModel):
    status: str
    admin_notes: str

@router.put("/admin/applications/{app_id}/status")
def review_application(
    app_id: int,
    req: AdminReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if getattr(current_user, "role", "farmer") != "admin":
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
        
    report = db.query(FarmerDamageReport).filter(FarmerDamageReport.id == app_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Application not found")
        
    if req.status not in ["APPROVED", "REJECTED", "PENDING"]:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    import json
    import datetime
    try:
        audit_log = json.loads(report.audit_history_json or "[]")
    except:
        audit_log = []
        
    audit_log.append({
        "action": req.status,
        "actor": "admin",
        "actor_id": current_user.id,
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "notes": req.admin_notes
    })
    
    report.status = req.status
    report.admin_notes = req.admin_notes
    report.reviewer_id = current_user.id
    report.audit_history_json = json.dumps(audit_log)
    
    db.commit()
    db.refresh(report)
    
    return {"message": "Application status updated successfully", "status": report.status}
    
@router.get("/admin/applications")
def get_all_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if getattr(current_user, "role", "farmer") != "admin":
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
        
    reports = db.query(FarmerDamageReport).order_by(FarmerDamageReport.created_at.desc()).all()
    # We should include user and field info, but for simplicity returning dicts
    result = []
    import json
    for r in reports:
        result.append({
            "id": r.id,
            "application_reference": r.application_reference,
            "disaster_type": r.disaster_type,
            "status": r.status,
            "created_at": r.created_at,
            "farmer_name": r.user.full_name if r.user else "Unknown",
            "field_name": r.field.name if r.field else "Unknown",
            "admin_notes": r.admin_notes,
            "audit_history": json.loads(r.audit_history_json) if r.audit_history_json else []
        })
    return result

@router.get("/applications/me")
def get_my_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reports = db.query(FarmerDamageReport).filter(FarmerDamageReport.user_id == current_user.id).order_by(FarmerDamageReport.created_at.desc()).all()
    result = []
    import json
    for r in reports:
        result.append({
            "id": r.id,
            "application_reference": r.application_reference,
            "disaster_type": r.disaster_type,
            "status": r.status,
            "created_at": r.created_at,
            "field_name": r.field.name if r.field else "Unknown",
            "admin_notes": r.admin_notes,
            "audit_history": json.loads(r.audit_history_json) if r.audit_history_json else []
        })
    return result
