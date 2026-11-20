import json
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.image import Image
from app.models.analysis import FieldAnalysis
from app.models.seed import SeedAnalysis
from app.schemas.dashboard import DashboardSummaryResponse, ActivityItem
from app.schemas.field import FieldResponse
from app.schemas.analysis import FieldAnalysisResponse, CropRecommendationOut, FertilizerRecommendationOut, DiseaseRiskOut
from app.schemas.seed import SeedAnalysisResponse
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Dynamically retrieve user's latest agricultural work, analyses, images, and activities
    straight from the database without any hardcoded data.
    """
    total_fields = db.query(Field).filter(Field.user_id == current_user.id).count()
    total_analyses = db.query(FieldAnalysis).filter(FieldAnalysis.user_id == current_user.id).count()
    total_seed_scans = db.query(SeedAnalysis).filter(SeedAnalysis.user_id == current_user.id).count()

    # Latest Field
    latest_field_obj = (
        db.query(Field)
        .filter(Field.user_id == current_user.id)
        .order_by(Field.updated_at.desc(), Field.created_at.desc())
        .first()
    )
    latest_field_schema = None
    if latest_field_obj:
        latest_field_schema = FieldResponse.model_validate(latest_field_obj)
        latest_a = (
            db.query(FieldAnalysis)
            .filter(FieldAnalysis.field_id == latest_field_obj.id)
            .order_by(FieldAnalysis.created_at.desc())
            .first()
        )
        if latest_a:
            latest_field_schema.latest_analysis_status = latest_a.soil_condition_category
            latest_field_schema.latest_flood_status = latest_a.flood_status

    # Latest Field Analysis
    latest_analysis_obj = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.user_id == current_user.id)
        .order_by(FieldAnalysis.created_at.desc())
        .first()
    )
    latest_analysis_schema = None
    flood_status = None
    flood_percentage = None
    soil_condition = None
    soil_recovery = None
    recovery_days_str = None
    recommended_crops_out = []

    if latest_analysis_obj:
        img = db.query(Image).filter(Image.id == latest_analysis_obj.image_id).first() if latest_analysis_obj.image_id else None
        
        recs_out = [CropRecommendationOut.model_validate(c) for c in latest_analysis_obj.crop_recommendations if c.is_recommended]
        avoid_out = [CropRecommendationOut.model_validate(c) for c in latest_analysis_obj.crop_recommendations if not c.is_recommended]
        ferts_out = [FertilizerRecommendationOut.model_validate(f) for f in latest_analysis_obj.fertilizer_recommendations]
        risks_out = [DiseaseRiskOut.model_validate(r) for r in latest_analysis_obj.disease_risks]

        trans_payload = json.loads(latest_analysis_obj.data_transparency_json) if latest_analysis_obj.data_transparency_json else {}
        stat_code = trans_payload.get("status_code") or (
            "SUCCESS" if latest_analysis_obj.analysis_status == "SUCCESS"
            else ("INVALID_FIELD_GEOMETRY" if "INVALID_BOUNDARY" in (latest_analysis_obj.limitations or "")
                  else ("NO_SUITABLE_IMAGERY" if "No intersecting" in (latest_analysis_obj.limitations or "")
                  else getattr(latest_analysis_obj, "analysis_status", "SUCCESS")))
        )
        stat_msg = trans_payload.get("status_message") or getattr(latest_analysis_obj, "limitations", None)

        latest_analysis_schema = FieldAnalysisResponse(
            id=latest_analysis_obj.id,
            status_code=stat_code,
            status_message=stat_msg,
            user_id=latest_analysis_obj.user_id,
            field_id=latest_analysis_obj.field_id,
            image_id=latest_analysis_obj.image_id,
            analysis_type=latest_analysis_obj.analysis_type,
            flood_status=latest_analysis_obj.flood_status,
            flood_percentage=latest_analysis_obj.flood_percentage,
            non_flooded_percentage=latest_analysis_obj.non_flooded_percentage,
            permanent_water_percentage=latest_analysis_obj.permanent_water_percentage,
            agricultural_land_percentage=latest_analysis_obj.agricultural_land_percentage,
            built_up_percentage=latest_analysis_obj.built_up_percentage,
            analysis_status=getattr(latest_analysis_obj, "analysis_status", "SUCCESS") or ("DATA_UNAVAILABLE" if latest_analysis_obj.flood_status == "Data Unavailable" else "SUCCESS"),
            pixels_processed=getattr(latest_analysis_obj, "pixels_processed", 0) or 0,
            valid_analyzed_area_hectares=getattr(latest_analysis_obj, "valid_analyzed_area_hectares", None),
            inundated_area_hectares=getattr(latest_analysis_obj, "inundated_area_hectares", None),
            limitations=getattr(latest_analysis_obj, "limitations", None),
            soil_moisture=latest_analysis_obj.soil_moisture,
            soil_ph=latest_analysis_obj.soil_ph,
            nitrogen=latest_analysis_obj.nitrogen,
            phosphorus=latest_analysis_obj.phosphorus,
            potassium=latest_analysis_obj.potassium,
            organic_matter=latest_analysis_obj.organic_matter,
            ec_salinity=latest_analysis_obj.ec_salinity,
            soil_condition_category=latest_analysis_obj.soil_condition_category,
            soil_condition_reasons=json.loads(latest_analysis_obj.soil_condition_reasons) if latest_analysis_obj.soil_condition_reasons else [],
            recovery_days_min=latest_analysis_obj.recovery_days_min or 0,
            recovery_days_max=latest_analysis_obj.recovery_days_max or 0,
            waiting_period_summary=latest_analysis_obj.waiting_period_summary,
            pre_planting_checklist=json.loads(latest_analysis_obj.pre_planting_checklist) if latest_analysis_obj.pre_planting_checklist else [],
            drainage_recommendations=json.loads(latest_analysis_obj.drainage_recommendations) if latest_analysis_obj.drainage_recommendations else [],
            fertility_restoration=json.loads(latest_analysis_obj.fertility_restoration) if latest_analysis_obj.fertility_restoration else [],
            data_transparency=json.loads(latest_analysis_obj.data_transparency_json) if latest_analysis_obj.data_transparency_json else {},
            satellite_metadata=json.loads(latest_analysis_obj.satellite_metadata_json) if latest_analysis_obj.satellite_metadata_json else None,
            before_flood_comparison=json.loads(latest_analysis_obj.before_flood_comparison_json) if latest_analysis_obj.before_flood_comparison_json else None,
            recommended_crops=recs_out,
            crops_to_avoid=avoid_out,
            fertilizers=ferts_out,
            disease_risks=risks_out,
            image_url=img.file_url if img else None,
            created_at=latest_analysis_obj.created_at
        )

        flood_status = latest_analysis_obj.flood_status
        flood_percentage = latest_analysis_obj.flood_percentage
        soil_condition = latest_analysis_obj.soil_condition_category

        is_failed_or_unavail = (
            latest_analysis_obj.flood_status == "Data Unavailable" or
            getattr(latest_analysis_obj, "analysis_status", None) in ["PROCESSING_FAILED", "DATA_UNAVAILABLE"] or
            "Unavailable" in (latest_analysis_obj.soil_condition_category or "") or
            "Unverified" in (latest_analysis_obj.soil_condition_category or "")
        )
        if is_failed_or_unavail:
            soil_recovery = "Awaiting Valid Telemetry"
            recovery_days_str = "Data Unavailable"
        elif (latest_analysis_obj.recovery_days_max or 0) > 0:
            soil_recovery = f"Recovery in Progress (~{latest_analysis_obj.recovery_days_min}-{latest_analysis_obj.recovery_days_max} days)"
            recovery_days_str = f"{latest_analysis_obj.recovery_days_min}-{latest_analysis_obj.recovery_days_max} days"
        elif latest_analysis_obj.soil_condition_category == "Healthy":
            soil_recovery = "Ready"
            recovery_days_str = "0-3 days (Ready)"
        else:
            soil_recovery = "Inspection Advised"
            recovery_days_str = "Pending Field Survey"

        recommended_crops_out = recs_out

    # Latest Satellite Image
    latest_sat_img = (
        db.query(Image)
        .filter(Image.user_id == current_user.id, Image.image_type == "satellite")
        .order_by(Image.created_at.desc())
        .first()
    )

    # Latest Soil Image
    latest_soil_img = (
        db.query(Image)
        .filter(Image.user_id == current_user.id, Image.image_type.in_(["soil", "land"]))
        .order_by(Image.created_at.desc())
        .first()
    )

    # Latest Seed Analysis
    latest_seed_obj = (
        db.query(SeedAnalysis)
        .filter(SeedAnalysis.user_id == current_user.id)
        .order_by(SeedAnalysis.created_at.desc())
        .first()
    )
    latest_seed_schema = None
    if latest_seed_obj:
        from app.routers.seed_ai import _resolve_saved_verdict
        s_img = db.query(Image).filter(Image.id == latest_seed_obj.image_id).first()
        s_morph = json.loads(latest_seed_obj.morphological_features) if latest_seed_obj.morphological_features else {}
        s_verdict, s_is_genuine = _resolve_saved_verdict(
            latest_seed_obj.authenticity_status, s_morph, latest_seed_obj.seed_crop_type
        )
        latest_seed_schema = SeedAnalysisResponse(
            id=latest_seed_obj.id,
            user_id=latest_seed_obj.user_id,
            image_id=latest_seed_obj.image_id,
            seed_crop_type=latest_seed_obj.seed_crop_type,
            authenticity_status=latest_seed_obj.authenticity_status,
            verdict=s_verdict,
            is_genuine=s_is_genuine,
            confidence_score=latest_seed_obj.confidence_score,
            physical_purity_score=latest_seed_obj.physical_purity_score,
            viability_index=latest_seed_obj.viability_index,
            defects_detected=json.loads(latest_seed_obj.defects_detected) if latest_seed_obj.defects_detected else [],
            morphological_features=s_morph,
            recommendations=latest_seed_obj.recommendations,
            disclaimer=latest_seed_obj.disclaimer,
            image_url=s_img.file_url if s_img else None,
            created_at=latest_seed_obj.created_at
        )

    # Recent activities (combined and sorted)
    recent_acts: list[ActivityItem] = []
    
    # Analyses
    recent_analyses = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.user_id == current_user.id)
        .order_by(FieldAnalysis.created_at.desc())
        .limit(5)
        .all()
    )
    for ra in recent_analyses:
        f = db.query(Field).filter(Field.id == ra.field_id).first()
        img = db.query(Image).filter(Image.id == ra.image_id).first() if ra.image_id else None
        recent_acts.append(ActivityItem(
            id=ra.id,
            activity_type="satellite_analysis" if ra.analysis_type == "satellite" else "soil_analysis",
            title=f"Analyzed {f.name if f else 'Field'}",
            description=f"Status: {ra.soil_condition_category} | Flood: {ra.flood_status} ({ra.flood_percentage}%)",
            timestamp=ra.created_at,
            field_id=ra.field_id,
            field_name=f.name if f else "Field",
            image_url=img.file_url if img else None,
            status_badge=ra.soil_condition_category
        ))

    # Seeds
    recent_seeds = (
        db.query(SeedAnalysis)
        .filter(SeedAnalysis.user_id == current_user.id)
        .order_by(SeedAnalysis.created_at.desc())
        .limit(3)
        .all()
    )
    for rs in recent_seeds:
        s_img = db.query(Image).filter(Image.id == rs.image_id).first()
        recent_acts.append(ActivityItem(
            id=rs.id,
            activity_type="seed_analysis",
            title=f"Seed AI Scan: {rs.seed_crop_type}",
            description=f"Result: {rs.authenticity_status} ({rs.confidence_score}% confidence)",
            timestamp=rs.created_at,
            field_id=None,
            field_name=None,
            image_url=s_img.file_url if s_img else None,
            status_badge=rs.authenticity_status
        ))

    recent_acts.sort(key=lambda x: x.timestamp, reverse=True)
    recent_acts = recent_acts[:6]

    return DashboardSummaryResponse(
        total_fields=total_fields,
        total_analyses=total_analyses,
        total_seed_scans=total_seed_scans,
        latest_field=latest_field_schema,
        latest_analysis=latest_analysis_schema,
        flood_status=flood_status,
        flood_percentage=flood_percentage,
        soil_condition=soil_condition,
        soil_recovery_status=soil_recovery,
        recovery_days=recovery_days_str,
        latest_satellite_image_url=latest_sat_img.file_url if latest_sat_img else None,
        latest_soil_image_url=latest_soil_img.file_url if latest_soil_img else None,
        recommended_crops=recommended_crops_out,
        latest_seed_analysis=latest_seed_schema,
        recent_activities=recent_acts
    )
