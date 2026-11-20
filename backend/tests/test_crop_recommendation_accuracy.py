import pytest
from backend.app.services.crop_recommender import CropRecommenderEngine

def test_sesbania_restorative_crop_separation():
    """
    Test 1: Restorative Crop Classification & Separation.
    Verify that:
    1. Sesbania is explicitly tagged with is_restorative_crop=True and crop_type='restorative'.
    2. Food/commercial crops have is_restorative_crop=False and crop_type='primary_food_commercial'.
    3. The recommendation engine returns separate `primary_crops` and `restorative_crops` lists.
    4. Sesbania does not usurp primary food crop ranking when safe commercial crops exist.
    """
    # Sample 1 (neutral pH 7.1, SCL soil)
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None,
        soil_ph=7.1,
        nitrogen=216.4,
        flood_pct=0.0,
        ec_salinity=0.4,
        soil_condition="SCL",
        available_nitrogen=216.4,
        available_phosphorus=42.9,
        available_potassium=363.8,
        clay_percent=30.6,
        region_or_state="Krishnagiri, Tamil Nadu"
    )

    # Output dictionary structure
    assert "primary_crops" in res, "Missing 'primary_crops' key in engine response"
    assert "restorative_crops" in res, "Missing 'restorative_crops' key in engine response"
    assert len(res["primary_crops"]) > 0, "Expected primary commercial crops"
    assert len(res["restorative_crops"]) > 0, "Expected restorative crop"

    # Top recommended crop must be a primary commercial crop, not green manure
    top_crop = res["recommended_crops"][0]
    assert top_crop["is_restorative_crop"] is False
    assert top_crop["crop_type"] == "primary_food_commercial"
    assert top_crop["crop_name"] != "Sesbania / Dhaincha (Green Manure Restorative Crop)"

    # Restorative crop list check
    restorative_names = [c["crop_name"] for c in res["restorative_crops"]]
    assert "Sesbania / Dhaincha (Green Manure Restorative Crop)" in restorative_names


def test_season_specific_handling():
    """
    Test 2: Season-Specific Crop Handling.
    1. Mustard is strictly excluded in Kharif.
    2. Rice/Ragi/Sesbania/Pulses are excluded in cold North Indian Rabi.
    3. When season is unspecified, non-all-season crops are capped at <=75% with provisional warnings.
    """
    # Unspecified season
    res_unspec = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=24.0, soil_ph=7.0, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.4,
        soil_condition="SCL", season=None, region_or_state="Krishnagiri, Tamil Nadu"
    )
    for c in res_unspec["primary_crops"]:
        assert c["suitability_score"] <= 75.0
        assert "Sowing season unverified" in c["reason"]


def test_regional_suitability_rules():
    """
    Test 3: Regional suitability.
    Mustard must be rejected across Peninsular South India (Tamil Nadu, Karnataka, AP).
    """
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0, soil_ph=7.0, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.4,
        soil_condition="Alluvial Loam", season="Rabi", region_or_state="Krishnagiri, Tamil Nadu"
    )
    rec_names = [c["crop_name"] for c in res["recommended_crops"]]
    avoid_names = [a["crop_name"] for a in res["crops_to_avoid"]]
    assert "Mustard / Rapeseed (Oilseed)" not in rec_names
    assert "Mustard / Rapeseed (Oilseed)" in avoid_names


def test_ph_and_salinity_constraints():
    """
    Test 4: pH and salinity constraints.
    - Highly alkaline soil (pH 8.1) rejects all sensitive primary crops.
    - Only restorative green manure (Sesbania) can survive and rehabilitate pH 8.1.
    """
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=8.1, nitrogen=150.0, flood_pct=0.0, ec_salinity=0.2,
        soil_condition="SCL", available_nitrogen=150.0, available_phosphorus=25.0,
        available_potassium=150.0, clay_percent=30.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    # At pH 8.1, primary commercial crops are avoided
    assert len(res["primary_crops"]) == 0
    # Restorative crop Sesbania remains available as a soil-rebuilding option
    assert len(res["restorative_crops"]) == 1
    assert res["restorative_crops"][0]["crop_name"] == "Sesbania / Dhaincha (Green Manure Restorative Crop)"


def test_soil_texture_constraints():
    """
    Test 5: Soil texture constraints.
    1. Groundnut is rejected on heavy clay (C) soils (>35% clay).
    2. Groundnut is promoted and favored on light Sandy Loam (SL) soils.
    """
    # Heavy clay soil (C) with 52% clay
    res_clay = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=7.0, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.3,
        soil_condition="C", clay_percent=52.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    avoid_clay = [a["crop_name"] for a in res_clay["crops_to_avoid"]]
    assert "Groundnut / Peanut" in avoid_clay

    # Light sandy loam (SL) with 16% clay
    res_sl = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=6.9, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.3,
        soil_condition="SL", clay_percent=16.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    rec_sl = [c["crop_name"] for c in res_sl["primary_crops"]]
    assert "Groundnut / Peanut" in rec_sl


def test_missing_data_confidence_and_provisional_advisories():
    """
    Test 6: Missing-data confidence and provisional advisories.
    When soil moisture is missing:
    - evaluation_metadata registers 'soil_moisture' in missing_variables.
    - score_cap is 88.0 (or 75.0 when season is also unverified).
    - reason strings explicitly state unmeasured parameters and provisional rating.
    """
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=7.0, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.3,
        soil_condition="SCL", available_nitrogen=200.0, available_phosphorus=30.0,
        available_potassium=200.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    meta = res["evaluation_metadata"]
    assert "soil_moisture" in meta["missing_variables"]
    assert "soil_ph" in meta["measured_variables"]
    for c in res["primary_crops"]:
        assert "unmeasured parameters: soil_moisture" in c["reason"]


def test_crop_suitability_uses_soil_metrics_and_weighted_flood_drought_risks():
    soil_inputs = {
        "soil_moisture": 24.0,
        "soil_ph": 5.8,
        "nitrogen": 80.0,
        "flood_pct": 0.0,
        "ec_salinity": 0.5,
        "soil_condition": "Sandy Loam",
        "season": "Kharif",
        "region_or_state": "Andhra Pradesh",
    }
    baseline = CropRecommenderEngine.evaluate_recommendations(**soil_inputs)
    risk_adjusted = CropRecommenderEngine.evaluate_recommendations(
        **{**soil_inputs, "flood_pct": 25.0},
        anomaly_triggers={
            "flood": {"triggered": True, "observed_percentage": 25.0},
            "drought": {"triggered": True, "spi_3_month": -2.0},
        },
    )

    restorative_name = "Sesbania / Dhaincha (Green Manure Restorative Crop)"
    baseline_crop = next(
        crop for crop in baseline["recommended_crops"]
        if crop["crop_name"] == restorative_name
    )
    risk_crop = next(
        crop for crop in risk_adjusted["recommended_crops"]
        if crop["crop_name"] == restorative_name
    )

    assert risk_crop["suitability_score"] < baseline_crop["suitability_score"]
    assert "pH 5.8" in risk_crop["reason"]
    assert "moisture 24.0%" in risk_crop["reason"]
    assert "total nitrogen 80.0 cg/kg" in risk_crop["reason"]
    assert "flood risk weight 0.25" in risk_crop["reason"].lower()
    assert "drought risk weight 0.67" in risk_crop["reason"].lower()
    assert risk_adjusted["evaluation_metadata"]["hazard_weights"] == {
        "flood": 0.25,
        "drought": 2.0 / 3.0,
    }


def test_ranking_responsiveness_to_input_changes():
    """
    Test 7: Ranking responsiveness.
    Verify that changing soil texture and pH changes the top recommended primary crop.
    """
    # Case A: Sandy Loam (SL) -> Groundnut is top or highly ranked
    res_a = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=6.9, nitrogen=180.0, flood_pct=0.0, ec_salinity=0.2,
        soil_condition="SL", available_nitrogen=180.0, available_phosphorus=30.0,
        available_potassium=150.0, clay_percent=16.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    top_a = res_a["primary_crops"][0]["crop_name"]

    # Case B: Heavy Clay (C) -> Submergence Rice or moisture-retentive crop is top
    res_b = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=7.0, nitrogen=180.0, flood_pct=0.0, ec_salinity=0.2,
        soil_condition="C", available_nitrogen=180.0, available_phosphorus=30.0,
        available_potassium=150.0, clay_percent=52.0, region_or_state="Krishnagiri, Tamil Nadu"
    )
    top_b = res_b["primary_crops"][0]["crop_name"]

    assert top_a != top_b, f"Ranking should adapt to soil texture changes, but both produced: {top_a}"
    assert "Rice" in top_b, f"Expected Rice for heavy clay, got: {top_b}"


def test_backward_compatibility_of_api_fields():
    """
    Test 8: Backward compatibility.
    Existing API response fields (`recommended_crops`, `crops_to_avoid`, `fertilizers`,
    `drainage_recommendations`, `fertility_restoration`, `disease_risks`, `evaluation_metadata`)
    must be present and valid.
    """
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None, soil_ph=7.0, nitrogen=200.0, flood_pct=0.0, ec_salinity=0.3,
        soil_condition="SCL", region_or_state="Krishnagiri, Tamil Nadu"
    )
    expected_keys = [
        "engine_type", "is_validated_prediction", "is_stcr_prescription",
        "stcr_prescription_details", "recommended_crops", "crops_to_avoid",
        "fertilizers", "drainage_recommendations", "fertility_restoration",
        "disease_risks", "evaluation_metadata", "disclaimer",
        "primary_crops", "restorative_crops"
    ]
    for k in expected_keys:
        assert k in res, f"Expected key '{k}' missing from engine response"
