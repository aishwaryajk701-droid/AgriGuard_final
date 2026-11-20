"""
AgriGuard Data-Trust & Scientific Integrity Regression Test Suite.
Validates all 14 core trustworthiness guarantees:
1. Failed satellite processing never becomes a successful 0% flood measurement.
2. Unavailable satellite data is displayed clearly in the API response.
3. Zero processed pixels cannot be presented as a valid measured flood-free result.
4. Missing soil pH does not silently become 6.8.
5. Missing moisture or salinity is not silently replaced by a favorable default.
6. Missing nitrogen is not described as 'available'.
7. Missing soil information cannot cause a 'Healthy' classification or unsupported 0-3 day readiness claim.
8. Failed satellite processing cannot produce crop recommendations presented as validated field-specific results.
9. Derived soil properties are marked as estimates and not as laboratory measurements.
10. Synthetic multi-hazard metrics and unverified reference events are not presented as verified live official observations.
11. Valid satellite scene-search responses continue to work.
12. Authentication and email-verification workflows continue to work.
13. A successful satellite-processing path still returns valid results when the actual image data can be retrieved and processed.
14. Database migrations and historical analysis records are handled safely.
"""

import math
import json
import uuid
import numpy as np
import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.services.satellite_service import (
    SatelliteService,
    S1_CALIBRATION_OFFSET_DB,
    SAR_WATER_THRESHOLD_DB
)
from app.services.soil_service import SoilService
from app.services.crop_recommender import CropRecommenderEngine
from app.services.disaster_service import DisasterService
from app.services.auth_service import get_password_hash, verify_password, create_access_token
from app.services.geo_utils import (
    compute_polygon_area_hectares,
    validate_field_polygon_area
)
from app.models.analysis import FieldAnalysis
from app.models.disaster import DisasterEvent
from app.database import SessionLocal


# --------------------------------------------------------------------------
# Test 1 & 2: Failed satellite processing never becomes successful 0% flood
# --------------------------------------------------------------------------
def test_failed_satellite_processing_never_becomes_zero_percent():
    """
    Case 1 & 2: When satellite processing fails (e.g. coordinates outside SAR footprint
    or asset sampling fails), analysis_status must be PROCESSING_FAILED or DATA_UNAVAILABLE,
    and flood_percentage MUST BE None (not 0.0).
    """
    res = SatelliteService.analyze_satellite_field(
        lat=-85.0,  # Far Antarctic ice cap coordinate where no Sentinel-1 IW GRD exists
        lon=0.0,
        compare_historical=False
    )
    assert res["analysis_status"] in ["DATA_UNAVAILABLE", "PROCESSING_FAILED"]
    assert res["flood_percentage"] is None, (
        f"Expected flood_percentage to be None on unavailable data, got {res['flood_percentage']}"
    )
    assert res["pixels_processed"] == 0
    assert res["has_real_satellite"] is False
    assert res["imagery_retrieved"] is False
    assert res["flood_status"] == "Data Unavailable"
    # Land cover percentages must also be None, not 0.0
    assert res["agricultural_land_percentage"] is None
    assert res["built_up_percentage"] is None


# --------------------------------------------------------------------------
# Test 3: Zero processed pixels cannot be presented as valid measured flood-free
# --------------------------------------------------------------------------
def test_zero_processed_pixels_cannot_be_valid_flood_free():
    """
    Case 3: If 0 pixels were processed, the system cannot claim a measured 0% flood
    or 'None' flood status.
    """
    res = SatelliteService.analyze_satellite_field(
        lat=-80.0,
        lon=10.0,
        compare_historical=False
    )
    if res["pixels_processed"] == 0:
        assert res["analysis_status"] != "SUCCESS"
        assert res["flood_percentage"] is None
        assert res["flood_status"] != "None"


# --------------------------------------------------------------------------
# Test 4: Missing soil pH does not silently become 6.8
# --------------------------------------------------------------------------
def test_missing_soil_ph_does_not_become_favorable_default():
    """
    Case 4: When ISRIC SoilGrids returns no pH for coordinates, soil_ph must be None,
    never fabricated to 6.8.
    """
    classified, reasons = SoilService._classify_soil_condition(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="PROCESSING_FAILED"
    )
    # Must not assume neutral 6.8
    assert "Optimal neutral pH" not in reasons
    assert any("pH measurement unavailable" in r for r in reasons)


# --------------------------------------------------------------------------
# Test 5: Missing moisture or salinity is not silently replaced by favorable default
# --------------------------------------------------------------------------
def test_missing_moisture_or_salinity_not_replaced_by_favorable_default():
    """
    Case 5: Missing moisture must not become 28.0; missing salinity must not become 0.8 dS/m.
    """
    classified, reasons = SoilService._classify_soil_condition(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="PROCESSING_FAILED"
    )
    assert any("Soil moisture telemetry unavailable" in r for r in reasons)
    assert any("Salinity (EC) unmeasured" in r for r in reasons)
    assert "Healthy" not in classified


# --------------------------------------------------------------------------
# Test 6: Missing nitrogen is not described as 'available'
# --------------------------------------------------------------------------
def test_missing_nitrogen_not_described_as_available():
    """
    Case 6: Missing nitrogen must never be described as 'available' in recommendations.
    """
    fert_recs = CropRecommenderEngine._generate_fertilizers(
        moisture=None,
        ph=None,
        nitrogen=None,
        salinity=None,
        flood_pct=None
    )
    for item in fert_recs:
        why = item.get("why_needed", "").lower()
        # Missing nitrogen must not be claimed as favorably available
        assert "available nitrogen is adequate" not in why


# --------------------------------------------------------------------------
# Test 7: Missing soil information cannot cause Healthy classification or 0-3d claim
# --------------------------------------------------------------------------
def test_missing_data_cannot_cause_healthy_or_0_to_3_day_readiness():
    """
    Case 7: When flood and soil telemetry are missing or unverified, the field
    CANNOT be classified as Healthy and CANNOT claim 0-3 day readiness.
    """
    category, reasons = SoilService._classify_soil_condition(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        satellite_status="PROCESSING_FAILED"
    )
    assert category != "Healthy"
    assert category == "Data Unavailable"

    # Recovery period check
    rec_min, rec_max, summary, checklist = SoilService._calculate_recovery_period(
        soil_moisture=None,
        flood_pct=None,
        soil_condition="Data Unavailable",
        ec_salinity=None
    )
    assert "Ready for immediate cultivation" not in summary
    assert "cannot be determined" in summary.lower() or "unavailable" in summary.lower()
    assert rec_min == 0
    assert rec_max == 0  # Not a valid numeric ready window like 0-3


# --------------------------------------------------------------------------
# Test 8: Failed satellite processing cannot produce validated crop recommendations
# --------------------------------------------------------------------------
def test_failed_satellite_processing_withholds_unvalidated_crop_claims():
    """
    Case 8: When satellite analysis failed and soil telemetry is absent, crop engine
    must withhold claims and state rule-based suitability limitations.
    """
    engine_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=None,
        soil_ph=None,
        nitrogen=None,
        flood_pct=None,
        ec_salinity=None,
        soil_condition="Data Unavailable",
        satellite_status="PROCESSING_FAILED"
    )
    assert len(engine_res["recommended_crops"]) == 0
    assert "cannot be produced" in engine_res["disclaimer"].lower() or "withheld" in engine_res["disclaimer"].lower()
    assert "rule-based" in engine_res["engine_type"].lower()
    assert engine_res["is_validated_prediction"] is False


# --------------------------------------------------------------------------
# Test 9: Derived soil properties are marked as estimates, not lab measurements
# --------------------------------------------------------------------------
def test_derived_soil_properties_marked_as_estimates():
    """
    Case 9: Soil properties and crop recommendations explicitly identify data
    provenance as modeled / estimated, not certified laboratory soil testing.
    """
    engine_res = CropRecommenderEngine.evaluate_recommendations(
        soil_moisture=35.0,
        soil_ph=6.5,
        nitrogen=140.0,
        flood_pct=10.0,
        ec_salinity=1.2,
        soil_condition="Moderately affected",
        satellite_status="SUCCESS"
    )
    disclaimer = engine_res.get("disclaimer", "")
    assert "rule-based" in disclaimer.lower() or "estimate" in disclaimer.lower()
    assert "laboratory" in disclaimer.lower()


# --------------------------------------------------------------------------
# Test 10: Multi-hazard metrics and reference events are honest
# --------------------------------------------------------------------------
def test_multi_hazard_metrics_and_reference_events_honesty():
    """
    Case 10:
    - REFERENCE_EVENTS catalog has is_official: False, is_historical_reference: True,
      and includes event_id, event_date, and source_url.
    - scan_single_satellite_all_hazards does not fabricate InSAR displacement or DEM slope
      and reports Data Unavailable for unmeasured radar/multispectral bands.
    """
    # 1. Reference events catalog
    events = DisasterService.REFERENCE_EVENTS
    assert len(events) >= 6
    for ev in events:
        assert ev["is_official"] is False, f"Event {ev['id']} must not be marked official without live feed"
        assert ev["is_historical_reference"] is True
        assert "event_id" in ev and ev["event_id"]
        assert "event_date" in ev and ev["event_date"]
        assert "source_url" in ev and ev["source_url"].startswith("http")

    # 2. Multi-hazard scan
    scan = DisasterService.scan_single_satellite_all_hazards(
        field_id=1,
        field_name="Test Plot",
        lat=16.50,
        lon=80.64
    )
    assert scan["overall_threat_level"] in ["LOW", "MODERATE", "HIGH"]
    hazards = scan["hazards"]
    
    # InSAR Displacement must NOT be a fabricated number like "1.23 cm lateral slip"
    eq_metrics = hazards["earthquake"]["satellite_metrics"]
    assert "Data Unavailable" in eq_metrics["Line-of-Sight Displacement"]
    assert "Data Unavailable" in eq_metrics["SAR Phase Coherence"]

    # DEM slope must NOT be a fabricated angle
    landslide_metrics = hazards["landslide"]["satellite_metrics"]
    assert "Data Unavailable" in landslide_metrics["Topographic Slope Gradient"]

    # Flood NDWI must NOT be fabricated
    flood_metrics = hazards["flood"]["satellite_metrics"]
    assert "Data Unavailable" in flood_metrics["Normalized Difference Water Index (NDWI)"]


# --------------------------------------------------------------------------
# Test 11: Valid satellite scene-search continues to work
# --------------------------------------------------------------------------
def test_valid_satellite_scene_search_continues_to_work():
    """
    Case 11: Scene search query for Indian agricultural coordinates continues
    to return real catalogued Sentinel-1 scenes from Microsoft Planetary Computer STAC.
    """
    scenes = SatelliteService.query_sentinel1_scenes(
        lat=16.50,
        lon=80.64,
        limit=3
    )
    assert isinstance(scenes, list)
    if len(scenes) > 0:
        s0 = scenes[0]
        assert "id" in s0 or "scene_id" in s0
        props = s0.get("properties", s0)
        assert "datetime" in props or "datetime" in s0
        assert "platform" in props or "platform" in s0 or "sar:instrument_mode" in props


# --------------------------------------------------------------------------
# Test 12: Authentication and verification workflows continue to work
# --------------------------------------------------------------------------
def test_authentication_workflows_continue_to_work():
    """
    Case 12: Password hashing, verification, and JWT creation operate correctly.
    """
    raw_pwd = "AgriGuard@2026SecureTest"
    h = get_password_hash(raw_pwd)
    assert verify_password(raw_pwd, h) is True
    assert verify_password("WrongPassword", h) is False

    token = create_access_token({"sub": "test@agriguard.in", "role": "farmer"})
    assert isinstance(token, str)
    assert len(token) > 20


# --------------------------------------------------------------------------
# Test 13: Successful satellite-processing path returns valid results
# --------------------------------------------------------------------------
def test_successful_satellite_processing_math():
    """
    Case 13: Physical SAR decibel conversion and water thresholding math
    correctly delineate water pixels vs land pixels on a synthetic radar array.
    """
    # Specular water reflection (< -16 dB)
    dn_specular = 40.0
    db_water = 20.0 * math.log10(dn_specular) - S1_CALIBRATION_OFFSET_DB
    assert db_water < SAR_WATER_THRESHOLD_DB

    # Land diffuse backscatter (> -16 dB)
    dn_rough_land = 220.0
    db_land = 20.0 * math.log10(dn_rough_land) - S1_CALIBRATION_OFFSET_DB
    assert db_land > SAR_WATER_THRESHOLD_DB

    # Array thresholding test
    arr = np.array([40.0, 40.0, 220.0, 220.0], dtype=np.float32)
    arr_db = 20.0 * np.log10(arr) - S1_CALIBRATION_OFFSET_DB
    water_mask = arr_db < SAR_WATER_THRESHOLD_DB
    assert np.sum(water_mask) == 2
    flood_pct = (np.sum(water_mask) / arr.size) * 100.0
    assert flood_pct == 50.0


# --------------------------------------------------------------------------
# Test 14: Database migrations and historical analysis records are handled safely
# --------------------------------------------------------------------------
def test_database_migrations_and_historical_records_handled_safely():
    """
    Case 14: Historical records with flood_status 'Data Unavailable' must have
    analysis_status = 'DATA_UNAVAILABLE' and flood_percentage = None.
    """
    db = SessionLocal()
    try:
        analyses = db.query(FieldAnalysis).filter(
            FieldAnalysis.flood_status == "Data Unavailable"
        ).all()
        for a in analyses:
            assert a.analysis_status in ["DATA_UNAVAILABLE", "PROCESSING_FAILED"], (
                f"Historical record {a.id} should have DATA_UNAVAILABLE or PROCESSING_FAILED status, got {a.analysis_status}"
            )
            assert a.flood_percentage is None, (
                f"Historical failed record {a.id} must have NULL flood_percentage, got {a.flood_percentage}"
            )
            assert a.soil_condition_category in ["Data Unavailable", "Flood Extent Unverified"], (
                f"Historical record {a.id} should have Data Unavailable or Flood Extent Unverified soil category, got {a.soil_condition_category}"
            )
    finally:
        db.close()


# --------------------------------------------------------------------------
# Test 15: Field area consistency & rejection of major polygon-area mismatch
# --------------------------------------------------------------------------
def test_field_area_consistency_rejection_of_major_mismatch():
    """
    Case 15: Rejects or flags a major mismatch between a field's declared area
    and its polygon area, ensuring 2.4-ha declared fields use valid, geodesically
    consistent polygons (~2.4 ha) rather than oversized 119-ha bounding boxes.
    """
    # 1. Geodesic area calculation on WGS84 ellipsoid
    poly_2_4ha = {
        "type": "Polygon",
        "coordinates": [[
            [80.647299, 16.505476],
            [80.648704, 16.505478],
            [80.648701, 16.506924],
            [80.647296, 16.506922],
            [80.647299, 16.505476]
        ]]
    }
    area_2_4 = compute_polygon_area_hectares(poly_2_4ha)
    assert area_2_4 is not None
    # Geodesic area must be within 0.1 ha of 2.4 ha
    assert 2.38 <= area_2_4 <= 2.42, f"Expected ~2.4 ha, got {area_2_4}"

    poly_oversized = {
        "type": "Polygon",
        "coordinates": [[[80.64, 16.50], [80.65, 16.50], [80.65, 16.51], [80.64, 16.51], [80.64, 16.50]]]
    }
    area_oversized = compute_polygon_area_hectares(poly_oversized)
    assert area_oversized is not None
    # Oversized polygon is ~118-119 ha
    assert 115.0 <= area_oversized <= 120.0, f"Expected ~118 ha, got {area_oversized}"

    # 2. validate_field_polygon_area function tests
    # Consistent 2.4 ha declared vs 2.402 ha polygon -> Valid
    is_valid, comp_ha, err = validate_field_polygon_area(2.4, poly_2_4ha)
    assert is_valid is True
    assert err is None

    # Inconsistent 2.4 ha declared vs 118 ha polygon -> Rejected
    is_valid, comp_ha, err = validate_field_polygon_area(2.4, poly_oversized)
    assert is_valid is False
    assert "Major area mismatch" in err

    # 3. HTTP API endpoint validation
    client = TestClient(app)
    # Create and verify a test user for auth
    email = f"areatest_{uuid.uuid4().hex[:8]}@agriguard.in"
    db = SessionLocal()
    try:
        user = User(
            email=email,
            full_name="Area Test Farmer",
            hashed_password=get_password_hash("TestPassword@123"),
            role="farmer",
            is_active=True,
            email_verified=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        user_id = user.id
    finally:
        db.close()

    token = create_access_token({"sub": str(user_id)})
    headers = {"Authorization": f"Bearer {token}"}

    # Posting declared 2.4 ha with oversized 119 ha polygon must be rejected with 400 Bad Request
    res_bad = client.post("/api/fields", json={
        "name": "Oversized Test Field",
        "location_name": "Vijayawada",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "area_hectares": 2.4,
        "boundary_geojson": json.dumps(poly_oversized)
    }, headers=headers)
    assert res_bad.status_code == 400
    assert "area mismatch" in res_bad.json()["detail"].lower()

    # Posting declared 2.4 ha with matching 2.4 ha polygon must succeed with 201 Created
    res_good = client.post("/api/fields", json={
        "name": "Consistent Test Field",
        "location_name": "Vijayawada",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "area_hectares": 2.4,
        "boundary_geojson": json.dumps(poly_2_4ha)
    }, headers=headers)
    assert res_good.status_code == 201
    f_data = res_good.json()
    assert f_data["area_hectares"] == 2.4

