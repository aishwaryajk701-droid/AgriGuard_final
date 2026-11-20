import json
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.image import Image
from app.models.analysis import FieldAnalysis
from app.models.recommendations import CropRecommendation, FertilizerRecommendation, DiseaseRisk
from app.schemas.analysis import SatelliteAnalysisRequest, FieldAnalysisResponse, CropRecommendationOut, FertilizerRecommendationOut, DiseaseRiskOut
from pydantic import BaseModel
from app.services.auth_service import get_current_user
from app.services.copernicus_service import CopernicusSatelliteService as SatelliteService
from app.services.satellite_service import gee_initialize
from app.services.soil_service import SoilService
from app.services.crop_recommender import CropRecommenderEngine
from app.services.disaster_service import DisasterService

class CoordinateScanRequest(BaseModel):
    latitude: float
    longitude: float
    area_hectares: Optional[float] = 2.0
    location_name: Optional[str] = "Selected Land Plot"

router = APIRouter(prefix="/satellite", tags=["Satellite Analysis"])

@router.get("/scenes")
def search_satellite_scenes(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    limit: int = Query(5, ge=1, le=10),
    current_user: User = Depends(get_current_user)
):
    """
    Search real Sentinel-2 L2A STAC items for given coordinates.
    """
    scenes = SatelliteService.get_sentinel2_scenes(lat, lon, limit=limit)
    formatted = []
    for s in scenes:
        props = s.get("properties", {})
        assets = s.get("assets", {})
        thumb = (
            assets.get("thumbnail") or 
            assets.get("visual") or 
            assets.get("rendered_preview") or 
            assets.get("overview")
        )
        formatted.append({
            "id": s.get("id"),
            "datetime": props.get("datetime"),
            "cloud_cover": props.get("eo:cloud_cover"),
            "platform": props.get("platform", "Sentinel-2"),
            "water_percentage": props.get("s2:water_percentage"),
            "vegetation_percentage": props.get("s2:vegetation_percentage"),
            "preview_url": thumb.get("href") if thumb else None
        })
    return {"count": len(formatted), "scenes": formatted}

@router.post("/analyze", response_model=FieldAnalysisResponse)
def analyze_satellite_field(
    req: SatelliteAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Perform satellite-based flood, land, soil, and crop analysis for a field.
    Stores all results and images in the database.
    """
    field = db.query(Field).filter(Field.id == req.field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    # 1. Real Sentinel-1 SAR & Satellite Analysis
    sat_res = SatelliteService.analyze_satellite_field(
        lat=field.latitude,
        lon=field.longitude,
        compare_historical=req.compare_historical if req.compare_historical is not None else True,
        boundary_geojson=field.boundary_geojson,
        total_field_area_ha=field.area_hectares,
        target_date=req.target_date,
        start_date=req.start_date,
        end_date=req.end_date
    )

    # 2. Save satellite image record in DB ONLY if processing actually succeeded
    image_record = None
    if sat_res.get("analysis_status") == "SUCCESS" and sat_res.get("local_image_path") and sat_res.get("satellite_image_url"):
        image_record = Image(
            user_id=current_user.id,
            field_id=field.id,
            image_type="satellite",
            file_path=sat_res["local_image_path"],
            file_url=sat_res["satellite_image_url"],
            original_filename=f"sentinel2_{field.name.replace(' ', '_')}.jpg"
        )
        db.add(image_record)
        db.commit()
        db.refresh(image_record)

    # 3. Real Soil & Moisture Analysis (truthfully passing status, field_id for SHC, and nullable flood extent)
    soil_res = SoilService.analyze_soil_after_flood(
        lat=field.latitude,
        lon=field.longitude,
        flood_percentage=sat_res["flood_percentage"],
        flood_status=sat_res["flood_status"],
        satellite_status=sat_res["analysis_status"],
        field_id=field.id,
        allow_context_profile=True
    )

    # 4. Crop & Fertilizer Recommendations & Risks
    crop_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=soil_res["soil_moisture"],
        soil_ph=soil_res["soil_ph"],
        nitrogen=soil_res["nitrogen"],
        flood_pct=sat_res["flood_percentage"],
        ec_salinity=soil_res["ec_salinity"],
        soil_condition=soil_res["soil_condition_category"],
        satellite_status=sat_res["analysis_status"],
        available_nitrogen=soil_res.get("available_nitrogen"),
        available_phosphorus=soil_res.get("phosphorus"),
        available_potassium=soil_res.get("potassium"),
        organic_matter=soil_res.get("organic_matter"),
        data_origin=soil_res.get("data_origin", "modeled"),
        clay_percent=soil_res.get("clay_percent"),
        region_or_state=field.location_name if field else None,
        available_zinc=soil_res.get("available_zinc")
    )

    # Merge Data Transparency
    merged_transparency = {
        "analysis_status": sat_res["analysis_status"],
        "satellite_data_available": str(sat_res.get("satellite_data_available", False)),
        "imagery_retrieved": str(sat_res.get("imagery_retrieved", False)),
        **sat_res["transparency"],
        **soil_res["data_transparency"]
    }

    # 5. Persist FieldAnalysis in Database
    analysis = FieldAnalysis(
        user_id=current_user.id,
        field_id=field.id,
        image_id=image_record.id if image_record else None,
        analysis_type="satellite",
        analysis_status=sat_res["analysis_status"],
        pixels_processed=sat_res.get("pixels_processed", 0),
        valid_analyzed_area_hectares=sat_res.get("valid_analyzed_area_hectares"),
        inundated_area_hectares=sat_res.get("inundated_area_hectares"),
        limitations=sat_res.get("limitations"),
        flood_status=sat_res["flood_status"],
        flood_percentage=sat_res["flood_percentage"],
        non_flooded_percentage=sat_res["non_flooded_percentage"],
        permanent_water_percentage=sat_res["permanent_water_percentage"],
        agricultural_land_percentage=sat_res["agricultural_land_percentage"],
        built_up_percentage=sat_res["built_up_percentage"],
        soil_moisture=soil_res["soil_moisture"],
        soil_ph=soil_res["soil_ph"],
        nitrogen=soil_res["nitrogen"],
        phosphorus=soil_res["phosphorus"],
        potassium=soil_res["potassium"],
        organic_matter=soil_res["organic_matter"],
        ec_salinity=soil_res["ec_salinity"],
        soil_condition_category="Flood Extent Unverified" if sat_res.get("flood_status") == "Data Unavailable" or sat_res.get("analysis_status") in ["DATA_UNAVAILABLE", "PROCESSING_FAILED"] else soil_res["soil_condition_category"],
        soil_condition_reasons=json.dumps(soil_res["soil_condition_reasons"]),
        recovery_days_min=soil_res["recovery_days_min"],
        recovery_days_max=soil_res["recovery_days_max"],
        waiting_period_summary=soil_res["waiting_period_summary"],
        pre_planting_checklist=json.dumps(soil_res["pre_planting_checklist"]),
        drainage_recommendations=json.dumps(crop_res["drainage_recommendations"]),
        fertility_restoration=json.dumps(crop_res["fertility_restoration"]),
        satellite_metadata_json=json.dumps(sat_res["satellite_metadata"]) if sat_res["satellite_metadata"] else None,
        before_flood_comparison_json=json.dumps(sat_res["before_flood_comparison"]) if sat_res["before_flood_comparison"] else None,
        data_transparency_json=json.dumps(merged_transparency)
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # If image record exists, link analysis_id
    if image_record:
        image_record.analysis_id = analysis.id
        db.commit()

    # 6. Persist Crop Recommendations
    for cr in crop_res["recommended_crops"]:
        crop_db = CropRecommendation(
            analysis_id=analysis.id,
            crop_name=cr["crop_name"],
            suitability_score=cr["suitability_score"],
            is_recommended=True,
            reason=cr["reason"],
            required_soil_condition=cr["required_soil_condition"],
            water_requirement=cr["water_requirement"],
            recovery_compatibility=cr["recovery_compatibility"],
            important_precautions=cr["important_precautions"]
        )
        db.add(crop_db)

    for ca in crop_res["crops_to_avoid"]:
        crop_db = CropRecommendation(
            analysis_id=analysis.id,
            crop_name=ca["crop_name"],
            suitability_score=ca["suitability_score"],
            is_recommended=False,
            reason=ca["reason"],
            required_soil_condition=ca["required_soil_condition"],
            water_requirement=ca["water_requirement"],
            recovery_compatibility=ca["recovery_compatibility"],
            important_precautions=ca["important_precautions"]
        )
        db.add(crop_db)

    # 7. Persist Fertilizer Recommendations
    for fr in crop_res["fertilizers"]:
        fert_db = FertilizerRecommendation(
            analysis_id=analysis.id,
            title=fr["title"],
            category=fr["category"],
            why_needed=fr["why_needed"],
            soil_problem_addressed=fr["soil_problem_addressed"],
            suggested_timing=fr["suggested_timing"],
            precautions=fr["precautions"]
        )
        db.add(fert_db)

    # 8. Persist Disease Risks
    for dr in crop_res["disease_risks"]:
        risk_db = DiseaseRisk(
            analysis_id=analysis.id,
            disease_name=dr["disease_name"],
            pest_name=dr.get("pest_name"),
            risk_level=dr["risk_level"],
            reason=dr["reason"],
            preventive_recommendation=dr["preventive_recommendation"]
        )
        db.add(risk_db)

    db.commit()

    # Build response
    recs_out = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if c.is_recommended]
    avoid_out = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if not c.is_recommended]
    ferts_out = [FertilizerRecommendationOut.model_validate(f) for f in analysis.fertilizer_recommendations]
    risks_out = [DiseaseRiskOut.model_validate(r) for r in analysis.disease_risks]

    return FieldAnalysisResponse(
        id=analysis.id,
        user_id=analysis.user_id,
        field_id=analysis.field_id,
        image_id=analysis.image_id,
        analysis_type=analysis.analysis_type,
        flood_status=analysis.flood_status,
        flood_percentage=analysis.flood_percentage,
        non_flooded_percentage=analysis.non_flooded_percentage,
        permanent_water_percentage=analysis.permanent_water_percentage,
        agricultural_land_percentage=analysis.agricultural_land_percentage,
        built_up_percentage=analysis.built_up_percentage,
        soil_moisture=analysis.soil_moisture,
        soil_ph=analysis.soil_ph,
        nitrogen=analysis.nitrogen,
        phosphorus=analysis.phosphorus,
        potassium=analysis.potassium,
        organic_matter=analysis.organic_matter,
        ec_salinity=analysis.ec_salinity,
        soil_condition_category=analysis.soil_condition_category,
        soil_condition_reasons=json.loads(analysis.soil_condition_reasons) if analysis.soil_condition_reasons else [],
        recovery_days_min=analysis.recovery_days_min,
        recovery_days_max=analysis.recovery_days_max,
        waiting_period_summary=analysis.waiting_period_summary,
        pre_planting_checklist=json.loads(analysis.pre_planting_checklist) if analysis.pre_planting_checklist else [],
        drainage_recommendations=json.loads(analysis.drainage_recommendations) if analysis.drainage_recommendations else [],
        fertility_restoration=json.loads(analysis.fertility_restoration) if analysis.fertility_restoration else [],
        data_transparency=merged_transparency,
        satellite_metadata=json.loads(analysis.satellite_metadata_json) if analysis.satellite_metadata_json else None,
        before_flood_comparison=json.loads(analysis.before_flood_comparison_json) if analysis.before_flood_comparison_json else None,
        analysis_status=sat_res.get("analysis_status", "SUCCESS"),
        status_code=sat_res.get("status_code", "SUCCESS"),
        status_message=sat_res.get("status_message"),
        pixels_processed=sat_res.get("pixels_processed", 0),
        valid_analyzed_area_hectares=sat_res.get("valid_analyzed_area_hectares"),
        inundated_area_hectares=sat_res.get("inundated_area_hectares"),
        limitations=sat_res.get("limitations"),
        recommended_crops=recs_out,
        crops_to_avoid=avoid_out,
        fertilizers=ferts_out,
        disease_risks=risks_out,
        image_url=image_record.file_url if image_record else sat_res.get("satellite_image_url"),
        created_at=analysis.created_at
    )

@router.get("/fields/{field_id}/multi-hazard-scan")
def get_field_multi_hazard_scan(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Perform a unified single-satellite multi-hazard detection for a registered field.
    Simultaneously detects: Flood, Earthquake, Volcano, Heavy Rain, Landslide.
    Provides hazard-specific indicators and actionable bullet points for each hazard.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    scan_result = DisasterService.scan_single_satellite_all_hazards(
        field_id=field.id,
        field_name=field.name,
        lat=field.latitude,
        lon=field.longitude,
        area_ha=field.area_hectares or 2.0
    )
    return scan_result

@router.post("/fields/{field_id}/multi-hazard-scan")
def run_field_multi_hazard_scan(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Execute fresh satellite multi-hazard scan on the selected field.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    scan_result = DisasterService.scan_single_satellite_all_hazards(
        field_id=field.id,
        field_name=field.name,
        lat=field.latitude,
        lon=field.longitude,
        area_ha=field.area_hectares or 2.0
    )
    return scan_result

@router.post("/scan-coordinates")
def scan_coordinates_multi_hazard(
    req: CoordinateScanRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Perform single-satellite multi-hazard scan on arbitrary map coordinates.
    """
    scan_result = DisasterService.scan_single_satellite_all_hazards(
        field_id=None,
        field_name=req.location_name or "Selected Farmland",
        lat=req.latitude,
        lon=req.longitude,
        area_ha=req.area_hectares or 2.0
    )
    return scan_result

@router.get("/fields/{field_id}/insar-deformation")
def get_field_insar_deformation(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve Multi-Temporal Sentinel-1 InSAR Ground Deformation & Surface Stability for field.
    Calculates interferometric phase coherence, line-of-sight (LOS) displacement, and annual velocity.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    from app.services.insar_service import InSARService
    insar_result = InSARService.process_sentinel1_temporal_pair(
        lat=field.latitude,
        lon=field.longitude,
        temporal_baseline_days=12
    )
    return {
        "status": "success",
        "field_id": field.id,
        "field_name": field.name,
        "coordinates": {"lat": field.latitude, "lon": field.longitude},
        "insar_deformation": insar_result
    }

@router.get("/fields/{field_id}/drought-observation-products")
def get_field_drought_observation_products(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve authentic satellite and meteorological agricultural drought observation products:
    Vegetation Condition Index (VCI), NDWI canopy hydration, SWDI root-zone deficit,
    and 30-day precipitation anomaly (PAI).
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    from app.services.drought_service import DroughtService
    drought_result = DroughtService.generate_drought_observation_products(
        lat=field.latitude,
        lon=field.longitude
    )
    return {
        "status": "success",
        "field_id": field.id,
        "field_name": field.name,
        "coordinates": {"lat": field.latitude, "lon": field.longitude},
        "drought_products": drought_result
    }




@router.get('/health')
def gee_health():
    connected = gee_initialize(force=True)
    return {
        'connected': connected,
        'status': 'connected' if connected else 'not_connected',
        'message': 'GEE is active' if connected else 'GEE not connected',
    }
