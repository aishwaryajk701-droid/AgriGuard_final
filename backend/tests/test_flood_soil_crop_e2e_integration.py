import pytest
from app.services.crop_recommender import CropRecommenderEngine
from app.services.soil_service import SoilService

def test_flooded_vs_non_flooded_crop_scoring():
    """
    Test 1: Verify that flood inundation genuinely alters recommendations:
    - Under 35% flood inundation: sensitive crops (Maize, Soybean, Groundnut) must be rejected.
    - Flood-tolerant crops (Submergence Rice, Sesbania) remain suitable.
    """
    # 1. Flooded scenario (35% inundation, saturated soil)
    flooded_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=42.0,
        soil_ph=6.8,
        nitrogen=160.0,
        flood_pct=35.0,
        ec_salinity=0.5,
        soil_condition="Clay Loam",
        season="Kharif",
        region_or_state="Krishna, Andhra Pradesh"
    )

    flooded_rec_names = [c["crop_name"] for c in flooded_res["recommended_crops"]]
    flooded_avoid_names = [c["crop_name"] for c in flooded_res["crops_to_avoid"]]

    # Under 35% flood: Submergence Rice and Sesbania MUST be recommended
    assert "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)" in flooded_rec_names
    assert "Sesbania / Dhaincha (Green Manure Restorative Crop)" in flooded_rec_names

    # Sensitive crops MUST be in avoid list
    assert "Maize / Corn (Short-duration hybrid)" in flooded_avoid_names
    assert "Soybean" in flooded_avoid_names
    assert "Groundnut / Peanut" in flooded_avoid_names

    # Verify explanation mentions flood hypoxia
    maize_avoid = next(c for c in flooded_res["crops_to_avoid"] if "Maize" in c["crop_name"])
    assert "flood inundation" in maize_avoid["reason"].lower() or "hypoxia" in maize_avoid["reason"].lower() or "standing water" in maize_avoid["reason"].lower()

    # 2. Non-flooded scenario (0% inundation, well-drained loam)
    unflooded_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=6.8,
        nitrogen=160.0,
        flood_pct=0.0,
        ec_salinity=0.5,
        soil_condition="Sandy Loam",
        season="Kharif",
        region_or_state="Anantapur, Andhra Pradesh"
    )

    unflooded_rec_names = [c["crop_name"] for c in unflooded_res["recommended_crops"]]
    unflooded_avoid_names = [c["crop_name"] for c in unflooded_res["crops_to_avoid"]]

    # Groundnut and pulses should be recommended in dry friable sandy loam
    assert "Groundnut / Peanut" in unflooded_rec_names
    # Submergence rice should be avoided on rainfed upland / well-drained light soil without flooding
    assert "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)" in unflooded_avoid_names


def test_moderate_flood_waterlogging_sensitivity():
    """
    Test 2: Moderate flood (12% inundation):
    - Maize and Soybean suffer acute hypoxia and are rejected.
    - Groundnut pegging is impeded and rejected.
    - Drainage recommendations and disease risks adapt to waterlogging.
    """
    res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=30.0,
        soil_ph=6.5,
        nitrogen=150.0,
        flood_pct=12.0,
        ec_salinity=0.4,
        soil_condition="Loam",
        season="Kharif",
        region_or_state="Gorakhpur, Uttar Pradesh"
    )

    avoid_crops = {c["crop_name"]: c["reason"] for c in res["crops_to_avoid"]}

    assert "Maize / Corn (Short-duration hybrid)" in avoid_crops
    assert "Soybean" in avoid_crops
    assert "Groundnut / Peanut" in avoid_crops
    assert "Waterlogging & Hypoxia Sensitivity" in avoid_crops["Maize / Corn (Short-duration hybrid)"]

    # Drainage recommendations must address surface water
    drainage = res["drainage_recommendations"]
    assert len(drainage) > 0
    assert any("drainage" in d.lower() or "trench" in d.lower() for d in drainage)

    # Disease risks must include damping-off or root rot
    diseases = [d["disease_name"] for d in res["disease_risks"]]
    assert any("damping-off" in d.lower() or "root rot" in d.lower() for d in diseases)


def test_salinity_stress_differentiation():
    """
    Test 3: Electrical Conductivity (EC Salinity) impact:
    - At EC 3.5 dS/m: sensitive crops (Moong, Urad, Groundnut) fail with osmotic stress.
    - High-salinity tolerant crops (Mustard, Sesbania) survive.
    """
    res_saline = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=7.2,
        nitrogen=150.0,
        flood_pct=0.0,
        ec_salinity=3.5,
        soil_condition="Sandy Loam",
        season="Rabi",
        region_or_state="Hisar, Haryana"
    )

    rec_names = [c["crop_name"] for c in res_saline["recommended_crops"]]
    avoid_crops = {c["crop_name"]: c["reason"] for c in res_saline["crops_to_avoid"]}

    assert "Mustard / Rapeseed (Oilseed)" in rec_names
    assert "Green Gram / Moong (Short Duration Catch Crop)" in avoid_crops
    assert "salinity" in avoid_crops["Green Gram / Moong (Short Duration Catch Crop)"].lower()


def test_soil_ph_acidic_vs_alkaline():
    """
    Test 4: Soil pH boundary enforcement:
    - Strongly acidic (pH 4.8): Rice and Sesbania survive (with liming advisory); pulses/maize rejected.
    - Alkaline (pH 8.1 in Haryana): Mustard thrives (max_ph 8.3); pulses/maize in non-calcareous soil rejected.
    """
    # Acidic scenario
    res_acid = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=35.0,
        soil_ph=4.8,
        nitrogen=160.0,
        flood_pct=5.0,
        ec_salinity=0.5,
        soil_condition="Clay",
        season="Rabi",
        region_or_state="Alappuzha, Kerala"
    )
    acid_recs = [c["crop_name"] for c in res_acid["recommended_crops"]]
    assert "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)" in acid_recs

    # Alkaline scenario
    res_alkaline = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=20.0,
        soil_ph=8.1,
        nitrogen=150.0,
        flood_pct=0.0,
        ec_salinity=0.6,
        soil_condition="Sandy Loam",
        season="Rabi",
        region_or_state="Hisar, Haryana"
    )
    alkaline_recs = [c["crop_name"] for c in res_alkaline["recommended_crops"]]
    assert "Mustard / Rapeseed (Oilseed)" in alkaline_recs


def test_soil_texture_physical_constraints():
    """
    Test 5: Soil texture physical impedance:
    - Heavy Vertisol (>35% clay): Groundnut pegging impedance rejection.
    - Finger Millet shrink-swell root shear rejection.
    """
    res_vertisol = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=24.0,
        soil_ph=7.5,
        nitrogen=150.0,
        flood_pct=0.0,
        ec_salinity=0.4,
        soil_condition="Heavy Deep Vertisol (Black Cotton)",
        clay_percent=42.0,
        season="Kharif",
        region_or_state="Dharwad, Karnataka"
    )

    avoid_crops = {c["crop_name"]: c["reason"] for c in res_vertisol["crops_to_avoid"]}
    assert "Groundnut / Peanut" in avoid_crops
    assert "Finger Millet / Ragi" in avoid_crops
    assert "peg" in avoid_crops["Groundnut / Peanut"].lower()
    assert "root shear" in avoid_crops["Finger Millet / Ragi"].lower()


def test_seasonal_and_regional_cold_winter_exclusions():
    """
    Test 6: Regional & seasonal agro-climatic rules:
    - Indo-Gangetic Rabi (Pantnagar/UP): warm-season pulses (Urad/Moong) rejected for winter chilling (<10°C).
    - Mustard in Peninsular South: rejected due to warm tropical winter preventing pod fill.
    """
    # North India cold Rabi
    res_north_rabi = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=7.0,
        nitrogen=150.0,
        flood_pct=0.0,
        ec_salinity=0.4,
        soil_condition="Alluvial Silt Loam",
        season="Rabi",
        region_or_state="Pantnagar, Uttarakhand"
    )
    avoid_north = {c["crop_name"]: c["reason"] for c in res_north_rabi["crops_to_avoid"]}
    assert "Black Gram / Urad (Residual Moisture Pulses)" in avoid_north
    assert "chilling" in avoid_north["Black Gram / Urad (Residual Moisture Pulses)"].lower()

    # South India warm Rabi
    res_south_rabi = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=7.0,
        nitrogen=150.0,
        flood_pct=0.0,
        ec_salinity=0.4,
        soil_condition="Red Sandy Loam",
        season="Rabi",
        region_or_state="Coimbatore, Tamil Nadu"
    )
    avoid_south = {c["crop_name"]: c["reason"] for c in res_south_rabi["crops_to_avoid"]}
    assert "Mustard / Rapeseed (Oilseed)" in avoid_south
    assert "tropical peninsular" in avoid_south["Mustard / Rapeseed (Oilseed)"].lower()


def test_missing_and_failed_satellite_telemetry_handling():
    """
    Test 7: Transparent handling of missing/failed flood and soil telemetry:
    - Case A: When both satellite processing fails (DATA_UNAVAILABLE / PROCESSING_FAILED) and soil telemetry is absent:
      Engine refuses to fabricate recommendations and returns empty lists with explicit transparency disclaimer.
    - Case B: When partial soil telemetry is present but satellite failed / missing:
      Score is capped at 65%, confidence is downgraded to 'Provisional / Low Telemetry', and unmeasured variables are surfaced.
    """
    # Case A: Complete telemetry failure
    res_failed = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="DATA_UNAVAILABLE",
        soil_condition="Unverified"
    )
    assert len(res_failed["recommended_crops"]) == 0
    assert len(res_failed["crops_to_avoid"]) == 0
    assert "cannot be produced" in res_failed["disclaimer"].lower()

    # Case B: Partial telemetry (moisture & pH only, satellite missing)
    res_partial = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=22.0,
        soil_ph=6.8,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="DATA_UNAVAILABLE",
        soil_condition="Loam",
        season="Kharif",
        region_or_state="Unknown Region"
    )
    meta = res_partial["evaluation_metadata"]
    assert meta["confidence_level"] == "Provisional / Low Telemetry"
    assert meta["score_cap"] <= 65.0
    assert "ec_salinity" in meta["missing_variables"]
    assert "nitrogen" in meta["missing_variables"]
