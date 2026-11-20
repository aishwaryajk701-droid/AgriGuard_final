import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
res = client.get("/api/government/schemes")
print("Status code:", res.status_code)
data = res.json()
print("Total schemes returned:", data.get("total_schemes"))
for s in data.get("schemes", []):
    print(f"  [{s['scheme_code']}] {s['scheme_name']} (Helpline: {s.get('helpline')})")

print("\nTesting Intelligent Recommendation Flow for Hailstorm / Unseasonal Rain:")
rec_res = client.post("/api/government/recommend", json={
    "disaster_type": "Hailstorm",
    "affected_asset": "Standing Crop",
    "insurance_status": "Yes"
})
print("Recommendation Status:", rec_res.status_code)
rec_data = rec_res.json()
print("Total recommendations:", rec_data.get("recommendations_count"))
for r in rec_data.get("recommendations", []):
    s = r["scheme"]
    print(f"  • {s['scheme_code']}: {s['scheme_name']} -> {r['match_reason'][:80]}...")

print("\nTesting Intelligent Recommendation Flow for Soil Salinity:")
rec_res2 = client.post("/api/government/recommend", json={
    "disaster_type": "Soil Salinity",
    "affected_asset": "Soil & Land",
    "insurance_status": "No"
})
rec_data2 = rec_res2.json()
print("Soil Salinity Recommendations Count:", rec_data2.get("recommendations_count"))
for r in rec_data2.get("recommendations", []):
    s = r["scheme"]
    print(f"  • {s['scheme_code']}: {s['scheme_name']}")
