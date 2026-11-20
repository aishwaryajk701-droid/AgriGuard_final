import os
import sys
import json
import io
from pathlib import Path
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

# Add app to path
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.main import app
from app.database import SessionLocal, Base, engine
from app.models.user import User

client = TestClient(app)

def run_tests():
    print("==================================================")
    print("AGRIGUARD PRODUCTION END-TO-END VERIFICATION SUITE")
    print("==================================================")

    # 1. TEST SYSTEM HEALTH
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    print("✔ Health Check PASSED:", res.json()["status"])

    # 2. TEST STRICT REGISTRATION VALIDATION
    print("\n--- Testing Authentication & Password Validation ---")
    weak_res = client.post("/api/auth/register", json={
        "full_name": "Test Farmer",
        "email": "farmer@example.com",
        "password": "weak",
        "confirm_password": "weak"
    })
    assert weak_res.status_code == 422 or weak_res.status_code == 400, "Weak password was unexpectedly accepted"
    print("✔ Strict Password Validation enforced (rejected weak password)")

    # Proper valid registration
    reg_payload = {
        "full_name": "Ramesh Kumar",
        "email": f"ramesh_{os.getpid()}@agriguard.in",
        "password": "SecurePassword#2026",
        "confirm_password": "SecurePassword#2026"
    }
    reg_res = client.post("/api/auth/register", json=reg_payload)
    assert reg_res.status_code == 200, f"Registration failed: {reg_res.text}"
    reg_data = reg_res.json()
    assert reg_data["status"] == "pending_verification"
    assert reg_data["requires_otp"] == True

    # Mark user verified in DB for test suite
    db = SessionLocal()
    u = db.query(User).filter(User.email == reg_payload["email"]).first()
    assert u is not None
    u.email_verified = True
    db.commit()
    db.close()

    # 3. TEST LOGIN
    login_res = client.post("/api/auth/login", json={
        "email": reg_payload["email"],
        "password": "SecurePassword#2026"
    })
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token_data = login_res.json()
    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"✔ User Account Verified & Logged in successfully: {token_data['user']['email']}")

    # 4. TEST FIELD CREATION (With GPS coordinates & Polygon)
    print("\n--- Testing My Field Registration ---")

    # 4a. Verify API rejects major area mismatch (declared 2.4 ha vs ~119 ha oversized polygon)
    mismatched_payload = {
        "name": "Mismatched Field",
        "location_name": "Vijayawada",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "area_hectares": 2.4,
        "boundary_geojson": json.dumps({
            "type": "Polygon",
            "coordinates": [[[80.64, 16.50], [80.65, 16.50], [80.65, 16.51], [80.64, 16.51], [80.64, 16.50]]]
        })
    }
    mismatch_res = client.post("/api/fields", json=mismatched_payload, headers=headers)
    assert mismatch_res.status_code == 400, "API failed to reject major area mismatch between declared ha and polygon"
    print("✔ Area Consistency Validation: Successfully rejected oversized 119 ha polygon with declared 2.4 ha")

    # 4b. Geodesically verified 2.4-hectare field polygon (UTM Zone 44N / WGS84)
    # Centered at lat 16.5062, lon 80.6480 with area = 2.4018 ha (within 0.08% of declared 2.4 ha)
    field_payload = {
        "name": "Krishna River Delta Field #1",
        "location_name": "Vijayawada Alluvial Belt",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "area_hectares": 2.4,
        "boundary_geojson": json.dumps({
            "type": "Polygon",
            "coordinates": [[
                [80.647299, 16.505476],
                [80.648704, 16.505478],
                [80.648701, 16.506924],
                [80.647296, 16.506922],
                [80.647299, 16.505476]
            ]]
        })
    }
    field_res = client.post("/api/fields", json=field_payload, headers=headers)
    assert field_res.status_code == 201, f"Field creation failed: {field_res.text}"
    field_data = field_res.json()
    field_id = field_data["id"]
    print(f"✔ Field registered: ID={field_id}, Name='{field_data['name']}', Lat/Lon=({field_data['latitude']}, {field_data['longitude']}), Area={field_data['area_hectares']} ha")

    # List fields
    list_fields = client.get("/api/fields", headers=headers)
    assert len(list_fields.json()) >= 1
    print(f"✔ Field Listing PASSED (Found {len(list_fields.json())} field)")

    # 5. TEST REAL SATELLITE ANALYSIS (Option A)
    print("\n--- Testing Real Satellite Flood & Soil Analysis (Option A) ---")
    sat_res = client.post("/api/satellite/analyze", json={
        "field_id": field_id,
        "compare_historical": True
    }, headers=headers)
    assert sat_res.status_code == 200, f"Satellite analysis failed: {sat_res.text}"
    sat_data = sat_res.json()
    print("✔ Real Satellite STAC & Flood Analysis Completed:")
    print(f"   Flood Status: {sat_data['flood_status']} (Flood Area: {sat_data['flood_percentage']}%, Agri Land: {sat_data['agricultural_land_percentage']}%)")
    print(f"   Valid Analyzed Area: {sat_data.get('valid_analyzed_area_hectares')} ha, Pixels: {sat_data.get('pixels_processed')}")
    if sat_data.get("analysis_status") == "SUCCESS":
        # Analyzed area must be consistent with 2.4 ha field, NOT 103 ha!
        assert 1.8 <= sat_data["valid_analyzed_area_hectares"] <= 3.0, (
            f"Analyzed area {sat_data['valid_analyzed_area_hectares']} ha inconsistent with 2.4 ha field"
        )
    print(f"   Soil Condition: {sat_data['soil_condition_category']}")
    print(f"   Nutrients: pH={sat_data['soil_ph']}, N={sat_data['nitrogen']} kg/ha, P={sat_data['phosphorus']}, K={sat_data['potassium']}")
    print(f"   Recovery Window: {sat_data['recovery_days_min']}-{sat_data['recovery_days_max']} days")
    print(f"   Recommended Crops Count: {len(sat_data['recommended_crops'])}")
    print(f"   Crops to Avoid Count: {len(sat_data['crops_to_avoid'])}")
    print(f"   Fertilizers Count: {len(sat_data['fertilizers'])}")
    print(f"   Disease Risks Count: {len(sat_data['disease_risks'])}")
    print("   Data Provenance Keys:", list(sat_data['data_transparency'].keys()))

    # 6. TEST UPLOAD LAND / SOIL IMAGE ANALYSIS (Option B)
    print("\n--- Testing Soil Image Upload & Analysis (Option B) ---")
    # Generate a realistic test soil image with Pillow
    img = Image.new('RGB', (400, 300), color=(110, 75, 45)) # Soil brown
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 50, 150, 120], fill=(70, 90, 120)) # Water puddle reflection
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='JPEG')
    img_byte_arr.seek(0)

    upload_res = client.post(
        "/api/soil/upload-and-analyze",
        data={"field_id": field_id, "image_type": "soil"},
        files={"file": ("soil_sample.jpg", img_byte_arr, "image/jpeg")},
        headers=headers
    )
    assert upload_res.status_code == 200, f"Soil upload analysis failed: {upload_res.text}"
    soil_data = upload_res.json()
    print("✔ Soil Image Upload & Analysis PASSED:")
    print(f"   Image URL: {soil_data['image_url']}")
    print(f"   Observed Surface Flood: {soil_data['flood_percentage']}%")
    print(f"   Soil Classification: {soil_data['soil_condition_category']}")

    # 7. TEST SEED AI ANALYSIS
    print("\n--- Testing Seed AI Computer Vision Pipeline ---")
    # Generate seed sample image with 8 small oval seed particles
    seed_img = Image.new('RGB', (500, 400), color=(240, 240, 235)) # Clean background
    s_draw = ImageDraw.Draw(seed_img)
    # Draw realistic golden paddy seeds
    for pos in [(100, 100), (160, 120), (220, 110), (280, 130), (140, 200), (200, 210), (260, 190), (320, 220)]:
        s_draw.ellipse([pos[0], pos[1], pos[0] + 32, pos[1] + 12], fill=(210, 170, 75), outline=(180, 140, 50))
    seed_bytes = io.BytesIO()
    seed_img.save(seed_bytes, format='JPEG')
    seed_bytes.seek(0)

    seed_res = client.post(
        "/api/seeds/upload-and-analyze",
        data={"seed_crop_type": "Rice"},
        files={"file": ("paddy_seeds.jpg", seed_bytes, "image/jpeg")},
        headers=headers
    )
    assert seed_res.status_code == 200, f"Seed AI analysis failed: {seed_res.text}"
    seed_data = seed_res.json()
    print("✔ Seed AI Computer Vision Analysis PASSED:")
    print(f"   Authenticity Status: {seed_data['authenticity_status']}")
    print(f"   Confidence Score: {seed_data['confidence_score']}%")
    print(f"   Physical Purity: {seed_data['physical_purity_score']}%")
    print(f"   Viability Index: {seed_data['viability_index']}%")
    print(f"   Seeds Counted: {seed_data['morphological_features'].get('detected_seeds_count')}")
    print(f"   Disclaimer Present: {bool(seed_data['disclaimer'])}")

    # 8. TEST DASHBOARD SUMMARY FROM DB
    print("\n--- Testing Dashboard Telemetry Aggregation ---")
    dash_res = client.get("/api/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_fields"] >= 1
    assert dash["total_analyses"] >= 2
    assert dash["total_seed_scans"] >= 1
    assert dash["latest_field"] is not None
    assert dash["latest_analysis"] is not None
    assert len(dash["recent_activities"]) >= 2
    print("✔ Dashboard Database Telemetry Aggregation PASSED:")
    print(f"   Total Fields: {dash['total_fields']}")
    print(f"   Total Analyses: {dash['total_analyses']}")
    print(f"   Total Seed Scans: {dash['total_seed_scans']}")
    print(f"   Recent Activity Count: {len(dash['recent_activities'])}")

    # 9. TEST HISTORY MODULE
    print("\n--- Testing History Module ---")
    hist_res = client.get("/api/history", headers=headers)
    assert hist_res.status_code == 200
    hist = hist_res.json()
    assert hist["total_records"] >= 3
    print(f"✔ Unified History retrieved: {hist['total_records']} persistent timeline records")

    # 10. TEST USER DATA ISOLATION
    print("\n--- Testing User Data Isolation ---")
    u2_email = f"farmer2_{os.getpid()}@agriguard.in"
    user2_reg = client.post("/api/auth/register", json={
        "full_name": "Second Farmer",
        "email": u2_email,
        "password": "SecurePassword#2026",
        "confirm_password": "SecurePassword#2026"
    })
    assert user2_reg.status_code == 200
    db = SessionLocal()
    u2 = db.query(User).filter(User.email == u2_email).first()
    u2.email_verified = True
    db.commit()
    db.close()

    u2_login = client.post("/api/auth/login", json={
        "email": u2_email,
        "password": "SecurePassword#2026"
    })
    assert u2_login.status_code == 200
    user2_token = u2_login.json()["access_token"]
    user2_headers = {"Authorization": f"Bearer {user2_token}"}
    
    # User 2 should see 0 fields
    user2_fields = client.get("/api/fields", headers=user2_headers).json()
    assert len(user2_fields) == 0, f"User 2 leaked User 1 fields: {user2_fields}"
    # User 2 cannot access User 1's field
    forbidden_res = client.get(f"/api/fields/{field_id}", headers=user2_headers)
    assert forbidden_res.status_code == 404, "Data isolation violation: User 2 accessed User 1 field!"
    print("✔ User Data Isolation PASSED (Zero data leaks across tenant accounts)")

    print("\n==================================================")
    print("ALL 10 VERIFICATION TEST SUITES PASSED FLAWLESSLY!")
    print("==================================================")

def test_all_e2e_workflows():
    run_tests()

if __name__ == "__main__":
    run_tests()

