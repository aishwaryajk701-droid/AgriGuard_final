import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth_service import get_current_user
from app.models.user import User

client = TestClient(app)

def test_my_field_canonical_latest_analysis_success():
    # Field 1 belongs to user_id=3
    mock_user = User(id=3, email="farmer3@agriguard.in", full_name="Ramesh Delta", role="FARMER")
    app.dependency_overrides[get_current_user] = lambda: mock_user

    try:
        response = client.get("/api/fields/1/latest-analysis")
        assert response.status_code == 200, f"Expected 200 but got {response.status_code}: {response.text}"
        data = response.json()
        assert data is not None, "Field 1 has analyses, response should not be null"
        assert data["field_id"] == 1, f"Expected field_id=1 but got {data['field_id']}"
        assert data["user_id"] == 3
        assert "soil_condition_category" in data
        assert "flood_status" in data
        assert "nitrogen" in data
        assert "recommended_crops" in data
        assert isinstance(data["recommended_crops"], list)
        print("PASS: /api/fields/1/latest-analysis returned canonical analysis with field_id=1")
    finally:
        app.dependency_overrides.pop(get_current_user, None)

def test_my_field_analyses_history_scoped_to_field():
    mock_user = User(id=3, email="farmer3@agriguard.in", full_name="Ramesh Delta", role="FARMER")
    app.dependency_overrides[get_current_user] = lambda: mock_user

    try:
        response = client.get("/api/fields/1/analyses")
        assert response.status_code == 200, f"Expected 200 but got {response.status_code}: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        for item in data:
            assert item["field_id"] == 1, f"Found leaked scan belonging to field {item['field_id']} instead of 1!"
            assert item["user_id"] == 3

        history_response = client.get("/api/fields/1/analysis-history")
        assert history_response.status_code == 200, (
            f"Expected 200 from analysis-history but got "
            f"{history_response.status_code}: {history_response.text}"
        )
        history_data = history_response.json()
        assert isinstance(history_data, list)
        assert [item["id"] for item in history_data] == [item["id"] for item in data]
        print(f"PASS: /api/fields/1/analyses returned {len(data)} scans, all strictly scoped to field_id=1")
    finally:
        app.dependency_overrides.pop(get_current_user, None)

def test_field_analysis_payload_is_persisted_and_returned():
    mock_user = User(id=3, email="farmer3@agriguard.in", full_name="Ramesh Delta", role="FARMER")
    app.dependency_overrides[get_current_user] = lambda: mock_user
    payload = {
        "analysis_type": "live_polygon",
        "soil_context": {"soil_moisture": 24.5, "soil_ph": 6.8},
        "anomaly_triggers": {"flood": {"triggered": False, "score": 0.12}},
        "satellite": {"provider": "Sentinel-1", "flood_percentage": 2.5},
        "schemes": {"schemes": [{"scheme_code": "PMFBY"}]},
    }

    try:
        response = client.post("/api/fields/1/analyses", json=payload)
        assert response.status_code == 201, f"Unexpected response: {response.text}"
        saved = response.json()
        assert saved["field_id"] == 1
        assert saved["user_id"] == 3
        assert saved["analysis_payload"] == payload

        latest = client.get("/api/fields/1/latest-analysis")
        assert latest.status_code == 200
        assert latest.json()["analysis_payload"] == payload

        history = client.get("/api/fields/1/analysis-history")
        assert history.status_code == 200
        assert history.json()[0]["analysis_payload"] == payload
    finally:
        app.dependency_overrides.pop(get_current_user, None)

def test_my_field_unauthorized_user_isolation():
    # User 999 does not own Field 1
    mock_intruder = User(id=999, email="intruder@test.in", full_name="Intruder User", role="FARMER")
    app.dependency_overrides[get_current_user] = lambda: mock_intruder

    try:
        response = client.get("/api/fields/1/latest-analysis")
        assert response.status_code == 404, f"Expected 404 for unauthorized user but got {response.status_code}"
        
        response_hist = client.get("/api/fields/1/analyses")
        assert response_hist.status_code == 404, f"Expected 404 for unauthorized user history but got {response_hist.status_code}"
        print("PASS: Unauthorized access to other users' fields is blocked with HTTP 404")
    finally:
        app.dependency_overrides.pop(get_current_user, None)

def test_my_field_non_existent_field():
    mock_user = User(id=3, email="farmer3@agriguard.in", full_name="Ramesh Delta", role="FARMER")
    app.dependency_overrides[get_current_user] = lambda: mock_user

    try:
        response = client.get("/api/fields/99999/latest-analysis")
        assert response.status_code == 404
        print("PASS: Non-existent field returns HTTP 404")
    finally:
        app.dependency_overrides.pop(get_current_user, None)
