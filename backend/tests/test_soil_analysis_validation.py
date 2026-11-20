"""
AgriGuard V6 - Scientific Soil Analysis Pipeline & ICAR Benchmark Validation Tests.
Validates:
1. USDA Soil Texture Triangle classification (classify_soil_texture).
2. ICAR Soil Health Card nutrient rating benchmarks (N, P, K, OC/SOM, EC, Zn).
3. Soil condition classification (unsuitable, severely affected, moderately affected, recovering, healthy, data unavailable).
4. Unmeasured parameter handling and scientific integrity disclosures.
5. Laboratory measurement vs remote model estimate distinctions.
6. Recovery period calculation and pre-planting management checklists.
"""
import sys
import os
import pytest
from unittest.mock import patch, MagicMock

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.soil_service import SoilService, clear_soil_caches
from app.routers.soil_analysis import analyze_selected_land
from app.schemas.analysis import LandAnalysisRequest


def setup_function():
    clear_soil_caches()


# ==============================================================================
# TEST 1: USDA Soil Texture Classification
# ==============================================================================
def test_usda_soil_texture_classification():
    """Verify USDA Soil Texture Triangle classification across diverse soil fractions."""
    # Krishnagiri sample 1: Sand 61.4%, Silt 8.0%, Clay 30.6% -> Sandy Clay Loam (SCL)
    cls_name, code = SoilService.classify_soil_texture(sand=61.4, silt=8.0, clay=30.6)
    assert cls_name == "Sandy Clay Loam"
    assert code == "SCL"

    # Krishnagiri sample 2: Sand 79.4%, Silt 4.0%, Clay 16.6% -> Sandy Loam (SL)
    cls_name, code = SoilService.classify_soil_texture(sand=79.4, silt=4.0, clay=16.6)
    assert cls_name == "Sandy Loam"
    assert code == "SL"

    # Krishnagiri sample 3: Sand 53.4%, Silt 10.0%, Clay 36.6% -> Sandy Clay (SC)
    cls_name, code = SoilService.classify_soil_texture(sand=53.4, silt=10.0, clay=36.6)
    assert cls_name == "Sandy Clay"
    assert code == "SC"

    # Krishnagiri sample 8: Sand 35.4%, Silt 12.0%, Clay 52.6% -> Clay (C)
    cls_name, code = SoilService.classify_soil_texture(sand=35.4, silt=12.0, clay=52.6)
    assert cls_name == "Clay"
    assert code == "C"

    # Pure sand: Sand 90%, Silt 5%, Clay 5% -> Sand (S)
    cls_name, code = SoilService.classify_soil_texture(sand=90.0, silt=5.0, clay=5.0)
    assert cls_name == "Sand"
    assert code == "S"

    # Silt loam: Sand 20%, Silt 65%, Clay 15% -> Silt Loam (SiL)
    cls_name, code = SoilService.classify_soil_texture(sand=20.0, silt=65.0, clay=15.0)
    assert cls_name == "Silt Loam"
    assert code == "SiL"


# ==============================================================================
# TEST 2: ICAR Nutrient Rating Thresholds for Laboratory Measurements
# ==============================================================================
def test_icar_macronutrient_ratings_and_stcr_consistency():
    """
    Verify that laboratory measurements are classified according to ICAR benchmarks:
    - N (kg/ha): Low < 280, Medium 280-560, High > 560
    - P (kg/ha P2O5): Low < 23, Medium 23-56, High > 56
    - K (kg/ha K2O): Low < 140, Medium 140-336, High > 336
    - SOM (%): Low < 0.86, Medium 0.86-1.29, High > 1.29
    - EC (dS/m): Non-Saline < 1.5, Moderate 1.5-4.0, High > 4.0
    - Zn (mg/kg): Deficient < 0.80, Sufficient >= 0.80
    """
    # Krishna Delta SHC: N=215 (Low), P=22.4 (Low), K=280 (Medium), EC=0.62 (Safe), Zn=0.72 (Deficient)
    req = LandAnalysisRequest(
        latitude=16.5062,
        longitude=80.6480,
        location_name="Krishna Field",
        area_hectares=2.0,
        field_id=1
    )
    res = analyze_selected_land(req=req, current_user=None, db=None)

    assert res.soil_data_available is True
    nutrients = res.nutrients

    # Nitrogen
    assert nutrients["nitrogen"].value == 215.0
    assert nutrients["nitrogen"].rating == "Low"
    assert "Low (<280 kg/ha)" in nutrients["nitrogen"].interpretation

    # Phosphorus
    assert nutrients["phosphorus"].value == 22.4
    assert nutrients["phosphorus"].rating == "Low"
    assert "Low (<23 kg/ha P2O5)" in nutrients["phosphorus"].interpretation

    # Potassium
    assert nutrients["potassium"].value == 280.0
    assert nutrients["potassium"].rating == "Moderate"
    assert "Medium (140-336 kg/ha K2O)" in nutrients["potassium"].interpretation

    # Organic Matter (SOC 0.65% * 1.724 = 1.12% SOM -> Moderate 0.86-1.29%)
    assert nutrients["organic_carbon"].value == 1.12
    assert nutrients["organic_carbon"].rating == "Moderate"

    # Salinity
    assert nutrients["salinity"].value == 0.62
    assert nutrients["salinity"].rating == "Non-Saline (Safe)"

    # Zinc (0.72 mg/kg < 0.80 mg/kg -> Deficient)
    assert nutrients["zinc"].value == 0.72
    assert nutrients["zinc"].rating == "Deficient"


# ==============================================================================
# TEST 3: Soil Condition Classification with Multiple Stressors
# ==============================================================================
def test_soil_condition_classification_stressors():
    """Verify soil condition categories across flood, moisture, pH, and salinity stressors."""
    # 1. Severe Flood (>50%) -> Unsuitable for immediate cultivation
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=45.0,
        soil_ph=7.0,
        nitrogen=250.0,
        flood_pct=65.0,
        ec_salinity=0.5
    )
    assert cat == "Unsuitable for immediate cultivation"
    assert any("Severe surface flood" in r for r in reasons)

    # 2. Extreme Salinity (>4.0 dS/m) -> Unsuitable
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=7.5,
        nitrogen=250.0,
        flood_pct=0.0,
        ec_salinity=4.8
    )
    assert cat == "Unsuitable for immediate cultivation"
    assert any("High soil salinity" in r for r in reasons)

    # 3. Strongly Acidic Soil (pH 5.2 < 5.5) -> Severely affected
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=5.2,
        nitrogen=250.0,
        flood_pct=0.0,
        ec_salinity=0.5
    )
    assert cat == "Severely affected"
    assert any("Strongly acidic soil" in r for r in reasons)

    # 4. Heavy Clay (>50% clay) constraint reporting
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=24.0,
        soil_ph=7.0,
        nitrogen=250.0,
        flood_pct=0.0,
        ec_salinity=0.5,
        clay_percent=55.0
    )
    assert any("Heavy clay soil" in r for r in reasons)

    # 5. Optimal conditions -> Healthy
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=7.1,
        nitrogen=300.0,
        flood_pct=0.0,
        ec_salinity=0.6,
        clay_percent=30.0,
        sand_percent=50.0
    )
    assert cat == "Healthy"
    assert "optimal agronomic baseline" in reasons[0].lower()


# ==============================================================================
# TEST 4: Refusal to Report "Healthy" on Missing Telemetry
# ==============================================================================
def test_soil_analysis_refuses_healthy_when_telemetry_missing():
    """Verify that completely unmeasured soil yields 'Data Unavailable', never 'Healthy'."""
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="PROCESSING_FAILED"
    )
    assert cat == "Data Unavailable"
    assert "Healthy" not in cat
    assert any("unavailable" in r.lower() for r in reasons)


# ==============================================================================
# TEST 5: Recovery Period and Management Checklist
# ==============================================================================
def test_soil_recovery_period_calculation():
    """Verify waiting period and actionable pre-planting checklist generation."""
    # Severe flood: 21-35 days
    min_d, max_d, summary, checklist = SoilService._calculate_recovery_period(
        soil_moisture=45.0,
        flood_pct=60.0,
        soil_condition="Unsuitable for immediate cultivation",
        ec_salinity=0.8
    )
    assert min_d == 21
    assert max_d == 35
    assert "Severe surface inundation" in summary
    assert any("pumps" in c.lower() for c in checklist)

    # Saline soil: 14-24 days + gypsum incorporation
    min_d, max_d, summary, checklist = SoilService._calculate_recovery_period(
        soil_moisture=22.0,
        flood_pct=0.0,
        soil_condition="Unsuitable for immediate cultivation",
        ec_salinity=3.5
    )
    assert min_d == 14
    assert max_d == 24
    assert "Saline soil crust" in summary
    assert any("gypsum" in c.lower() for c in checklist)

    # Normal healthy: 2-4 days
    min_d, max_d, summary, checklist = SoilService._calculate_recovery_period(
        soil_moisture=22.0,
        flood_pct=0.0,
        soil_condition="Healthy",
        ec_salinity=0.5
    )
    assert min_d == 2
    assert max_d == 4
    assert "optimal tilth" in summary


# ==============================================================================
# TEST 6: Moisture-Only Telemetry → Must NOT return "Healthy"
# ==============================================================================
def test_moisture_only_yields_provisional_not_healthy():
    """
    Regression test for critical bug:
    When soil_moisture is available but pH, EC, and N are all None,
    the classifier must return 'Provisional / Telemetry Only', not 'Healthy'.
    Rationale: Satellite moisture telemetry (Open-Meteo) cannot confirm chemical
    soil health (pH, salinity, nutrient status). Returning 'Healthy' on satellite
    moisture alone is scientifically misleading and was a confirmed production bug.
    """
    # Bug case: moisture only, no chemical data
    cat, reasons = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="SUCCESS"
    )
    assert cat == "Provisional / Telemetry Only", (
        f"Expected 'Provisional / Telemetry Only' but got '{cat}'. "
        "Moisture-only telemetry must not report 'Healthy'."
    )
    assert any("moisture" in r.lower() for r in reasons), "Reason must mention moisture"
    assert any("chemical" in r.lower() or "pH" in r or "EC" in r or "laboratory" in r.lower()
               for r in reasons), "Reason must mention missing chemical data"

    # Full data case: chemical params present -> must be Healthy
    cat2, reasons2 = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=6.8,
        nitrogen=180.0,
        flood_pct=None,
        ec_salinity=0.3,
        satellite_status="SUCCESS"
    )
    assert cat2 == "Healthy", (
        f"Expected 'Healthy' with full chemical data, got '{cat2}'"
    )

    # pH only (no moisture): chemical data present -> Healthy
    cat3, _ = SoilService._classify_soil_condition(
        soil_moisture=None,
        soil_ph=6.8,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="SUCCESS"
    )
    assert cat3 == "Healthy", (
        f"Expected 'Healthy' with pH-only data, got '{cat3}'"
    )

    # Flood + moisture only -> flood drives the classification, not Provisional
    cat4, _ = SoilService._classify_soil_condition(
        soil_moisture=22.0,
        soil_ph=None,
        nitrogen=None,
        flood_pct=30.0,
        ec_salinity=None,
        satellite_status="SUCCESS"
    )
    assert cat4 in ("Severely affected", "Moderately affected", "Unsuitable for immediate cultivation"), (
        f"Expected a flood-driven category, got '{cat4}'"
    )
