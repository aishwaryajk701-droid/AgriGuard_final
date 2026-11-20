import os
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.image import Image
from app.models.analysis import FieldAnalysis
from app.models.recommendations import CropRecommendation, FertilizerRecommendation, DiseaseRisk
from app.schemas.analysis import (
    FieldAnalysisResponse,
    CropRecommendationOut,
    FertilizerRecommendationOut,
    DiseaseRiskOut,
    LandAnalysisRequest,
    LandAnalysisResponse,
    NutrientItem
)
from app.services.auth_service import get_current_user, get_optional_current_user
from app.services.storage_service import save_uploaded_image
from app.services.soil_service import SoilService
from app.services.crop_recommender import CropRecommenderEngine
import cv2
import numpy as np

router = APIRouter(prefix="/soil", tags=["Soil & Image Analysis"])

@router.post("/upload-and-analyze", response_model=FieldAnalysisResponse)
async def upload_soil_image_and_analyze(
    field_id: int = Form(...),
    image_type: str = Form("soil"), # "soil", "land", "field"
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a farmer captured land/soil image, store it in DB, extract optical soil surface cues,
    query real ISRIC SoilGrids and Open-Meteo for the field coordinates, and generate full
    soil condition report, crop recommendations, fertilizers, and waiting period.
    """
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    # 1. Save uploaded image to storage and create Image DB record
    image_record = save_uploaded_image(
        file=file,
        user_id=current_user.id,
        image_type=image_type,
        db=db,
        field_id=field.id
    )

    # 2. Extract optical surface waterlogging cues from uploaded image
    observed_flood_pct = 0.0
    try:
        cv_img = cv2.imread(image_record.file_path)
        if cv_img is not None:
            # Analyze brightness, color saturation, and water reflections
            hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
            # Water reflections / specular glare on wet mud or standing puddle
            # Low saturation with high value, or muddy dark wet patches
            h, s, v = cv2.split(hsv)
            puddle_mask = (s < 45) & (v > 180) # Glare/reflection of sky on water surface
            dark_wet_mask = (s > 40) & (v < 60) # Saturated dark wet soil
            wet_pixels = np.count_nonzero(puddle_mask | dark_wet_mask)
            total_pixels = cv_img.shape[0] * cv_img.shape[1]
            wet_fraction = float(wet_pixels) / float(total_pixels)
            observed_flood_pct = round(min(80.0, wet_fraction * 75.0), 1)
    except Exception as e:
        observed_flood_pct = 0.0

    flood_status = "None"
    if observed_flood_pct > 50:
        flood_status = "Severe Flooding"
    elif observed_flood_pct > 25:
        flood_status = "Moderate Inundation"
    elif observed_flood_pct > 8:
        flood_status = "Mild Waterlogging"

    # 3. Query real ISRIC SoilGrids & Open-Meteo Land Surface APIs for field location
    soil_res = SoilService.analyze_soil_after_flood(
        lat=field.latitude,
        lon=field.longitude,
        flood_percentage=observed_flood_pct,
        flood_status=flood_status,
        field_id=field.id,
        allow_context_profile=True
    )

    # 4. Generate Crop & Fertilizer recommendations
    crop_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=soil_res["soil_moisture"],
        soil_ph=soil_res["soil_ph"],
        nitrogen=soil_res["nitrogen"],
        flood_pct=observed_flood_pct,
        ec_salinity=soil_res["ec_salinity"],
        soil_condition=soil_res["soil_condition_category"],
        available_nitrogen=soil_res.get("available_nitrogen"),
        available_phosphorus=soil_res.get("phosphorus"),
        available_potassium=soil_res.get("potassium"),
        organic_matter=soil_res.get("organic_matter"),
        data_origin=soil_res.get("data_origin", "modeled"),
        clay_percent=soil_res.get("clay_percent"),
        region_or_state=field.location_name if field else None,
        available_zinc=soil_res.get("available_zinc")
    )

    # Provenance transparency
    transparency = {
        "uploaded_image": f"User-uploaded {image_type} photograph (optical surface wetness detected: {observed_flood_pct}%)",
        **soil_res["data_transparency"]
    }

    # 5. Persist FieldAnalysis in Database
    analysis = FieldAnalysis(
        user_id=current_user.id,
        field_id=field.id,
        image_id=image_record.id,
        analysis_type="upload",
        flood_status=flood_status,
        flood_percentage=observed_flood_pct,
        non_flooded_percentage=round(100.0 - observed_flood_pct, 1),
        permanent_water_percentage=0.0,
        agricultural_land_percentage=round(100.0 - observed_flood_pct, 1),
        built_up_percentage=0.0,
        soil_moisture=soil_res["soil_moisture"],
        soil_ph=soil_res["soil_ph"],
        nitrogen=soil_res["nitrogen"],
        phosphorus=soil_res["phosphorus"],
        potassium=soil_res["potassium"],
        organic_matter=soil_res["organic_matter"],
        ec_salinity=soil_res["ec_salinity"],
        soil_condition_category=soil_res["soil_condition_category"],
        soil_condition_reasons=json.dumps(soil_res["soil_condition_reasons"]),
        recovery_days_min=soil_res["recovery_days_min"],
        recovery_days_max=soil_res["recovery_days_max"],
        waiting_period_summary=soil_res["waiting_period_summary"],
        pre_planting_checklist=json.dumps(soil_res["pre_planting_checklist"]),
        drainage_recommendations=json.dumps(crop_res["drainage_recommendations"]),
        fertility_restoration=json.dumps(crop_res["fertility_restoration"]),
        data_transparency_json=json.dumps(transparency)
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    image_record.analysis_id = analysis.id
    db.commit()

    # 6. Save Recommendations to Database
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
        data_transparency=transparency,
        recommended_crops=recs_out,
        crops_to_avoid=avoid_out,
        fertilizers=ferts_out,
        disease_risks=risks_out,
        image_url=image_record.file_url,
        created_at=analysis.created_at
    )

@router.get("/analysis/{analysis_id}", response_model=FieldAnalysisResponse)
def get_analysis_details(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    image = db.query(Image).filter(Image.id == analysis.image_id).first() if analysis.image_id else None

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
        data_transparency=json.loads(analysis.data_transparency_json) if analysis.data_transparency_json else {},
        satellite_metadata=json.loads(analysis.satellite_metadata_json) if analysis.satellite_metadata_json else None,
        before_flood_comparison=json.loads(analysis.before_flood_comparison_json) if analysis.before_flood_comparison_json else None,
        recommended_crops=recs_out,
        crops_to_avoid=avoid_out,
        fertilizers=ferts_out,
        disease_risks=risks_out,
        image_url=image.file_url if image else None,
        created_at=analysis.created_at
    )


@router.post("/analyze-land", response_model=LandAnalysisResponse)
def analyze_selected_land(
    req: LandAnalysisRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Direct analysis of agricultural land selected/drawn on the interactive map.
    Extracts chemical/nutrient percentages, soil health classification,
    and crop recommendations tailored to that specific land.
    """
    # 1. Geographic validity check
    if not (-60.0 <= req.latitude <= 85.0 and -180.0 <= req.longitude <= 180.0):
        return LandAnalysisResponse(
            soil_data_available=False,
            message="Soil data unavailable for this location (coordinates out of terrestrial range).",
            latitude=req.latitude,
            longitude=req.longitude,
            location_name=req.location_name or f"Point ({req.latitude:.4f}, {req.longitude:.4f})",
            area_hectares=req.area_hectares or 1.0,
            soil_condition_category="Unavailable",
            is_building=False,
            can_cultivate=False,
            nutrients={}
        )

    # 1b. Check if selected location is a building/structure
    if req.is_building:
        return LandAnalysisResponse(
            soil_data_available=False,
            message="This is a building / built-up structure. We cannot grow crops here. Please choose agricultural land or an open field only.",
            latitude=req.latitude,
            longitude=req.longitude,
            location_name=req.location_name or f"Point ({req.latitude:.4f}, {req.longitude:.4f})",
            area_hectares=req.area_hectares or 1.0,
            soil_condition_category="Not Cultivable (Building / Built-up Area)",
            is_building=True,
            land_category="Building / Built-up Structure",
            can_cultivate=False,
            warning_message="This is a building / built-up structure. We cannot grow crops here. Please choose agricultural land or an open field only.",
            nutrients={}
        )

    location_name = req.location_name or f"Land Plot ({req.latitude:.4f}°, {req.longitude:.4f}°)"

    # Reuse the soil pass already completed before live polygon hazard/SAR analysis.
    soil_res = req.resolved_soil_properties or SoilService.analyze_soil_after_flood(
        lat=req.latitude,
        lon=req.longitude,
        flood_percentage=0.0,
        flood_status="None",
        field_id=req.field_id,
        allow_context_profile=True
    )

    # 3. Handle data availability
    # Use genuine values from SoilService
    ph_val = soil_res.get("soil_ph")
    moisture_val = (
        req.live_smap_soil_moisture_m3_m3 * 100.0
        if req.live_smap_soil_moisture_m3_m3 is not None
        else soil_res.get("soil_moisture")
    )
    nitrogen_val = soil_res.get("nitrogen")
    phosphorus_val = soil_res.get("phosphorus")
    potassium_val = soil_res.get("potassium")
    om_val = soil_res.get("organic_matter")
    ec_val = soil_res.get("ec_salinity")
    is_lab = soil_res.get("is_field_laboratory_tested", False)
    data_origin = soil_res.get("data_origin", "modeled")

    # If key chemical telemetry is missing from remote sensing, mark soil_data_available
    active_live_hazard = any(
        isinstance(trigger, dict) and trigger.get("triggered") is True
        for trigger in (req.live_anomaly_triggers or {}).values()
    )
    has_any_real_data = (
        any(v is not None for v in [ph_val, moisture_val, nitrogen_val, om_val])
        or req.live_smap_soil_moisture_m3_m3 is not None
        or req.live_sar_flood_percentage is not None
        or active_live_hazard
    )
    if not has_any_real_data:
        return LandAnalysisResponse(
            soil_data_available=False,
            message="Direct satellite and ISRIC SoilGrids data is currently unavailable for this exact coordinate (e.g. water body, mudflat, or unmapped zone). Please choose an adjacent agricultural field.",
            latitude=req.latitude,
            longitude=req.longitude,
            location_name=location_name,
            area_hectares=req.area_hectares or 1.0,
            soil_condition_category="Data Unavailable",
            is_building=False,
            can_cultivate=True,
            nutrients={}
        )

    # 4. Compute chemical & nutrient ratings based on authentic ICAR / State SHC standards
    # ICAR macronutrient and organic matter benchmarks:
    # Available N (lab): Low < 280 kg/ha, Medium 280-560 kg/ha, High > 560 kg/ha
    # Total N (SoilGrids/WoSIS): Low < 100 cg/kg, Medium 100-180 cg/kg, High > 180 cg/kg
    # Available P (lab): Low < 23 kg/ha P2O5, Medium 23-56 kg/ha P2O5, High > 56 kg/ha P2O5
    # Available K (lab): Low < 140 kg/ha K2O, Medium 140-336 kg/ha K2O, High > 336 kg/ha K2O
    # Organic Matter (SOM %): Low < 0.86% (SOC < 0.50%), Medium 0.86-1.29% (SOC 0.50-0.75%), High > 1.29% (SOC > 0.75%)
    # Soil pH: Strongly Acidic < 5.5, Moderately Acidic 5.5-6.5, Neutral (Optimal) 6.5-7.5, Moderately Alkaline 7.5-8.5, Strongly Alkaline > 8.5
    # Salinity (EC): Non-Saline (Safe) < 1.5 dS/m, Moderate Salinity 1.5-4.0 dS/m, High Salinity > 4.0 dS/m
    # Zinc: Deficient < 0.80 mg/kg, Sufficient >= 0.80 mg/kg

    stock_str = f"{soil_res.get('total_nitrogen_stock_kg_ha')} kg/ha" if soil_res.get('total_nitrogen_stock_kg_ha') is not None else "N/A"

    if is_lab and nitrogen_val is not None:
        n_name = "Available Nitrogen (KMnO4)"
        n_unit = "kg/ha"
        if nitrogen_val < 280.0:
            n_rating = "Low"
            n_interp = f"Field-specific available mineral nitrogen measured by laboratory ({nitrogen_val} kg/ha). ICAR rating: Low (<280 kg/ha); +25% fertilizer N boost applied in STCR prescription."
        elif nitrogen_val <= 560.0:
            n_rating = "Moderate"
            n_interp = f"Field-specific available mineral nitrogen measured by laboratory ({nitrogen_val} kg/ha). ICAR rating: Medium (280-560 kg/ha); standard state basal N dose applies."
        else:
            n_rating = "High"
            n_interp = f"Field-specific available mineral nitrogen measured by laboratory ({nitrogen_val} kg/ha). ICAR rating: High (>560 kg/ha); -25% fertilizer N reduction applies in STCR prescription."
        n_pct = min(99.0, max(10.0, round((nitrogen_val / 560.0) * 100.0, 1)))
        n_source = soil_res["data_transparency"].get("nitrogen", "Laboratory Soil Health Card")
    elif data_origin == "wosis_context_profile":
        w_meta = soil_res.get("wosis_metadata", {})
        n_name = "Total Nitrogen (WoSIS Context)"
        n_unit = "cg/kg"
        if nitrogen_val is not None:
            n_rating = "Low" if nitrogen_val < 100.0 else ("Moderate" if nitrogen_val <= 180.0 else "High")
            n_pct = min(99.0, max(10.0, round((nitrogen_val / 200.0) * 100.0, 1)))
        else:
            n_rating = "Unavailable"
            n_pct = None
        n_interp = f"Regional context profile {w_meta.get('profile_id')} Total N ({nitrogen_val} cg/kg; sampled {w_meta.get('sampling_date')}, {w_meta.get('distance_km')} km away). Contextual reference only; not an in-situ field measurement."
        n_source = soil_res["data_transparency"].get("nitrogen", "Context Profile")
    elif data_origin == "regional_benchmark_profile":
        reg_b = soil_res.get("regional_metadata") or {}
        reg_zone = reg_b.get("zone_name", "Regional Benchmark")
        n_name = "Total Nitrogen (Regional Baseline)"
        n_unit = "cg/kg"
        if nitrogen_val is not None:
            n_rating = "Low" if nitrogen_val < 100.0 else ("Moderate" if nitrogen_val <= 180.0 else "High")
            n_pct = min(99.0, max(10.0, round((nitrogen_val / 200.0) * 100.0, 1)))
        else:
            n_rating = "Unavailable"
            n_pct = None
        n_interp = f"Regional agro-ecological baseline for {reg_zone} ({nitrogen_val} cg/kg). Non-in-situ estimate; laboratory soil testing recommended."
        n_source = soil_res["data_transparency"].get("nitrogen", f"Regional Benchmark: {reg_zone}")
    elif nitrogen_val is not None:
        n_name = "Total Nitrogen"
        n_unit = "cg/kg"
        n_rating = "Low" if nitrogen_val < 100.0 else ("Moderate" if nitrogen_val <= 180.0 else "High")
        n_pct = min(99.0, max(10.0, round((nitrogen_val / 200.0) * 100.0, 1)))
        n_interp = f"Total nitrogen concentration in fine earth fraction (estimated 0-15cm profile stock: {stock_str}). Note: SoilGrids reports Total N, not available mineral N."
        n_source = soil_res["data_transparency"].get("nitrogen", "ISRIC SoilGrids 2.0 (Total N concentration)")
    else:
        n_name = "Total Nitrogen"
        n_unit = "cg/kg"
        n_rating = "Unavailable"
        n_pct = None
        n_interp = "Soil nitrogen data unavailable."
        n_source = "Data Unavailable"

    if is_lab and phosphorus_val is not None:
        p_name = "Available Phosphorus"
        p_unit = "kg/ha"
        if phosphorus_val < 23.0:
            p_rating = "Low"
            p_interp = f"Direct laboratory chemical extraction ({phosphorus_val} kg/ha P2O5 equivalent). ICAR rating: Low (<23 kg/ha P2O5); +25% fertilizer P boost applies."
        elif phosphorus_val <= 56.0:
            p_rating = "Moderate"
            p_interp = f"Direct laboratory chemical extraction ({phosphorus_val} kg/ha P2O5 equivalent). ICAR rating: Medium (23-56 kg/ha P2O5); standard basal P dose applies."
        else:
            p_rating = "High"
            p_interp = f"Direct laboratory chemical extraction ({phosphorus_val} kg/ha P2O5 equivalent). ICAR rating: High (>56 kg/ha P2O5); -25% fertilizer P reduction applies."
        p_pct = min(99.0, max(10.0, round((phosphorus_val / 56.0) * 100.0, 1)))
        p_source = soil_res["data_transparency"].get("phosphorus", "Laboratory Soil Health Card")
    elif data_origin == "wosis_context_profile":
        p_name = "Available Phosphorus"
        p_unit = "kg/ha"
        p_rating = "Unavailable"
        p_pct = None
        p_interp = "Data Unavailable: Plant-available phosphorus requires accredited laboratory soil testing (Olsen 0.5M NaHCO3 or Bray P). WoSIS profile provides Total N and texture, not available P."
        p_source = soil_res["data_transparency"].get("phosphorus", "Laboratory Testing Required (ISRIC WoSIS does not measure available P)")
    else:
        p_name = "Available Phosphorus"
        p_unit = "kg/ha"
        if phosphorus_val is not None:
            p_rating = "Fallback"
            p_pct = None
            p_interp = "Fallback: representative phosphorus baseline (~45 mg/kg) used because no laboratory phosphorus measurement is available."
            p_source = soil_res["data_transparency"].get("phosphorus", "Fallback phosphorus baseline")
        else:
            p_rating = "Unavailable"
            p_pct = None
            p_interp = "Data Unavailable: Plant-available phosphorus requires accredited laboratory soil testing (Olsen 0.5M NaHCO3 or Bray P). ISRIC SoilGrids does not predict plant-available phosphorus."
            p_source = soil_res["data_transparency"].get("phosphorus", "Laboratory Testing Required (ISRIC SoilGrids does not measure available P)")

    if is_lab and potassium_val is not None:
        k_name = "Available Potassium"
        k_unit = "kg/ha"
        if potassium_val < 140.0:
            k_rating = "Low"
            k_interp = f"Direct laboratory chemical extraction ({potassium_val} kg/ha K2O equivalent). ICAR rating: Low (<140 kg/ha K2O); +25% fertilizer K boost applies."
        elif potassium_val <= 336.0:
            k_rating = "Moderate"
            k_interp = f"Direct laboratory chemical extraction ({potassium_val} kg/ha K2O equivalent). ICAR rating: Medium (140-336 kg/ha K2O); standard basal K dose applies."
        else:
            k_rating = "High"
            k_interp = f"Direct laboratory chemical extraction ({potassium_val} kg/ha K2O equivalent). ICAR rating: High (>336 kg/ha K2O); -25% fertilizer K reduction applies."
        k_pct = min(99.0, max(10.0, round((potassium_val / 336.0) * 100.0, 1)))
        k_source = soil_res["data_transparency"].get("potassium", "Laboratory Soil Health Card")
    elif data_origin == "wosis_context_profile":
        k_name = "Available Potassium"
        k_unit = "kg/ha"
        k_rating = "Unavailable"
        k_pct = None
        k_interp = "Data Unavailable: Plant-available potassium requires accredited laboratory soil testing (neutral 1N NH4OAc). WoSIS profile does not measure exchangeable K."
        k_source = soil_res["data_transparency"].get("potassium", "Laboratory Testing Required (ISRIC WoSIS does not measure available K)")
    else:
        k_name = "Available Potassium"
        k_unit = "kg/ha"
        k_rating = "Unavailable"
        k_pct = None
        k_interp = "Data Unavailable: Plant-available potassium requires accredited laboratory soil testing (neutral 1N NH4OAc). ISRIC SoilGrids does not predict exchangeable potassium."
        k_source = soil_res["data_transparency"].get("potassium", "Laboratory Testing Required (ISRIC SoilGrids does not measure available K)")

    if om_val is not None:
        if om_val < 0.86:
            om_rating = "Low"
        elif om_val <= 1.29:
            om_rating = "Moderate"
        else:
            om_rating = "Optimal" if om_val <= 2.5 else "High"
        om_pct = min(99.0, max(10.0, round((om_val / 2.0) * 100.0, 1)))
        soc_equivalent = round(om_val / 1.724, 2)
        om_interp = f"Soil organic matter ({om_val}% SOM ~ {soc_equivalent}% SOC) via van Bemmelen ratio (1.724). ICAR benchmark: Low <0.86%, Medium 0.86-1.29%, High >1.29%."
    else:
        om_rating = "Unavailable"
        om_pct = None
        om_interp = "Soil organic carbon data unavailable."

    if is_lab and ec_val is not None:
        ec_name = "Salinity / Electrical Conductivity (EC)"
        ec_unit = "dS/m"
        ec_pct = round(min(99.0, (ec_val / 4.0) * 100.0), 1)
        ec_rating = "Non-Saline (Safe)" if ec_val < 1.5 else ("Moderate Salinity" if ec_val <= 4.0 else "High Salinity")
        ec_interp = f"Laboratory measurement: {ec_val} dS/m via 1:2 soil-water conductivity bridge."
        ec_source = soil_res["data_transparency"].get("ec_salinity", "Laboratory Soil Health Card")
    else:
        ec_name = "Salinity / Electrical Conductivity (EC)"
        ec_unit = "dS/m"
        ec_pct = None
        ec_rating = "Unavailable"
        ec_interp = "Data Unavailable: Soil salinity / Electrical Conductivity (EC) requires laboratory 1:2 conductivity bridge measurement. Solid-phase CEC cannot be substituted."
        ec_source = soil_res["data_transparency"].get("ec_salinity", "Laboratory Testing Required (ISRIC SoilGrids does not measure solution EC)")

    moist_pct = min(99.0, max(5.0, round(moisture_val, 1))) if moisture_val is not None else None
    moist_rating = "Optimal" if moist_pct and 20 <= moist_pct <= 35 else ("Excess / Wet" if moist_pct and moist_pct > 35 else ("Dry" if moist_pct else "Unavailable"))

    ph_rating = "Neutral (Optimal)" if ph_val and 6.0 <= ph_val <= 7.5 else ("Acidic" if ph_val and ph_val < 6.0 else ("Alkaline" if ph_val else "Unavailable"))

    zn_val = soil_res.get("available_zinc")
    if is_lab and zn_val is not None:
        zn_rating = "Deficient" if zn_val < 0.80 else "Sufficient"
        zn_pct = min(99.0, max(10.0, round((zn_val / 1.5) * 100.0, 1)))
        zn_interp = f"Laboratory DTPA extractable zinc: {zn_val} mg/kg. ICAR critical threshold: 0.80 mg/kg."
        zn_source = soil_res["data_transparency"].get("available_zinc", "Laboratory Soil Health Card (DTPA method)")
    else:
        zn_rating = "Unavailable"
        zn_pct = None
        zn_interp = "Data Unavailable: Available zinc requires laboratory DTPA extraction. Remote sensing does not detect micronutrients."
        zn_source = "Laboratory Soil Testing Required (DTPA micronutrient method)"

    nutrients = {
        "nitrogen": NutrientItem(
            name=n_name,
            symbol="N",
            value=nitrogen_val,
            unit=n_unit,
            percentage=n_pct,
            rating=n_rating,
            interpretation=n_interp,
            data_source=n_source
        ),
        "phosphorus": NutrientItem(
            name=p_name,
            symbol="P",
            value=phosphorus_val,
            unit=p_unit,
            percentage=p_pct,
            rating=p_rating,
            interpretation=p_interp,
            data_source=p_source
        ),
        "potassium": NutrientItem(
            name=k_name,
            symbol="K",
            value=potassium_val,
            unit=k_unit,
            percentage=k_pct,
            rating=k_rating,
            interpretation=k_interp,
            data_source=k_source
        ),
        "organic_carbon": NutrientItem(
            name="Organic Matter (SOM)" if data_origin != "regional_benchmark_profile" else "Organic Matter (Regional Baseline)",
            symbol="SOM",
            value=om_val,
            unit="%",
            percentage=om_pct,
            rating=om_rating,
            interpretation=om_interp,
            data_source=soil_res["data_transparency"].get(
                "organic_matter",
                "Regional Benchmark SOM estimate" if data_origin == "regional_benchmark_profile" else "ISRIC SoilGrids 2.0 SOC via van Bemmelen ratio"
            )
        ),
        "moisture": NutrientItem(
            name="Soil Moisture",
            symbol="H2O",
            value=moisture_val,
            unit="Vol. %",
            percentage=moist_pct,
            rating=moist_rating,
            interpretation="Volumetric water content in the active root zone (0-9cm depth).",
            data_source=soil_res["data_transparency"].get("soil_moisture", "Open-Meteo Land Surface ECMWF/GFS Model")
        ),
        "ph": NutrientItem(
            name="Soil pH (H2O)" if data_origin != "regional_benchmark_profile" else "Soil pH (Regional Baseline)",
            symbol="pH",
            value=ph_val,
            unit="pH scale",
            percentage=round(min(99.0, (ph_val / 14.0) * 100.0), 1) if ph_val is not None else None,
            rating=ph_rating,
            interpretation=f"pH {ph_val}: Optimal nutrient availability range (6.0 - 7.5)." if ph_val and 6.0 <= ph_val <= 7.5 else (f"pH {ph_val}: Chemical amendment suggested to balance solubility." if ph_val else "Soil pH unavailable."),
            data_source=soil_res["data_transparency"].get(
                "soil_ph",
                "Regional Benchmark pH estimate" if data_origin == "regional_benchmark_profile" else "ISRIC SoilGrids 2.0 (pH in H2O 0-15cm)"
            )
        ),
        "salinity": NutrientItem(
            name=ec_name,
            symbol="EC",
            value=ec_val if is_lab else None,
            unit=ec_unit,
            percentage=ec_pct,
            rating=ec_rating,
            interpretation=ec_interp,
            data_source=ec_source
        ),
        "zinc": NutrientItem(
            name="Available Zinc (DTPA)",
            symbol="Zn",
            value=zn_val if is_lab else None,
            unit="mg/kg",
            percentage=zn_pct,
            rating=zn_rating,
            interpretation=zn_interp,
            data_source=zn_source
        )
    }

    # 5. Crop Recommendations based on detected soil
    live_context_available = (
        req.live_sar_flood_percentage is not None
        or req.live_smap_soil_moisture_m3_m3 is not None
        or active_live_hazard
    )
    crop_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=moisture_val,
        soil_ph=ph_val,
        nitrogen=nitrogen_val,
        flood_pct=req.live_sar_flood_percentage,
        ec_salinity=ec_val,
        soil_condition=soil_res["soil_condition_category"],
        available_nitrogen=soil_res.get("available_nitrogen"),
        available_phosphorus=soil_res.get("phosphorus"),
        available_potassium=soil_res.get("potassium"),
        organic_matter=soil_res.get("organic_matter"),
        data_origin=soil_res.get("data_origin", "modeled"),
        clay_percent=soil_res.get("clay_percent"),
        season=req.season,
        region_or_state=req.region_or_state or location_name,
        available_zinc=soil_res.get("available_zinc"),
        anomaly_triggers=req.live_anomaly_triggers,
    )

    recs_out = []
    for c in crop_res["recommended_crops"]:
        recs_out.append(CropRecommendationOut(
            crop_name=c["crop_name"],
            suitability_score=c["suitability_score"],
            is_recommended=True,
            reason=c["reason"],
            required_soil_condition=c.get("required_soil_condition"),
            water_requirement=c.get("water_requirement"),
            recovery_compatibility=c.get("recovery_compatibility"),
            important_precautions=c.get("important_precautions"),
            expected_growing_conditions=c.get("expected_growing_conditions"),
            confidence_level=c.get("confidence_level", "Moderate"),
            evaluation_basis=c.get("evaluation_basis", "Modeled Telemetry"),
            regional_suitability_status=c.get("regional_suitability_status", "Verified / Universal Restorative")
        ))

    avoid_out = [
        CropRecommendationOut(
            crop_name=a["crop_name"],
            suitability_score=a["suitability_score"],
            is_recommended=False,
            reason=a["reason"],
            required_soil_condition=a.get("required_soil_condition"),
            water_requirement=a.get("water_requirement"),
            important_precautions=a.get("important_precautions"),
            confidence_level=a.get("confidence_level", "Moderate"),
            evaluation_basis=a.get("evaluation_basis", "Modeled Telemetry"),
            regional_suitability_status=a.get("regional_suitability_status", "Verified / Universal Restorative")
        )
        for a in crop_res["crops_to_avoid"]
    ]

    ferts_out = [FertilizerRecommendationOut.model_validate(f) for f in crop_res["fertilizers"]]
    risks_out = [DiseaseRiskOut.model_validate(r) for r in crop_res["disease_risks"]]

    # 6. Database persistence (if save_to_field is True or field_id provided)
    saved_field_id = req.field_id
    saved_analysis_id = None

    if req.save_to_field and current_user:
        if not saved_field_id:
            # Create field
            new_field = Field(
                user_id=current_user.id,
                name=req.field_name or f"Field at {location_name.split(',')[0]}",
                location_name=location_name,
                latitude=req.latitude,
                longitude=req.longitude,
                boundary_geojson=json.dumps(req.boundary_geojson) if isinstance(req.boundary_geojson, (dict, list)) else req.boundary_geojson,
                area_hectares=req.area_hectares or 1.0
            )
            db.add(new_field)
            db.commit()
            db.refresh(new_field)
            saved_field_id = new_field.id

        # Create FieldAnalysis
        db_analysis = FieldAnalysis(
            user_id=current_user.id,
            field_id=saved_field_id,
            analysis_type="interactive_map",
            flood_status=(
                "Model Confirmed"
                if req.live_sar_flood_percentage is not None
                else "Data Unavailable"
            ),
            flood_percentage=req.live_sar_flood_percentage,
            non_flooded_percentage=(
                100.0 - req.live_sar_flood_percentage
                if req.live_sar_flood_percentage is not None
                else None
            ),
            permanent_water_percentage=None,
            agricultural_land_percentage=None,
            built_up_percentage=None,
            soil_moisture=moisture_val,
            soil_ph=ph_val,
            nitrogen=nitrogen_val,
            phosphorus=phosphorus_val,
            potassium=potassium_val,
            organic_matter=om_val,
            ec_salinity=ec_val,
            soil_condition_category=soil_res["soil_condition_category"],
            soil_condition_reasons=json.dumps(soil_res["soil_condition_reasons"]),
            recovery_days_min=soil_res["recovery_days_min"],
            recovery_days_max=soil_res["recovery_days_max"],
            waiting_period_summary=soil_res["waiting_period_summary"],
            pre_planting_checklist=json.dumps(soil_res["pre_planting_checklist"]),
            drainage_recommendations=json.dumps(crop_res.get("drainage_recommendations", [])),
            fertility_restoration=json.dumps(crop_res["fertility_restoration"]),
            data_transparency_json=json.dumps(soil_res["data_transparency"])
        )
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        saved_analysis_id = db_analysis.id

        # Persist crop recommendations
        for cr in recs_out:
            db.add(CropRecommendation(
                analysis_id=db_analysis.id,
                crop_name=cr.crop_name,
                suitability_score=cr.suitability_score,
                is_recommended=True,
                reason=cr.reason,
                required_soil_condition=cr.required_soil_condition,
                water_requirement=cr.water_requirement,
                important_precautions=cr.important_precautions
            ))
        db.commit()

    return LandAnalysisResponse(
        soil_data_available=True,
        message=(
            "Soil parameters and crop recommendations evaluated using live polygon SAR/SMAP context."
            if live_context_available
            else crop_res["disclaimer"]
        ),
        latitude=req.latitude,
        longitude=req.longitude,
        location_name=location_name,
        area_hectares=req.area_hectares or 1.0,
        boundary_geojson=req.boundary_geojson,
        soil_condition_category=soil_res["soil_condition_category"],
        soil_condition_reasons=soil_res["soil_condition_reasons"],
        nutrients=nutrients,
        recommended_crops=recs_out,
        crops_to_avoid=avoid_out,
        fertilizers=ferts_out,
        disease_risks=risks_out,
        recovery_days_min=soil_res["recovery_days_min"],
        recovery_days_max=soil_res["recovery_days_max"],
        waiting_period_summary=soil_res["waiting_period_summary"],
        data_transparency=soil_res["data_transparency"],
        is_building=False,
        land_category="Agricultural Farmland / Open Soil",
        can_cultivate=True,
        warning_message=None,
        evaluation_metadata={
            **(crop_res.get("evaluation_metadata") or {}),
            "live_polygon_context_available": live_context_available,
            "live_sar_flood_percentage": req.live_sar_flood_percentage,
            "live_smap_soil_moisture_m3_m3": req.live_smap_soil_moisture_m3_m3,
            "live_anomaly_triggers": req.live_anomaly_triggers or {},
            "coordinates": {"latitude": req.latitude, "longitude": req.longitude},
        },
        catalog_scope_disclosure=(
            "Specialized Post-Flood & Restorative Cropping Catalog (10 Crops). "
            "Not a comprehensive all-India crop catalog. Major regional staples (Wheat, Cotton, Sugarcane) are not modeled."
        ),
        analysis_id=saved_analysis_id,
        field_id=saved_field_id
    )
