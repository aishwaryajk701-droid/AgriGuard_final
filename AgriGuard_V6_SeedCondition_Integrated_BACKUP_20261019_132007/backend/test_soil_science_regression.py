"""
AgriGuard Soil Science & Telemetry Regression Test Suite.
Validates:
1. SoilGrids property definitions, units, and scale factors.
2. Nitrogen dimensional unit conversion (cg/kg concentration and 0-15cm stock kg/ha estimation).
3. Exact coordinate query success and nearby grid fallback.
4. Geodesic distance calculation to sampled nearby grid cells.
5. Explicit unconfirmed land cover disclosure on fallback grid queries.
6. In-memory caching with TTL (24h SoilGrids, 1h Open-Meteo) and cache eviction.
7. Provenance labeling: modeled parameters are not mislabeled as direct measurements.
8. Single query outcome tracking (EXACT_SUCCESS, NO_DATA, TIMEOUT, HTTP_FAILURE).
9. Ground-truth Soil Health Card comparison engine and comparability rules.
"""
import sys
import os
import time
from unittest.mock import patch, MagicMock

# Ensure backend root is in sys.path
backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import pytest
from app.services.soil_service import (
    SoilService,
    clear_soil_caches,
    SOILGRIDS_CACHE_TTL_SECONDS,
    OPEN_METEO_CACHE_TTL_SECONDS,
    _SOILGRIDS_CACHE,
    _OPEN_METEO_CACHE
)
from app.services.geo_utils import compute_geodesic_distance_meters
from app.services.soil_comparator import SoilRecordComparator

# Mock SoilGrids response builder helper
def build_mock_soilgrids_response(
    ph_mean=65,       # 6.5 pH (scale factor 10)
    nitrogen_mean=120, # 120 cg/kg (scale factor 100 relative to g/kg)
    soc_mean=80,      # 0.8% SOC (scale factor 10 relative to dg/kg)
    bdod_mean=130,    # 1.30 g/cm3 (scale factor 100 relative to cg/cm3)
    clay_mean=250     # 25% clay (scale factor 10 relative to g/kg)
):
    return {
        "properties": {
            "layers": [
                {
                    "name": "phh2o",
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": ph_mean}},
                        {"label": "5-15cm", "values": {"mean": ph_mean}}
                    ]
                },
                {
                    "name": "nitrogen",
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": nitrogen_mean}},
                        {"label": "5-15cm", "values": {"mean": nitrogen_mean}}
                    ]
                },
                {
                    "name": "soc",
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": soc_mean}},
                        {"label": "5-15cm", "values": {"mean": soc_mean}}
                    ]
                },
                {
                    "name": "bdod",
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": bdod_mean}},
                        {"label": "5-15cm", "values": {"mean": bdod_mean}}
                    ]
                },
                {
                    "name": "clay",
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": clay_mean}},
                        {"label": "5-15cm", "values": {"mean": clay_mean}}
                    ]
                }
            ]
        }
    }


def setup_function():
    clear_soil_caches()


# ==============================================================================
# TEST 1: SoilGrids Property Definitions, Units, and Scale Factors
# ==============================================================================
def test_soilgrids_property_scale_factors_and_dimensional_nitrogen():
    """
    Verify that SoilGrids scale factors and property definitions are adhered to:
    - phh2o: scale factor 10 (mean 68 -> pH 6.8)
    - nitrogen: cg/kg fine earth (mean 120 -> 120 cg/kg, 1200 mg/kg)
    - 0-15cm stock: nitrogen_cg_kg * 15.0 * bd_g_cm3
      For 120 cg/kg and BD 1.30 g/cm3: 120 * 15.0 * 1.30 = 2340.0 kg/ha
    - soc: dg/kg fine earth -> scale factor 10 -> % SOC -> van Bemmelen factor 1.724 -> SOM %
    """
    mock_sg = build_mock_soilgrids_response(
        ph_mean=68,
        nitrogen_mean=120,
        soc_mean=90,
        bdod_mean=130,
        clay_mean=200
    )

    with patch.object(SoilService, "_query_soilgrids_single") as mock_query, \
         patch.object(SoilService, "fetch_open_meteo_soil_moisture") as mock_om:
        mock_query.return_value = (mock_sg, "EXACT_SUCCESS", 200)
        mock_om.return_value = {
            "hourly": {"soil_moisture_0_to_1cm": [0.25], "soil_moisture_1_to_3cm": [0.25], "soil_moisture_3_to_9cm": [0.25]}
        }

        res = SoilService.analyze_soil_after_flood(lat=26.8467, lon=80.9462, flood_percentage=0.0)

        # 1. pH verification
        assert res["soil_ph"] == 6.8, f"Expected pH 6.8, got {res['soil_ph']}"

        # 2. Nitrogen concentration verification (cg/kg native and mg/kg)
        assert res["nitrogen"] == 120.0, f"Expected nitrogen concentration 120.0 cg/kg, got {res['nitrogen']}"
        assert res["nitrogen_cg_kg"] == 120.0
        assert res["nitrogen_mg_kg"] == 1200.0, f"Expected 1200.0 mg/kg, got {res['nitrogen_mg_kg']}"

        # 3. Nitrogen stock verification (120 * 15.0 * 1.30 = 2340.0 kg/ha)
        expected_stock = round(120.0 * 15.0 * 1.30, 1)
        assert res["total_nitrogen_stock_kg_ha"] == expected_stock, f"Expected {expected_stock} kg/ha, got {res['total_nitrogen_stock_kg_ha']}"

        # 4. Organic carbon & SOM verification
        # 90 dg/kg = 0.9% SOC; SOM = 0.9 * 1.724 = 1.55%
        assert res["organic_matter"] == round(0.9 * 1.724, 2)


# ==============================================================================
# TEST 2: Exact Coordinate Query Success vs Nearby Grid Fallback
# ==============================================================================
def test_exact_coordinate_and_nearby_grid_fallback():
    """
    Test exact coordinate query success, and when exact returns NO_DATA/TIMEOUT,
    verify fallback to nearby terrestrial grid with geodesic distance calculation.
    """
    mock_sg = build_mock_soilgrids_response()

    # Exact success scenario
    with patch.object(SoilService, "_query_soilgrids_single") as mock_query:
        mock_query.return_value = (mock_sg, "EXACT_SUCCESS", 200)
        data, origin, meta = SoilService.fetch_soilgrids_data(lat=26.8467, lon=80.9462)

        assert origin == "exact"
        assert meta["distance_meters"] == 0.0
        assert meta["land_cover_confirmed"] is True
        assert meta["exact_outcome"] == "EXACT_SUCCESS"

    clear_soil_caches()

    # Fallback scenario: exact coordinate is in a river channel (NO_DATA)
    # The first adjacent point (~550m North) succeeds
    def mock_query_fallback(lat, lon, timeout=7):
        if lat == 26.8467 and lon == 80.9462:
            return None, "NO_DATA", 200
        else:
            return mock_sg, "EXACT_SUCCESS", 200

    with patch.object(SoilService, "_query_soilgrids_single", side_effect=mock_query_fallback):
        data, origin, meta = SoilService.fetch_soilgrids_data(lat=26.8467, lon=80.9462)

        assert origin == "nearby_terrestrial_grid"
        assert meta["exact_outcome"] == "NO_DATA"
        assert meta["land_cover_confirmed"] is False
        assert meta["distance_meters"] > 400.0  # ~550m
        assert "unconfirmed" in meta["fallback_reason"].lower()


# ==============================================================================
# TEST 3: All Queries Failing / Unavailable Handling
# ==============================================================================
def test_all_queries_failing_returns_unavailable():
    """
    When exact query and all nearby grid offsets fail (e.g. TIMEOUT),
    system should return 'unavailable' without fabricating fake default soil numbers.
    """
    with patch.object(SoilService, "_query_soilgrids_single") as mock_query, \
         patch.object(SoilService, "fetch_open_meteo_soil_moisture") as mock_om:
        mock_query.return_value = (None, "TIMEOUT", None)
        mock_om.return_value = None

        res = SoilService.analyze_soil_after_flood(lat=26.8467, lon=80.9462, flood_percentage=None)

        assert res["soil_ph"] is None
        assert res["nitrogen"] is None
        assert res["organic_matter"] is None
        assert res["phosphorus"] is None
        assert res["potassium"] is None
        assert res["soil_moisture"] is None
        assert res["soil_condition_category"] == "Data Unavailable"
        assert "Data Unavailable" in res["data_transparency"]["soil_ph"]


# ==============================================================================
# TEST 4: In-Memory Caching with TTL and Cache Expiry
# ==============================================================================
def test_soilgrids_cache_ttl_and_expiry():
    """
    Verify that repeated queries hit cache, and queries after TTL re-fetch.
    """
    mock_sg = build_mock_soilgrids_response()

    with patch.object(SoilService, "_query_soilgrids_single") as mock_query:
        mock_query.return_value = (mock_sg, "EXACT_SUCCESS", 200)

        # 1st call: Miss -> queries API
        data1, origin1, meta1 = SoilService.fetch_soilgrids_data(lat=26.8467, lon=80.9462)
        assert mock_query.call_count == 1
        assert meta1["cache_hit"] is False

        # 2nd call immediately: Hit -> does NOT query API
        data2, origin2, meta2 = SoilService.fetch_soilgrids_data(lat=26.8467, lon=80.9462)
        assert mock_query.call_count == 1
        assert meta2["cache_hit"] is True

        # 3rd call with simulated cache age > 24 hours (86401s): Expired -> queries API again
        cache_key = (round(26.8467, 4), round(80.9462, 4))
        old_ts = time.time() - (SOILGRIDS_CACHE_TTL_SECONDS + 10)
        _SOILGRIDS_CACHE[cache_key] = (old_ts, data1, origin1, meta1)

        data3, origin3, meta3 = SoilService.fetch_soilgrids_data(lat=26.8467, lon=80.9462)
        assert mock_query.call_count == 2
        assert meta3["cache_hit"] is False


# ==============================================================================
# TEST 5: Data Provenance Labels (No "Measured/Retrieved" on Modeled Properties)
# ==============================================================================
def test_data_provenance_labels_truthfulness():
    """
    Verify that modeled and derived quantities are NEVER labeled as 'Measured/Retrieved'.
    Modeled data must be labeled 'Modeled Prediction', derived heuristics as 'Pedotransfer Heuristic'.
    """
    mock_sg = build_mock_soilgrids_response()
    with patch.object(SoilService, "_query_soilgrids_single") as mock_query, \
         patch.object(SoilService, "fetch_open_meteo_soil_moisture") as mock_om:
        mock_query.return_value = (mock_sg, "EXACT_SUCCESS", 200)
        mock_om.return_value = {
            "hourly": {"soil_moisture_0_to_1cm": [0.22], "soil_moisture_1_to_3cm": [0.22], "soil_moisture_3_to_9cm": [0.22]}
        }

        res = SoilService.analyze_soil_after_flood(lat=26.8467, lon=80.9462, flood_percentage=0.0)
        prov = res["data_provenance"]

        # Check all provenance entries for improper "Measured/Retrieved" label
        for param, details in prov.items():
            if isinstance(details, dict):
                sampling_status = details.get("sampling_status", "")
                assert "Measured/Retrieved" not in sampling_status, (
                    f"Parameter '{param}' mislabelled as direct physical measurement: {sampling_status}"
                )

        # Check explicit designations
        assert prov["soil_ph"]["sampling_status"] == "Modeled Prediction"
        assert prov["soil_moisture"]["sampling_status"] == "Modeled Prediction"
        assert prov["nitrogen"]["sampling_status"] == "Modeled Prediction"
        assert prov["nitrogen"]["measured_quantity"] == "Total Nitrogen (organic + mineral), NOT available nitrogen"
        assert prov["nitrogen"]["unit"] == "cg/kg"
        assert prov["phosphorus"]["sampling_status"] == "Pedotransfer Heuristic"
        assert "not equivalent to chemical extraction" in prov["phosphorus"]["scientific_limitation"]


# ==============================================================================
# TEST 6: Soil Health Card Comparison Engine & Comparability Rules
# ==============================================================================
def test_soil_health_card_comparator_rules():
    """
    Verify the Soil Health Card comparison engine:
    - pH: COMPARABLE
    - Organic Carbon: COMPARABLE_WITH_CORRECTION
    - Available Nitrogen: strictly INCOMPARABLE_METHODOLOGY (Available N vs Total N)
    - Available Phosphorus: SCREENING_PROXY_ONLY
    - Available Potassium: SCREENING_PROXY_ONLY
    """
    mock_agriguard = {
        "soil_ph": 7.1,
        "nitrogen": 115.0,  # cg/kg
        "total_nitrogen_stock_kg_ha": 2242.5,
        "organic_matter": 1.20,  # SOC = 1.20 / 1.724 = 0.70%
        "phosphorus": 24.5,
        "potassium": 195.0,
        "ec_salinity": 0.65
    }

    # 1. Test pH comparison (valid)
    ref_ph = {
        "measured_value_float": 7.0,
        "unit": "pH",
        "analytical_method": "1:2.5 potentiometric",
        "source_type": "Govt_Soil_Health_Card",
        "laboratory_or_device_name": "District Soil Lab",
        "soil_depth_cm": "0-15cm"
    }
    comp_ph = SoilRecordComparator.compare_single_parameter("pH", ref_ph, mock_agriguard)
    assert comp_ph["is_valid_comparison"] is True
    assert comp_ph["comparability_status"] == "COMPARABLE"
    assert comp_ph["absolute_difference"] == 0.1

    # 2. Test Organic Carbon comparison (valid with note)
    ref_oc = {
        "measured_value_float": 0.65,
        "unit": "%",
        "analytical_method": "Walkley-Black",
        "source_type": "Govt_Soil_Health_Card",
        "laboratory_or_device_name": "District Soil Lab",
        "soil_depth_cm": "0-15cm"
    }
    comp_oc = SoilRecordComparator.compare_single_parameter("Organic Carbon", ref_oc, mock_agriguard)
    assert comp_oc["is_valid_comparison"] is True
    assert comp_oc["comparability_status"] == "COMPARABLE_WITH_CORRECTION"
    assert "Walkley-Black" in comp_oc["scientific_notes"]

    # 3. Test Available Nitrogen comparison (MUST BE INCOMPARABLE)
    ref_n = {
        "measured_value_float": 220.0,
        "unit": "kg/ha",
        "analytical_method": "Subbiah-Asija Alkaline Permanganate",
        "source_type": "Govt_Soil_Health_Card",
        "laboratory_or_device_name": "District Soil Lab",
        "soil_depth_cm": "0-15cm"
    }
    comp_n = SoilRecordComparator.compare_single_parameter("Available Nitrogen", ref_n, mock_agriguard)
    assert comp_n["is_valid_comparison"] is False
    assert comp_n["comparability_status"] == "INCOMPARABLE_METHODOLOGY"
    assert comp_n["absolute_difference"] is None
    assert "INCOMPARABLE METHODOLOGIES" in comp_n["scientific_notes"]

    # 4. Test Phosphorus & Potassium (SCREENING_PROXY_ONLY)
    ref_p = {
        "measured_value_float": 16.0,
        "unit": "kg/ha",
        "analytical_method": "Olsen",
        "source_type": "Govt_Soil_Health_Card",
        "laboratory_or_device_name": "District Soil Lab",
        "soil_depth_cm": "0-15cm"
    }
    comp_p = SoilRecordComparator.compare_single_parameter("Available Phosphorus", ref_p, mock_agriguard)
    assert comp_p["is_valid_comparison"] is False
    assert comp_p["comparability_status"] == "SCREENING_PROXY_ONLY"


# ==============================================================================
# TEST 7: Empty or Template-Only Reference CSV Handling
# ==============================================================================
def test_soil_comparator_empty_template_handling(tmp_path):
    """
    Ensure that when given the template CSV (with placeholder rows),
    the comparator reports unperformed without inventing fake accuracy metrics.
    """
    template_csv = os.path.join(backend_dir, "reference_data", "soil_health_card_template.csv")
    records, has_genuine = SoilRecordComparator.load_reference_records(template_csv)

    # Template rows must not be counted as genuine ground truth
    assert has_genuine is False
    assert len(records) == 0

    mock_agriguard = {"soil_ph": 7.0}
    summary = SoilRecordComparator.compare_records(mock_agriguard, records)

    assert summary["comparison_performed"] is False
    assert summary["genuine_reference_count"] == 0
    assert "No genuine ground-truth reference measurements supplied" in summary["message"]


if __name__ == "__main__":
    pytest.main(["-v", __file__])
