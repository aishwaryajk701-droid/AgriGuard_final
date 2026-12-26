# 🌱 AgriGuard — Agricultural Flood, Soil, Crop & Seed Intelligence

**AgriGuard** is a production-ready, full-stack agricultural intelligence platform engineered for farmers, agronomists, and agricultural disaster response teams. It integrates Copernicus Sentinel-1 SAR and Sentinel-2 optical remote sensing, ISRIC SoilGrids 2.0 soil telemetry, Open-Meteo Land Surface Models, dynamic rule-based crop suitability guidance, Aadhaar biometric verification, and computer-vision-based seed quality analysis.

---

## 🔬 Scientific Integrity & Data-Trust Guarantees (v2.0)

AgriGuard enforces strict data transparency, data provenance, and scientific honesty across all modules:

1. **Satellite Analysis Failure Handling**:
   - When a Sentinel-1 SAR or Sentinel-2 optical scene cannot be sampled (e.g. coordinates fall outside the orbital swath footprint), the system explicitly records `analysis_status: "DATA_UNAVAILABLE"` or `"PROCESSING_FAILED"`.
   - `flood_percentage` is safely stored as `null` rather than a misleading `0.0%`.
   - Zero processed pixels are never presented as a flood-free result.
   - Land cover classifications (agricultural, permanent water, built-up) derived from pixel ratios are suppressed with `null` values on processing failures.
   - Scene metadata is preserved separately from raster image processing measurements.

2. **Soil Properties & Crop Suitability Guidance**:
   - Missing soil pH, nitrogen, phosphorus, potassium, organic matter, moisture, or salinity remains explicitly unavailable; no hidden default numbers (e.g., pH 6.8 or 28% moisture) are substituted.
   - Modeled properties from **ISRIC SoilGrids 2.0** and **Open-Meteo Land Surface Models** are distinctly labeled with source and uncertainty tags.
   - Missing nitrogen is never claimed to be "available".
   - A field with missing telemetry is classified as `"Data Unavailable"` and is never falsely marked `"Healthy"` or given ungrounded 0–3 day readiness claims.
   - The crop recommendation system is explicitly designated as **Rule-Based Agronomic Suitability Guidance** rather than a trained black-box prediction model, and withholds specific claims when required telemetry is missing.

3. **Disaster & Multi-Hazard Telemetry**:
   - Eliminates coordinate-derived synthetic mathematical formulas for InSAR ground displacement, slope angles, and thermal radiances.
   - Live precipitation and volumetric soil moisture are retrieved from Open-Meteo Land Surface models when available.
   - Unmeasured hazards honestly display `Data Unavailable`.
   - Historical baseline events in the disaster catalogue are identified with official IDs (e.g., `HIST-CWC-2020-09-KRISHNA`), verified timestamps, and government source URLs.

4. **Field Polygon Area Consistency & Geodesic Truthfulness**:
   - Boundary polygons are validated against declared `area_hectares` using geodesic ellipsoidal geometry on the WGS84 ellipsoid.
   - Enforces consistency within a documented tolerance of ±25% (or ±0.5 ha for small plots).
   - Rejects major area mismatches (such as a 2.4 ha declared field paired with an oversized ~119 ha bounding box) with HTTP 400 Bad Request.
   - Satellite raster analysis accurately bounds pixel sampling within the user's field boundary, analyzing ~2.35 ha (235 10m Sentinel-1 pixels) for a 2.4 ha field rather than an oversized swath.

---

## 🚀 Key Modules & Capabilities

### 1. 🛡️ User Authentication & Data Isolation
- **Secure Authentication**: Bcrypt password hashing (12 rounds) and JWT session tokens.
- **Strict Password Validation**: Minimum 8 characters, requiring uppercase, lowercase, numeric digit, and special character.
- **Tenant Isolation**: Complete user data isolation — fields, images, analyses, seed scans, and audit history are strictly segregated per user account.
- **Two Roles**: Farmer and Administrator with role-based access control.

### 2. 📊 Dynamic Telemetry Dashboard
- Displays latest field analyzed, satellite/land imagery, soil sample photographs, flood status, soil recovery status, top recommended crops, and latest seed scans.
- All telemetry is aggregated live from the database with transparent provenance tags.

### 3. 🗺️ My Field & Spatial Management
- **Location Pinpointing**: Interactive Leaflet maps with OpenStreetMap and Satellite imagery tile layers.
- **GPS Integration**: One-click device GPS geolocation with coordinate refinement.
- **Polygon Boundary Tool**: Interactive vector drawing to capture field boundaries and automatically calculate surface area in hectares.
- **Sentinel-1 SAR Radar**: High-resolution microwave backscatter calibrated to decibels ($\sigma^0\text{ dB}$) with automatic speckle filtering and Otsu thresholding for flood delineation through clouds.

### 4. 🧪 Post-Flood Soil Analysis & Nutrients
- **Real Global Soil Data**: Integrated with the ISRIC SoilGrids 2.0 REST API (250m global resolution) and Open-Meteo Land Surface Models.
- **Parameters Monitored**: Soil Moisture (Volumetric %), Soil pH ($H_2O$), Total Nitrogen ($kg/ha$), Phosphorus ($kg/ha$), Potassium ($kg/ha$), Soil Organic Matter (SOM %), and Electrical Conductivity / Salinity ($dS/m$).
- **Post-Flood Dynamics**: Models nitrate denitrification/leaching losses and flood compaction.
- **Classification Categories**: *Healthy*, *Recovering*, *Moderately affected*, *Severely affected*, and *Data Unavailable*.

### 5. 🌾 Dynamic Crop Recommendation Engine
- Scores crops dynamically based on flood depth, soil moisture saturation, salinity, and pH tolerance.
- **Recommended Crops**: Suitability %, agronomic rationale, required soil type, water requirement, recovery compatibility, and vital precautions.
- **Crops to Avoid**: Highlights vulnerable crops with explicit agronomic rejection causes.

### 6. 🌿 Fertilizers & Soil Amendments
- Prescribes specific amendments tailored to diagnosed deficits: Neem-coated split Nitrogen, Zinc Sulfate ($ZnSO_4$), Agricultural Dolomitic Lime, Gypsum ($CaSO_4$), Farmyard Manure/Vermicompost, and Biofertilizers (*Rhizobium*, *PSB*).

### 7. ⏱️ Recovery & Waiting Period Planner
- Calculates drying and desaturation windows before tillage can safely commence.
- Includes pre-planting verification checklist (spade test, crumble test, anaerobic sulfur odor check).

### 8. 🐛 Disease & Pest Risk Matrix
- Assesses post-flood pathogen proliferation (*Pythium* damping-off, *Erwinia* bacterial soft rot, *Rhizoctonia* sheath blight, armyworms, aquatic snails) with risk levels and cultural/biological control measures.

### 9. 🔬 Seed AI Module
- **Live Device Camera Capture & File Upload**: Real-time camera viewfinder with optical reticle or image drag-and-drop.
- **OpenCV Computer Vision Pipeline**: Segments individual seed particles via adaptive thresholding and extracts contour aspect ratio, circularity, solidity, HSV color distribution, and surface roughness variance.
- **Authenticity Assessment**: A Genuine-vs-Fake result is returned only when a trained, binary-labeled image model is installed. Otherwise the API reports that authenticity is unassessed; visual appearance is not treated as proof of authenticity, viability, or certification.

### 10. 📜 Unified History Module
- Persistent audit trail of all field registrations, satellite passes, soil tests, and seed scans with date/time stamps and clickable detail reports.

---

## 🏗️ Architecture

```
agriguard/
├── backend/
│   ├── app/
│   │   ├── config.py              # Environment settings & STAC API URLs
│   │   ├── database.py            # SQLAlchemy engine & session dependency
│   │   ├── main.py                # FastAPI app, CORS, routes & SQLite sync
│   │   ├── models/                # User, Field, Analysis, Disaster, Seed models
│   │   ├── schemas/               # Pydantic validation schemas
│   │   ├── services/
│   │   │   ├── auth_service.py    # Direct Bcrypt hashing & JWT
│   │   │   ├── satellite_service.py # Sentinel-1 SAR & Sentinel-2 STAC
│   │   │   ├── soil_service.py    # ISRIC SoilGrids 2.0 & Open-Meteo Soil
│   │   │   ├── crop_recommender.py # Rule-based agronomic suitability engine
│   │   │   ├── disaster_service.py # Multi-hazard & historical reference events
│   │   │   └── seed_cv_service.py # OpenCV morphological feature extractor
│   │   └── routers/               # REST API endpoints (Auth, Fields, Satellite, etc.)
│   ├── migrate_v2.py              # Database schema migration & data sanitizer
│   ├── requirements.txt           # Audited Python dependencies
│   ├── test_data_trust_regression.py # 13 regression tests for data honesty
│   ├── test_sentinel1_flood.py    # 7 Sentinel-1 SAR flood processing tests
│   ├── test_identity_relief.py    # 4 Authentication & disaster relief tests
│   └── test_e2e_workflows.py      # 10 End-to-end user workflow tests
│
└── frontend/
    ├── src/
    │   ├── context/AuthContext.jsx # React auth provider & session state
    │   ├── services/api.js        # Centralized Fetch API client with Bearer token
    │   ├── components/
    │   │   ├── AuthModal.jsx      # Login & strict registration form
    │   │   ├── DashboardView.jsx  # Live telemetry & activity summary
    │   │   ├── MyFieldView.jsx    # Field management & satellite triggers
    │   │   ├── AnalysisReportView.jsx # Transparent analysis report with badges
    │   │   ├── SeedAIView.jsx     # Seed camera scanner & CV analyzer
    │   │   ├── HistoryView.jsx    # Unified timeline & report viewer
    │   │   └── AdminPortalView.jsx # Government disaster relief management
    │   ├── App.jsx                # Root app coordinator
    │   └── main.jsx               # Entrypoint
    ├── package.json
    └── vite.config.js
```

---

## ⚙️ Quick Start & Installation

### Tested Python Environments
- **Python 3.10.9** (Verified on Windows & Linux)
- **Python 3.11.x** (Verified on Google Colab)
- **Node.js 18+** / **npm 9+**

### Step 1: Backend Setup
```bash
cd backend

# Create virtual environment (optional)
python -m venv venv
# Windows:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# Install audited dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env

# Run database schema migration & data sanitizer
python migrate_v2.py

# Run all verification test suites (all 26 tests pass)
# 1. Data-Trust & Area Consistency Regressions (14 tests)
python -m pytest test_data_trust_regression.py -v

# 2. Sentinel-1 SAR Radar & Flood Processing (7 tests)
#    - Tests 1-3: Synthetic in-memory arrays (math & Otsu threshold unit tests)
#    - Tests 4-7: Real Copernicus Sentinel-1 STAC queries & real COG raster sampling
python -m pytest test_sentinel1_flood.py -v

# 3. Authentication & Disaster Relief Workflow (4 tests)
python -m pytest test_identity_relief.py -v

# 4. End-to-End Complete User Journey Workflows (1 suite / 10 workflows)
#    - Includes real Sentinel-1 SAR analysis & area mismatch rejection
python -m pytest test_e2e_workflows.py -v

# Start FastAPI backend server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation is live at: `http://127.0.0.1:8000/docs`

#### Seed authenticity model training
The training archive or directory must contain genuinely labeled image folders named `Genuine` (or `Real` / `Authentic`) and `Fake` (or `Adulterated` / `Counterfeit`). An optional held-out split may use `val/` or `test/` with the same class folders. Without a held-out folder, the script creates a deterministic class-stratified validation split.

```bash
python scripts/train_seed_model.py --dataset-zip path/to/labeled-seed-images.zip
# Or use an already extracted labeled dataset:
python scripts/train_seed_model.py --dataset-dir path/to/labeled-seed-images
```

Successful training writes `backend/models/seed_authenticity_mobilenet_v2.pth`. The workspace project snapshot is not a labeled authenticity dataset and must not be used as training data. Model scores are uncalibrated image-classifier scores, not seed certification.

#### Free public satellite and hazard feeds
The backend does not require Google Earth Engine, Google Cloud billing, credentials, or API keys for satellite and hazard analysis. `SatelliteService` queries Microsoft Planetary Computer and EarthSearch STAC catalogs for open Copernicus Sentinel-1/2 data, computes Sentinel-1 flood masks and Sentinel-2 NDVI/NDWI from the returned assets, and reports unavailable metrics explicitly when coverage or processing is unavailable.

The live dashboard uses NASA EONET open events, the USGS M4+ earthquake catalog, and Open-Meteo forecast and flood/discharge APIs. These endpoints are available at `/api/live/events`, `/api/live/earthquakes`, and `/api/live/hazards` (the last accepts optional `lat` and `lon` query parameters). API requests use bounded exponential backoff; upstream outages are reported as unavailable data rather than synthetic measurements. Volcano and landslide event detections reflect reported NASA EONET events and are not calibrated risk probabilities.

### Step 2: Frontend Setup
```bash
cd ../frontend

# Install dependencies
npm install

# Build for production
npm run build

# Start Vite development server
npm run dev
```
Open your browser at: `http://127.0.0.1:5173`

---

## 📓 Google Colab Instructions

To run and validate the complete backend in Google Colab, see the dedicated [COLAB_VALIDATION_GUIDE.md](file:///d:/final-year/COLAB_VALIDATION_GUIDE.md).

---

## 🌐 External Real APIs Used (Zero-Key Required)
- **Microsoft Planetary Computer STAC**: `https://planetarycomputer.microsoft.com/api/stac/v1` (Sentinel-1 SAR GRD)
- **Element 84 Earth Search STAC**: `https://earth-search.aws.element84.com/v1` (Sentinel-2 L2A Multispectral)
- **ISRIC SoilGrids 2.0**: `https://rest.isric.org/soilgrids/v2.0/properties/query` (Global Soil Properties)
- **Open-Meteo Land Surface Models**: `https://api.open-meteo.com/v1/forecast` (Precipitation & Soil Moisture)
- **Copernicus GloFAS**: `https://flood-api.open-meteo.com/v1/flood` (River discharge)
- **Map Tiles**: Esri World Imagery (Satellite) & OpenStreetMap Standard
#   A g r i G u a r d  
 