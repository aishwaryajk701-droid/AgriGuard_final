import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.government_scheme_service import GovernmentSchemeService

client = TestClient(app)

def test_schemes_total_count_and_scope_split():
    """Verify comprehensive coverage of Central and all-State/UT schemes."""
    schemes = GovernmentSchemeService.get_all_schemes()
    assert len(schemes) >= 60, f"Expected at least 60 schemes, got {len(schemes)}"

    central_schemes = [s for s in schemes if s.get("scope") == "CENTRAL"]
    state_ut_schemes = [s for s in schemes if s.get("scope") in ["STATE", "UT"]]
    
    assert len(central_schemes) == 15, "Expected 15 apex national Central schemes"
    assert len(state_ut_schemes) >= 45, "Expected at least 45 verified State/UT schemes"

def test_states_and_uts_endpoint():
    """Verify that all 28 Indian States and 8 Union Territories are covered."""
    res = client.get("/api/government/states")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["total_states_and_uts"] == 36

    state_names = [st["state_name"] for st in data["states_and_uts"]]
    for expected_state in ["Andhra Pradesh", "Telangana", "Maharashtra", "Uttar Pradesh", "Madhya Pradesh", 
                           "Punjab", "Haryana", "Odisha", "West Bengal", "Bihar", "Karnataka", "Tamil Nadu", 
                           "Kerala", "Rajasthan", "Gujarat", "Assam", "Delhi", "Jammu & Kashmir"]:
        assert expected_state in state_names, f"Missing state {expected_state}"

def test_state_filtering_and_exclusivity():
    """Test filtering by specific state includes central schemes plus state-specific schemes."""
    # 1. Andhra Pradesh
    ap_res = client.get("/api/government/schemes?state=Andhra%20Pradesh")
    assert ap_res.status_code == 200
    ap_data = ap_res.json()
    ap_codes = [s["scheme_code"] for s in ap_data["schemes"]]
    assert "AP_YSR_FREE_INSURANCE" in ap_codes
    assert "AP_RYTHU_BHAROSA" in ap_codes
    assert "PMFBY" in ap_codes
    assert "SDRF" in ap_codes

    # 2. West Bengal
    wb_res = client.get("/api/government/schemes?state=West%20Bengal")
    assert wb_res.status_code == 200
    wb_codes = [s["scheme_code"] for s in wb_res.json()["schemes"]]
    assert "WB_BANGLA_SHASYA_BIMA" in wb_codes
    assert "WB_KRISHAK_BANDHU" in wb_codes

    # 3. Bihar
    br_res = client.get("/api/government/schemes?state=Bihar")
    assert br_res.status_code == 200
    br_codes = [s["scheme_code"] for s in br_res.json()["schemes"]]
    assert "BR_FASAL_SAHAYATA" in br_codes
    assert "BR_DIESEL_SUBSIDY" in br_codes

def test_hazard_filtering():
    """Verify hazard / natural anomaly filtering."""
    # Flood
    flood_res = client.get("/api/government/schemes?hazard=Flood")
    assert flood_res.status_code == 200
    flood_schemes = flood_res.json()["schemes"]
    assert len(flood_schemes) >= 30
    for s in flood_schemes:
        assert any("flood" in a.lower() for a in s.get("applicable_anomalies", []))

    # Soil Salinity
    sal_res = client.get("/api/government/schemes?hazard=Soil%20Salinity")
    assert sal_res.status_code == 200
    sal_schemes = sal_res.json()["schemes"]
    sal_codes = [s["scheme_code"] for s in sal_schemes]
    assert "SOIL_HEALTH_CARD" in sal_codes
    assert "RKVY_RPS" in sal_codes
    assert "PM_PRANAM" in sal_codes

def test_scope_filtering():
    """Verify filtering by scope (CENTRAL vs STATE vs UT)."""
    cent_res = client.get("/api/government/schemes?scope=CENTRAL")
    assert cent_res.status_code == 200
    cent_data = cent_res.json()
    assert cent_data["total_schemes"] == 15
    for s in cent_data["schemes"]:
        assert s["scope"] == "CENTRAL"

    state_res = client.get("/api/government/schemes?scope=STATE")
    assert state_res.status_code == 200
    for s in state_res.json()["schemes"]:
        assert s["scope"] == "STATE"

def test_recommendation_flow_state_adaptation():
    """Verify state-adapted scheme recommendations."""
    # West Bengal opting out of PMFBY and running BSB
    wb_rec = client.post("/api/government/recommend", json={
        "disaster_type": "Cyclone",
        "affected_asset": "Standing Crop",
        "insurance_status": "Yes",
        "state_name": "West Bengal"
    })
    assert wb_rec.status_code == 200
    wb_recs = wb_rec.json()["recommendations"]
    wb_codes = [r["scheme"]["scheme_code"] for r in wb_recs]
    assert "WB_BANGLA_SHASYA_BIMA" in wb_codes
    assert "PMFBY" not in wb_codes, "PMFBY should not be recommended for West Bengal"

    # Bihar opting out of PMFBY and running BRFSY
    br_rec = client.post("/api/government/recommend", json={
        "disaster_type": "Flood",
        "affected_asset": "Standing Crop",
        "insurance_status": "No",
        "state_name": "Bihar"
    })
    assert br_rec.status_code == 200
    br_recs = br_rec.json()["recommendations"]
    br_codes = [r["scheme"]["scheme_code"] for r in br_recs]
    assert "BR_FASAL_SAHAYATA" in br_codes
    assert "PMFBY" not in br_codes, "PMFBY should not be recommended for Bihar"

    # Andhra Pradesh prioritizing YSR Free Insurance
    ap_rec = client.post("/api/government/recommend", json={
        "disaster_type": "Cyclone",
        "affected_asset": "Standing Crop",
        "insurance_status": "Yes",
        "state_name": "Andhra Pradesh"
    })
    assert ap_rec.status_code == 200
    ap_codes = [r["scheme"]["scheme_code"] for r in ap_rec.json()["recommendations"]]
    assert "AP_YSR_FREE_INSURANCE" in ap_codes

def test_provenance_and_source_integrity():
    """Verify that every scheme has verified source metadata and official status."""
    for s in GovernmentSchemeService.SCHEMES_DATABASE:
        assert "scheme_code" in s and s["scheme_code"]
        assert "scheme_name" in s and s["scheme_name"]
        assert "official_portal_url" in s and s["official_portal_url"].startswith("http")
        assert "verified_source" in s and len(s["verified_source"]) > 5
        assert s["source_status"] in ["VERIFIED_OFFICIAL_PORTAL", "ACTIVE_DEPARTMENTAL_PROGRAM", "INACCESSIBLE_OFFLINE_REVENUE"]
        assert "helpline" in s and s["helpline"]
