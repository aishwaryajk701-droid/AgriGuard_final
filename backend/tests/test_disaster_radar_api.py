import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth_service import get_current_user
from app.models.user import User

# Mock authenticated user for tests
mock_user = User(id=1, email="farmer@agriguard.in", full_name="Ramesh Kumar", role="FARMER")
app.dependency_overrides[get_current_user] = lambda: mock_user

client = TestClient(app)

def test_disaster_filters():
    # 1. Test All Disasters
    r = client.get("/api/disasters")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "success"
    assert data["total_events"] >= 15
    print(f"PASS: /api/disasters returned {data['total_events']} events.")

    # 2. Test Drought Filter
    r = client.get("/api/disasters?disaster_type=Drought")
    assert r.status_code == 200
    data = r.json()
    assert data["total_events"] >= 3
    for ev in data["events"]:
        assert "drought" in ev["disaster_type"].lower()
    print("PASS: Drought filter verified.")

    # 3. Test Landslide Filter
    r = client.get("/api/disasters?disaster_type=Landslide")
    assert r.status_code == 200
    data = r.json()
    assert data["total_events"] >= 3
    for ev in data["events"]:
        assert "landslide" in ev["disaster_type"].lower()
    print("PASS: Landslide filter verified.")

    # 4. Test State Filter (Kerala)
    r = client.get("/api/disasters?state_name=Kerala")
    assert r.status_code == 200
    data = r.json()
    assert data["total_events"] >= 2
    for ev in data["events"]:
        assert "kerala" in ev["location_name"].lower() or "kerala" in ev["title"].lower()
    print("PASS: State name (Kerala) filter verified.")

    # 5. Test Severity Filter (SEVERE)
    r = client.get("/api/disasters?severity=SEVERE")
    assert r.status_code == 200
    data = r.json()
    assert data["total_events"] >= 3
    for ev in data["events"]:
        assert ev["severity"] == "SEVERE"
    print("PASS: Severity (SEVERE) filter verified.")

    # 6. Test Limit Filter
    r = client.get("/api/disasters?limit=4")
    assert r.status_code == 200
    data = r.json()
    assert len(data["events"]) == 4
    print("PASS: Limit filter verified.")

def test_single_satellite_multi_hazard_scan():
    # Test scan on coordinates
    payload = {
        "latitude": 16.5062,
        "longitude": 80.6480,
        "area_hectares": 3.5,
        "location_name": "Krishna Delta Farmland"
    }
    r = client.post("/api/satellite/scan-coordinates", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert "hazards" in data
    hazards = data["hazards"]
    expected_hazards = ["earthquake", "flood", "drought", "volcano", "heavy_rain", "landslide"]
    for h in expected_hazards:
        assert h in hazards, f"Missing hazard: {h}"
        assert "status" in hazards[h]
        assert "score_percentage" in hazards[h]
        assert "satellite_metrics" in hazards[h]
        assert "farm_vulnerabilities" in hazards[h]
        assert "action_points" in hazards[h]
        assert len(hazards[h]["action_points"]) >= 3
    
    # Verify explicit Data Unavailable for unmeasured items
    assert "Data Unavailable" in str(hazards["earthquake"]["satellite_metrics"]["SAR Phase Coherence"])
    assert "Data Unavailable" in str(hazards["drought"]["satellite_metrics"]["Vegetation Condition Index (VCI)"])
    assert "Data Unavailable" in str(hazards["volcano"]["satellite_metrics"]["SWIR Band 12 Thermal Radiance"])
    assert "Data Unavailable" in str(hazards["landslide"]["satellite_metrics"]["DEM Topographic Slope Gradient"])
    print("PASS: Single Satellite Multi-Hazard scan for all 6 hazards with Data Transparency verified.")

if __name__ == "__main__":
    test_disaster_filters()
    test_single_satellite_multi_hazard_scan()
    print("ALL API VERIFICATIONS PASSED SUCCESSFULLY.")
