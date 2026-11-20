import os
import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine, get_db, SessionLocal
from app.models.user import User

client = TestClient(app)

# Helper to override DB if needed, but TestClient uses the real DB here. 
# We'll just create unique users for tests.
import uuid
from unittest.mock import patch

def _register_and_login_farmer():
    email = f"farmer_{uuid.uuid4().hex}@test.com"
    # Registration should require OTP and force farmer role
    with patch("app.routers.auth.send_email_otp", return_value=(True, "Mock email dispatched")):
        res = client.post("/api/auth/register", json={
            "full_name": "Test Farmer",
            "email": email,
            "password": "Password@123",
            "confirm_password": "Password@123",
            "role": "farmer"
        })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "pending_verification"
    assert data["requires_otp"] == True

    # In test environment, fetch user and set email_verified = True
    db = SessionLocal()
    user_db = db.query(User).filter(User.email == email).first()
    assert user_db is not None
    assert user_db.role == "farmer"
    user_db.email_verified = True
    db.commit()
    db.refresh(user_db)
    db.close()

    # Login
    res = client.post("/api/auth/login", json={
        "email": email,
        "password": "Password@123"
    })
    assert res.status_code == 200
    token = res.json()["access_token"]
    user = res.json()["user"]
    return token, user

def test_farmer_registration_and_login():
    token, user = _register_and_login_farmer()
    assert token is not None
    assert user["role"] == "farmer"

def test_mock_verification_workflow():
    token, user = _register_and_login_farmer()
    headers = {"Authorization": f"Bearer {token}"}

    # Initiate without consent
    res = client.post("/api/auth/identity/initiate", json={"aadhaar_number": "123412341234", "consent": False}, headers=headers)
    assert res.status_code == 400

    # Initiate with consent
    res = client.post("/api/auth/identity/initiate", json={"aadhaar_number": "123412341234", "consent": True}, headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["is_mock"] == True
    txn_id = data["txn_id"]
    dev_otp = data["dev_mock_otp"]

    # Verify with wrong OTP
    res = client.post("/api/auth/identity/verify", json={"txn_id": txn_id, "otp": "000000"}, headers=headers)
    assert res.status_code == 400

    # Verify with correct OTP
    res = client.post("/api/auth/identity/verify", json={"txn_id": txn_id, "otp": dev_otp}, headers=headers)
    assert res.status_code == 200
    verified_user = res.json()
    assert verified_user["identity_verification_status"] == "TEST_VERIFIED"
    
def test_production_refuses_mock():
    token, user = _register_and_login_farmer()
    headers = {"Authorization": f"Bearer {token}"}

    os.environ["AGRIGUARD_ENV"] = "production"
    if "UIDAI_PROVIDER_KEY" in os.environ:
        del os.environ["UIDAI_PROVIDER_KEY"]

    # Should fail for missing credentials
    res = client.post("/api/auth/identity/initiate", json={"aadhaar_number": "123412341234", "consent": True}, headers=headers)
    assert res.status_code == 501
    assert "NOT CONFIGURED" in res.json()["detail"]

    # Should fail for pending onboarding even if key exists
    os.environ["UIDAI_PROVIDER_KEY"] = "fake_key"
    res = client.post("/api/auth/identity/initiate", json={"aadhaar_number": "123412341234", "consent": True}, headers=headers)
    assert res.status_code == 501
    assert "pending production onboarding" in res.json()["detail"]

    os.environ["AGRIGUARD_ENV"] = "development"

def test_flood_application_and_admin_workflow():
    token_farmer1, u1 = _register_and_login_farmer()
    token_farmer2, u2 = _register_and_login_farmer()
    h1 = {"Authorization": f"Bearer {token_farmer1}"}
    h2 = {"Authorization": f"Bearer {token_farmer2}"}
    
    # Create field for farmer 1
    res = client.post("/api/fields", json={"name": "Test Field", "location_name": "Test", "latitude": 10.0, "longitude": 10.0}, headers=h1)
    field_id = res.json()["id"]

    # Submit damage report
    res = client.post("/api/disasters/report-damage", data={
        "field_id": field_id,
        "disaster_type": "Flood",
        "damage_categories": '["Waterlogging"]',
        "description": "Heavy flood"
    }, headers=h1)
    assert res.status_code == 200
    
    # Get my applications
    res = client.get("/api/disasters/applications/me", headers=h1)
    assert res.status_code == 200
    apps = res.json()
    assert len(apps) > 0
    app_id = apps[0]["id"]
    
    # Farmer 2 cannot see Farmer 1's applications (via /me it only shows their own)
    res2 = client.get("/api/disasters/applications/me", headers=h2)
    assert len(res2.json()) == 0
    
    # Farmer 1 cannot review apps (needs admin)
    res_review = client.put(f"/api/disasters/admin/applications/{app_id}/status", json={"status": "APPROVED", "admin_notes": "Looks good"}, headers=h1)
    assert res_review.status_code == 403

if __name__ == "__main__":
    pytest.main(["-v", "test_identity_relief.py"])
