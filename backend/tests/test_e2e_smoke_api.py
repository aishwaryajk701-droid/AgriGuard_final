import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_api_root_or_health():
    response = client.get("/")
    assert response.status_code in [200, 404]

def test_government_schemes_endpoints():
    # 1. States endpoint
    res_states = client.get("/api/government/states")
    assert res_states.status_code == 200
    data_states = res_states.json()
    assert data_states["total_states_and_uts"] == 36
    state_names = [s["state_name"] for s in data_states["states_and_uts"]]
    assert "West Bengal" in state_names
    assert "Bihar" in state_names
    assert "Tamil Nadu" in state_names

    # 2. Hazards endpoint
    res_hazards = client.get("/api/government/hazards")
    assert res_hazards.status_code == 200
    data_hazards = res_hazards.json()
    assert "Flood" in data_hazards["hazards"]
    assert "Drought" in data_hazards["hazards"]

    # 3. Schemes listing
    res_schemes = client.get("/api/government/schemes")
    assert res_schemes.status_code == 200
    data_schemes = res_schemes.json()
    assert data_schemes["total_schemes"] == 60
    assert len(data_schemes["schemes"]) == 60

    # 4. State-filtered listing
    res_wb = client.get("/api/government/schemes?state=West%20Bengal")
    assert res_wb.status_code == 200
    wb_codes = [s["scheme_code"] for s in res_wb.json()["schemes"]]
    assert "WB_BANGLA_SHASYA_BIMA" in wb_codes

    # 5. Recommendation adaptation for opted-out state (West Bengal)
    res_rec = client.post("/api/government/recommend", json={
        "disaster_type": "Cyclone",
        "affected_asset": "Standing Crop",
        "insurance_status": "Yes",
        "state_name": "West Bengal"
    })
    assert res_rec.status_code == 200
    rec_codes = [r["scheme"]["scheme_code"] for r in res_rec.json()["recommendations"]]
    assert "WB_BANGLA_SHASYA_BIMA" in rec_codes
    assert "PMFBY" not in rec_codes  # West Bengal opted out of Central PMFBY

def test_disaster_endpoints():
    # 1. General listing
    res = client.get("/api/disasters")
    assert res.status_code == 200
    data = res.json()
    assert "events" in data
    assert isinstance(data["events"], list)
    assert data["total_events"] >= 0

    # 2. Filtered by type
    res_flood = client.get("/api/disasters?disaster_type=Flood")
    assert res_flood.status_code == 200
    data_flood = res_flood.json()
    for ev in data_flood["events"]:
        assert ev["disaster_type"].lower() == "flood"

def test_seed_ai_endpoints_status():
    res = client.get("/api/seeds/history")
    # Endpoint responds with 200 or 401 depending on optional auth
    assert res.status_code in [200, 401]

def test_soil_analysis_validation():
    # Calling analyze-land with empty body requires auth or validates body
    res = client.post("/api/soil/analyze-land", json={})
    assert res.status_code in [400, 401, 422]

def test_crops_recommendation_requires_auth_or_valid_id():
    res = client.get("/api/crops/recommendations/99999")
    assert res.status_code in [401, 404]

def test_satellite_scenes_endpoint():
    res = client.get("/api/satellite/scenes?lat=16.5&lon=80.6")
    assert res.status_code in [200, 401]
