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
        flood_status=flood_status
    )

    # 4. Generate Crop & Fertilizer recommendations
    crop_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=soil_res["soil_moisture"],
        soil_ph=soil_res["soil_ph"],
        nitrogen=soil_res["nitrogen"],
        flood_pct=observed_flood_pct,
        ec_salinity=soil_res["ec_salinity"],
        soil_condition=soil_res["soil_condition_category"]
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

    # 2. Run real soil analysis via SoilService
    soil_res = SoilService.analyze_soil_after_flood(
        lat=req.latitude,
        lon=req.longitude,
        flood_percentage=0.0,
        flood_status="None"
    )

    # 3. Handle data availability
    # Use genuine values from SoilService
    ph_val = soil_res.get("soil_ph")
    moisture_val = soil_res.get("soil_moisture")
    nitrogen_val = soil_res.get("nitrogen")
    phosphorus_val = soil_res.get("phosphorus")
    potassium_val = soil_res.get("potassium")
    om_val = soil_res.get("organic_matter")
    ec_val = soil_res.get("ec_salinity")

    # If key chemical telemetry is missing from remote sensing, mark soil_data_available
    has_any_real_data = any(v is not None for v in [ph_val, moisture_val, nitrogen_val, om_val])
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

    # 4. Compute chemical & nutrient percentages
    # Standard agronomic reference targets for healthy arable soil:
    # Total N: target ~ 150 cg/kg fine earth (concentration)
    # P: target ~ 30 kg/ha
    # K: target ~ 250 kg/ha
    # SOC / Organic Matter: target ~ 2.0%
    def get_rating(pct):
        if pct is None: return "Unavailable"
        if pct < 35: return "Low"
        if pct < 65: return "Moderate"
        if pct <= 85: return "Optimal"
        return "High"

    n_pct = min(99.0, max(15.0, round((nitrogen_val / 150.0) * 100.0, 1))) if nitrogen_val is not None else None
    p_pct = min(99.0, max(15.0, round((phosphorus_val / 30.0) * 100.0, 1))) if phosphorus_val is not None else None
    k_pct = min(99.0, max(15.0, round((potassium_val / 250.0) * 100.0, 1))) if potassium_val is not None else None
    om_pct = min(99.0, max(10.0, round((om_val / 2.0) * 100.0, 1))) if om_val is not None else None
    moist_pct = min(99.0, max(5.0, round(moisture_val, 1))) if moisture_val is not None else None

    stock_str = f"{soil_res.get('total_nitrogen_stock_kg_ha')} kg/ha" if soil_res.get('total_nitrogen_stock_kg_ha') is not None else "N/A"
    nutrients = {
        "nitrogen": NutrientItem(
            name="Total Nitrogen",
            symbol="N",
            value=nitrogen_val,
            unit="cg/kg",
            percentage=n_pct,
            rating=get_rating(n_pct),
            interpretation=f"Total nitrogen concentration in fine earth fraction (estimated 0-15cm profile stock: {stock_str}).",
            data_source=soil_res["data_transparency"].get("nitrogen", "ISRIC SoilGrids 2.0")
        ),
        "phosphorus": NutrientItem(
            name="Phosphorus",
            symbol="P",
            value=phosphorus_val,
            unit="kg/ha",
            percentage=p_pct,
            rating=get_rating(p_pct),
            interpretation="Stimulates early root branching, nodulation, and grain filling.",
            data_source=soil_res["data_transparency"].get("phosphorus", "Soil Texture & Parent Material Model")
        ),
        "potassium": NutrientItem(
            name="Potassium",
            symbol="K",
            value=potassium_val,
            unit="kg/ha",
            percentage=k_pct,
            rating=get_rating(k_pct),
            interpretation="Regulates plant stomatal conductance, water stress, and disease defense.",
            data_source=soil_res["data_transparency"].get("potassium", "Cation Exchange Capacity Model")
        ),
        "organic_carbon": NutrientItem(
            name="Organic Matter (SOC)",
            symbol="SOC",
            value=om_val,
            unit="%",
            percentage=om_pct,
            rating=get_rating(om_pct),
            interpretation="Soil humus reservoir enhancing moisture retention and crumb tilth.",
            data_source=soil_res["data_transparency"].get("organic_matter", "ISRIC SoilGrids 2.0 van Bemmelen ratio")
        ),
        "moisture": NutrientItem(
            name="Soil Moisture",
            symbol="H2O",
            value=moisture_val,
            unit="Vol. %",
            percentage=moist_pct,
            rating="Optimal" if moist_pct and 20 <= moist_pct <= 35 else ("Excess / Wet" if moist_pct and moist_pct > 35 else ("Dry" if moist_pct else "Unavailable")),
            interpretation="Volumetric water content in the active root rhizosphere.",
            data_source=soil_res["data_transparency"].get("soil_moisture", "Open-Meteo Land Surface ECMWF")
        ),
        "ph": NutrientItem(
            name="Soil pH",
            symbol="pH",
            value=ph_val,
            unit="pH scale",
            percentage=round(min(99.0, (ph_val / 14.0) * 100.0), 1) if ph_val is not None else None,
            rating="Neutral (Optimal)" if ph_val and 6.0 <= ph_val <= 7.5 else ("Acidic" if ph_val and ph_val < 6.0 else ("Alkaline" if ph_val else "Unavailable")),
            interpretation=f"pH {ph_val}: Optimal nutrient availability range (6.0 - 7.5)." if ph_val and 6.0 <= ph_val <= 7.5 else (f"pH {ph_val}: Chemical amendment suggested to balance solubility." if ph_val else "Soil pH unavailable."),
            data_source=soil_res["data_transparency"].get("soil_ph", "ISRIC SoilGrids 2.0 (pH in H2O)")
        ),
        "salinity": NutrientItem(
            name="Salinity / EC",
            symbol="EC",
            value=ec_val,
            unit="dS/m",
            percentage=round(min(99.0, (ec_val / 4.0) * 100.0), 1) if ec_val is not None else None,
            rating="Non-Saline (Safe)" if ec_val and ec_val < 1.5 else ("Moderate Salinity" if ec_val else "Unavailable"),
            interpretation="Electrical conductivity within permissible thresholds for sensitive crops.",
            data_source=soil_res["data_transparency"].get("ec_salinity", "ISRIC Cation Exchange Model")
        )
    }

    # 5. Crop Recommendations based on detected soil
    crop_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=moisture_val,
        soil_ph=ph_val,
        nitrogen=nitrogen_val,
        flood_pct=0.0,
        ec_salinity=ec_val,
        soil_condition=soil_res["soil_condition_category"]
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
            expected_growing_conditions=c.get("expected_growing_conditions") or "Optimal for local season with standard irrigation and light weeding."
        ))

    avoid_out = [
        CropRecommendationOut(
            crop_name=a["crop_name"],
            suitability_score=a["suitability_score"],
            is_recommended=False,
            reason=a["reason"],
            required_soil_condition=a.get("required_soil_condition"),
            water_requirement=a.get("water_requirement"),
            important_precautions=a.get("important_precautions")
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
            flood_status="None",
            flood_percentage=0.0,
            non_flooded_percentage=100.0,
            permanent_water_percentage=0.0,
            agricultural_land_percentage=100.0,
            built_up_percentage=0.0,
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
            drainage_recommendations=json.dumps(crop_res["drainage_recommendations"]),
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
        message="Soil parameters successfully analyzed from remote sensing and global soil telemetry.",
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
        analysis_id=saved_analysis_id,
        field_id=saved_field_id
    )
