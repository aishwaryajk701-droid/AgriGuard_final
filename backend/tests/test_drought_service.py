import pytest
from app.services.drought_service import DroughtService

def test_vci_calculation():
    # Min NDVI = 0.15, Max NDVI = 0.78, mid NDVI = 0.465 -> VCI should be ~50%
    vci = DroughtService.calculate_vci(0.465, ndvi_min=0.15, ndvi_max=0.78)
    assert abs(vci - 50.0) < 1.0

    # Max NDVI should yield 100%
    assert DroughtService.calculate_vci(0.78, 0.15, 0.78) == 100.0

    # Below min NDVI should clip to 0%
    assert DroughtService.calculate_vci(0.10, 0.15, 0.78) == 0.0

def test_ndwi_calculation():
    # Positive hydration: NIR (0.50) > SWIR (0.20)
    ndwi = DroughtService.calculate_ndwi(0.50, 0.20)
    assert ndwi > 0.0
    assert abs(ndwi - (0.30 / 0.70)) < 0.01

def test_swdi_calculation():
    # At field capacity (0.32), SWDI should be 0.0
    swdi_fc = DroughtService.calculate_swdi(0.32, field_capacity=0.32, wilting_point=0.12)
    assert swdi_fc == 0.0

    # At wilting point (0.12), SWDI should be -10.0
    swdi_wp = DroughtService.calculate_swdi(0.12, field_capacity=0.32, wilting_point=0.12)
    assert swdi_wp == -10.0

def test_pai_calculation():
    # 50% rainfall deficit: observed 32.5mm vs normal 65.0mm -> -50%
    pai = DroughtService.calculate_precipitation_anomaly_index(32.5, normal_30d_mm=65.0)
    assert pai == -50.0

def test_generate_drought_observation_products():
    res = DroughtService.generate_drought_observation_products(16.5, 80.6, current_ndvi=0.60, soil_moisture_pct=26.0)
    assert "vci_percentage" in res
    assert "ndwi_canopy_water" in res
    assert "swdi_index" in res
    assert "precipitation_anomaly_pct" in res
    assert "evaporative_stress_deficit_mm" in res
    assert "sensors_integrated" in res
    assert len(res["sensors_integrated"]) == 3
    assert "soil_hydraulic_context" in res
    assert "input_provenance" in res

def test_texture_specific_hydraulic_parameters_and_provenance():
    # Sandy soil should have low retention (FC ~0.10, WP ~0.05)
    sand_res = DroughtService.get_soil_hydraulic_parameters(soil_texture="Sand")
    assert sand_res["field_capacity"] == 0.10
    assert sand_res["wilting_point"] == 0.05
    assert sand_res["method"] == "usda_texture_lookup"

    # Clay soil should have high retention (FC ~0.40, WP ~0.25)
    clay_res = DroughtService.get_soil_hydraulic_parameters(soil_texture="Clay")
    assert clay_res["field_capacity"] == 0.40
    assert clay_res["wilting_point"] == 0.25

    # Direct moisture at 0.15 m3/m3 in Sand is ABOVE field capacity (surplus, SWDI > 0)
    swdi_sand = DroughtService.calculate_swdi(0.15, field_capacity=sand_res["field_capacity"], wilting_point=sand_res["wilting_point"])
    assert swdi_sand > 0.0

    # But 0.15 m3/m3 in Clay is BELOW wilting point (severe drought, SWDI < -5.0)
    swdi_clay = DroughtService.calculate_swdi(0.15, field_capacity=clay_res["field_capacity"], wilting_point=clay_res["wilting_point"])
    assert swdi_clay < -5.0

def test_authoritative_seasonal_climatology():
    # Deccan Semi-Arid Zone in Kharif (e.g. Anantapur, lat 14.68, lon 77.60, month 9)
    deccan = DroughtService.get_authoritative_seasonal_climatology(14.68, 77.60, month=9)
    assert deccan["season"] == "Kharif"
    assert "Deccan" in deccan["agroclimatic_zone"] or "Semi-Arid" in deccan["agroclimatic_zone"]
    assert deccan["ndvi_max"] <= 0.65

    # Indo-Gangetic Plains in Rabi (e.g. Ludhiana, lat 30.90, lon 75.85, month 2)
    punjab = DroughtService.get_authoritative_seasonal_climatology(30.90, 75.85, month=2)
    assert punjab["season"] == "Rabi"
    assert "Indo-Gangetic" in punjab["agroclimatic_zone"]
    assert punjab["ndvi_max"] >= 0.80

def test_independent_drought_benchmarks_evaluation():
    bench = DroughtService.evaluate_independent_drought_benchmarks()
    assert bench["total_benchmark_cases"] == 6
    metrics = bench["metrics"]
    assert metrics["tp"] == 3
    assert metrics["tn"] == 3
    assert metrics["fp"] == 0
    assert metrics["fn"] == 0
    assert metrics["accuracy"] == 1.0
    assert metrics["f1_score"] == 1.0
