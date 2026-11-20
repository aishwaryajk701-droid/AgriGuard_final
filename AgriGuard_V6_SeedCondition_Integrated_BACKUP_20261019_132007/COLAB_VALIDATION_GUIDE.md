# 🔬 AgriGuard — Google Colab Validation & Deployment Guide

This guide provides exact step-by-step instructions to run, validate, and demonstrate the **AgriGuard v6** backend directly inside **Google Colab** (Python 3.10 / 3.11 runtime).

---

## ⚡ Quick Start: One-Cell Automated Verification

Run everything with a single cell in Google Colab:

```python
# Upload AgriGuard_Validated_Project_v6.zip, extract, and execute master verification
import os, zipfile
from google.colab import files

zip_path = "AgriGuard_Validated_Project_v6.zip"
if not os.path.exists(zip_path):
    print("Please upload AgriGuard_Validated_Project_v6.zip:")
    files.upload()

extract_dir = "/content/agriguard"
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(extract_dir)

# Install requirements
!pip install --quiet --upgrade pip
!pip install --quiet -r /content/agriguard/backend/requirements.txt

# Run complete master test pyramid (34 Pytest Unit Tests + 10 E2E Workflows)
!python /content/agriguard/validate_project.py
```

---

## 📋 Tested Environments & Compatibility

- **Python Version**: Tested and verified on **Python 3.10.9** and **Python 3.11.x**.
- **Dependencies**: Fully audited and pinned in `backend/requirements.txt` to eliminate startup crashes.
- **Data-Trust Guarantee**: Zero fabricated measurements. Failed satellite analyses produce `DATA_UNAVAILABLE` (null flood percentage), missing soil metrics remain explicitly unmeasured, and reference events are historical baselines.

---

## 🚀 Step-by-Step Google Colab Execution

Create a new Google Colab notebook (GPU not required; standard CPU runtime is sufficient).

### Cell 1: Upload and Extract Project ZIP

```python
# 1. Upload AgriGuard_Validated_Project_v6.zip to Colab files (left pane)
import os
import zipfile

zip_path = "AgriGuard_Validated_Project_v6.zip"
if not os.path.exists(zip_path):
    from google.colab import files
    print("Please upload AgriGuard_Validated_Project_v6.zip:")
    uploaded = files.upload()

# Unzip project
extract_dir = "/content/agriguard"
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(extract_dir)

print(f"✅ Extracted AgriGuard into {extract_dir}")
%cd /content/agriguard/backend
```

---

### Cell 2: Install All Audited Backend Dependencies

```python
# Install exact compatible requirements
!pip install --quiet --upgrade pip
!pip install --quiet -r requirements.txt

# Verify critical imports
import fastapi
import sqlalchemy
import pydantic_settings
import jose
import passlib
import bcrypt
import cv2
import rasterio
import shapely
import pyproj
import sklearn
import joblib

# Verify packaged ML seed model load with sklearn 1.7.2
model = joblib.load("app/models/ml/seed_classifier_gb.joblib")
print(f"✅ Loaded seed classifier: {type(model).__name__} (features: {model.n_features_in_})")
print(f"✅ Scikit-learn version: {sklearn.__version__} | Pyproj version: {pyproj.__version__}")
print("✅ All required backend libraries imported successfully with 0 missing modules!")
```

---

### Cell 3: Environment Setup & Database Migration

```python
import os
import shutil

# Copy environment template if .env does not exist
if not os.path.exists(".env"):
    shutil.copy(".env.example", ".env")
    print("✅ Created .env from .env.example")

# Run database migration (adds status columns and sanitizes legacy records)
!python migrate_v2.py
```

---

### Cell 4: Run the Complete Scientific Data-Trust Test Suite

Run all test suites to verify system integrity and zero-fabrication guarantees:

```python
# 1. Scientific Data-Trust & Honesty Regression Tests (14/14 tests)
#    Includes area consistency validation and major polygon mismatch rejection
!python -m pytest test_data_trust_regression.py -v

# 2. Sentinel-1 SAR & Flood Processing Verification (9/9 tests)
#    Tests 1-5: ESA LUT calibration, nodata exclusion, boundary rejection, synthetic arrays, permanent water
#    Tests 6-9: Real Sentinel-1 STAC queries, SAS signing, outside swath handling, real GCP raster window extraction
!python -m pytest test_sentinel1_flood.py -v

# 3. Authentication & Disaster Relief Workflow Verification (4/4 tests)
!python -m pytest test_identity_relief.py -v

# 4. Soil Science Telemetry & Comparator Regression Tests (7/7 tests)
#    Tests SoilGrids scale factors, dimensional nitrogen stock calculation, nearby grid fallback,
#    geodesic distance, cache TTL, provenance truthfulness, and Soil Health Card comparability rules
!python -m pytest test_soil_science_regression.py -v

# 5. Optional Soil Reference Record Comparator Tool Check
!python scripts/compare_soil_records.py

# 6. End-to-End Complete User Journey Tests (10/10 sub-workflows)
#    Tests full registration, 2.4 ha field boundary registration, real Sentinel-1 SAR analysis,
#    area mismatch rejection, soil assessment, crop recommendations, and data isolation.
!python test_e2e_workflows.py
```

---

### Cell 5: Launch FastAPI Server & Expose via Public Tunnel

To interact with the live FastAPI backend or connect your local frontend to Colab:

#### Option A: Using `pyngrok` (Recommended)

```python
!pip install --quiet pyngrok

from pyngrok import ngrok
import nest_asyncio
import uvicorn
import threading

# Set your free ngrok auth token if available (or use public tunnel)
# ngrok.set_auth_token("YOUR_NGROK_TOKEN")

# Open HTTP tunnel on port 8000
public_url = ngrok.connect(8000).public_url
print(f"🚀 AgriGuard Backend is publicly reachable at: {public_url}")
print(f"📖 Interactive Swagger Docs: {public_url}/docs")

# Start Uvicorn in background thread
import subprocess
server_process = subprocess.Popen(["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"])
print(f"✅ Uvicorn server started with PID {server_process.pid}")
```

#### Option B: Using `localtunnel` (Zero-Token Alternative)

```python
# Install localtunnel via npm
!npm install -g localtunnel

# Start uvicorn in background
import subprocess
server_process = subprocess.Popen(["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"])

# Expose port 8000
!npx localtunnel --port 8000
```

---

### Cell 6: Verify Live Backend Endpoints from Python

```python
import requests
import json

base_url = "http://127.0.0.1:8000"

# 1. Health Endpoint
health = requests.get(f"{base_url}/api/health").json()
print("Health Status:", health)

# 2. Sentinel-1 Real STAC Scene Search (Krishna Delta, Andhra Pradesh)
scenes_res = requests.get(f"{base_url}/api/satellite/scenes?lat=16.50&lon=80.64&limit=2")
print("\nSentinel-1 Scene Search Status:", scenes_res.status_code)
if scenes_res.status_code == 200:
    scenes = scenes_res.json()
    print(f"Found {len(scenes)} real Sentinel-1 scenes:")
    for s in scenes:
        print(f" - ID: {s.get('id')} | Date: {s.get('properties', {}).get('datetime')}")

# 3. Reference Disaster Baselines (Transparent historical alerts)
alerts_res = requests.get(f"{base_url}/api/disasters/alerts?lat=16.50&lon=80.64")
print("\nDisaster Alerts Status:", alerts_res.status_code)
if alerts_res.status_code == 200:
    alerts = alerts_res.json()
    print(f"Total alerts returned: {len(alerts)}")
    for a in alerts[:2]:
        print(f" - {a.get('hazard_type')}: {a.get('alert_status')} (Historical Ref: {a.get('is_historical_reference')})")
```

---

## 💻 Connecting Local Frontend to Google Colab Backend

If you run the backend on Colab and want to interact with the frontend on your local machine:

1. Copy the public tunnel URL from Cell 5 (e.g., `https://abc-123.ngrok-free.app`).
2. On your local machine, open `frontend/.env` (or create one):
   ```env
   VITE_API_URL=https://abc-123.ngrok-free.app/api
   ```
3. Start the local frontend:
   ```bash
   cd frontend
   npm run dev
   ```
4. Access `http://localhost:5173`. All requests will now communicate with your Colab backend.
