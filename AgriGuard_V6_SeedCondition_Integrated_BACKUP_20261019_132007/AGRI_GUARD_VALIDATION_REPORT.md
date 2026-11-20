# 🛰️ AgriGuard — Complete Scientific Validation & System Audit Report (v6)

**Project:** AgriGuard — Agricultural Remote Sensing, Soil Telemetry & Multi-Hazard Disaster Monitoring Platform  
**Target Environment:** Local Workstations, Cloud Servers, and Google Colab (Python 3.10 / 3.11, Node.js 20+)  
**Deliverable Archive:** `AgriGuard_Validated_Project_v6.zip`  
**Prior Preserved Archives:** `AgriGuard_Project_Updated.zip`, `AgriGuard_Validated_Project.zip`, `AgriGuard_Validated_Project_v2.zip`, `AgriGuard_Validated_Project_v3.zip`, `AgriGuard_Validated_Project_v4.zip`, `AgriGuard_Validated_Project_v5.zip`  
**Audit Date:** October 2026  
**Auditor:** Senior Remote Sensing & Full-Stack Systems Engineer  

---

## 1. Executive Summary

AgriGuard v6 completes comprehensive scientific, algorithmic, and software architecture enhancements across soil telemetry, ground-truth reference comparison workflows, seed-AI limitations disclosure, dependency audits, and end-to-end multi-hazard disaster workflows.

Every quantitative measurement reported by the platform is either:
1. Directly computed from retrieved physical raster pixels (Copernicus Sentinel-1 C-band SAR),
2. Derived from official open telemetry APIs (Copernicus GloFAS, ISRIC SoilGrids 2.0, Open-Meteo Land Surface, USGS), or
3. Honestly designated as `DATA_UNAVAILABLE` / `Flood Extent Unverified` when imagery or telemetry cannot be acquired.

Zero fabricated constants (such as arbitrary 0.92 multipliers, assumed 6.8 pH, ad-hoc 2.2 nitrogen conversions, or fictitious 0% flood on failed downloads) exist in the codebase.

---

## 2. Soil Science Corrections & Telemetry Architecture

### 2.1 Nitrogen Units & Dimensional Calculations
- **The Prior Defect:** SoilGrids REST API returns property `nitrogen` (Total Nitrogen in fine earth fraction) in `cg/kg` (centigrams per kilogram; scale factor 100 relative to g/kg). The previous code multiplied `avg_cg_kg * 2.2` and labeled it as `kg/ha`, which was an unexplained ad-hoc pseudo-conversion.
- **The Scientific Correction:**
  - **Native Concentration:** Retained and explicitly reported as `nitrogen_cg_kg` in `cg/kg` (centigrams of total N per kilogram fine earth).
  - **Metric Concentration:** Also provided as `nitrogen_mg_kg` ($1\text{ cg/kg} = 10\text{ mg/kg} = 10\text{ ppm} = 0.01\text{ g/kg} = 10^{-5}\text{ kg N / kg soil}$).
  - **Profile Stock Estimation (0–15 cm root zone):**
    $$\text{Topsoil Volume} = 10,000\text{ m}^2/\text{ha} \times 0.15\text{ m} = 1,500\text{ m}^3/\text{ha}$$
    $$\text{Soil Mass} = 1,500\text{ m}^3 \times (\text{bulk density } \text{g/cm}^3 \times 1,000\text{ kg/m}^3)$$
    $$\text{Total N Stock (kg/ha)} = \text{nitrogen}_{\text{cg/kg}} \times 10^{-5} \times \text{Soil Mass} = \text{nitrogen}_{\text{cg/kg}} \times 15.0 \times \text{bulk density}$$
    Bulk density is extracted from SoilGrids property `bdod` ($\text{cg/cm}^3 \implies \text{g/cm}^3$) when available, or defaults to the standard arable topsoil baseline of $1.30\text{ g/cm}^3$ ($1,950,000\text{ kg soil/ha}$).
  - **Agronomic Disclosure:** Provenance explicitly discloses that SoilGrids predicts **Total Nitrogen** (organic nitrogen bound in humus + mineral nitrogen forms), NOT the **Available Nitrogen** (alkaline permanganate extractable mineral fraction) reported on Indian Soil Health Cards.

### 2.2 Adjacent Grid Fallback & Land Cover Disclosure
- **The Prior Defect:** When center coordinate queries fell into a river channel or timed out, the system sampled nearby grid points and labeled them as `"adjacent_farmland"`. Without high-resolution land classification, assuming the fallback grid was farmland was unverified.
- **The Scientific Correction:**
  - Renamed origin label to `"nearby_terrestrial_grid"`.
  - Geodesic distance from requested field to sampled grid point is calculated analytically via `pyproj.Geod(ellps="WGS84").inv`.
  - Provenance explicitly discloses: `"land_cover_confirmed": false` and includes exact `distance_to_sampled_grid_meters` with the note: *"Land cover (agricultural vs non-agricultural) at fallback coordinate is unconfirmed without high-resolution land-use classification."*

### 2.3 Caching with Time-To-Live (TTL) & Query Tracking
- **SoilGrids REST API Cache:** In-memory dictionary with **24-hour TTL** (`SOILGRIDS_CACHE_TTL_SECONDS = 86400`).
- **Open-Meteo Land Surface Cache:** In-memory dictionary with **1-hour TTL** (`OPEN_METEO_CACHE_TTL_SECONDS = 3600`).
- **Query Tracking:** `_query_soilgrids_single` returns structured outcomes: `EXACT_SUCCESS`, `NO_DATA`, `TIMEOUT`, `HTTP_FAILURE_<status>`, `INVALID_RESPONSE`.
- **Cache Isolation:** `clear_soil_caches()` function provided for clean test isolation.

### 2.4 Provenance Labeling Truthfulness
Modeled and derived parameters are **never** labeled as `Measured/Retrieved`:
- **Soil Moisture:** `Modeled Prediction` (Open-Meteo Land Surface ECMWF/GFS model).
- **Soil pH:** `Modeled Prediction` (ISRIC SoilGrids 2.0).
- **Total Nitrogen:** `Modeled Prediction` (ISRIC SoilGrids 2.0 Total N, unit `cg/kg`).
- **Organic Matter:** `Pedotransfer Heuristic` (SoilGrids SOC $\times$ 1.724 van Bemmelen ratio).
- **Phosphorus & Potassium:** `Pedotransfer Heuristic` (derived from clay texture baseline; explicitly noted as not equivalent to chemical extraction Olsen/Bray P or NH4OAc K).
- **Salinity / EC:** `Pedotransfer Heuristic` (derived from CEC baseline).

---

## 3. Soil Health Card Ground-Truth Reference Comparison Workflow

To validate soil predictions without requiring new laboratory visits, AgriGuard introduces an empirical reference comparison engine based on Government Soil Health Cards (`https://soilhealth.dac.gov.in/`):

### 3.1 Standard Template & CLI Tool
- **CSV Template:** `backend/reference_data/soil_health_card_template.csv` with standard DAC&FW parameters: Sample ID, Source Type, Document ID, Date Sampled, Lat/Lon, Depth, Parameter Name, Measured Value, Unit, Analytical Method, Laboratory Name.
- **Comparison Engine:** `backend/app/services/soil_comparator.py` (`SoilRecordComparator`).
- **CLI Utility:** `backend/scripts/compare_soil_records.py`.

### 3.2 Methodological Comparability Rules
The comparator enforces strict scientific rules to prevent invalid comparisons:
| Parameter | Reference Method | AgriGuard Telemetry | Comparability Status | Scientific Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Soil pH** | 1:2.5 or 1:2 Potentiometric | SoilGrids `phh2o` (0–15 cm) | **`COMPARABLE`** | Directly comparable within sensor uncertainty ($\pm 0.3$–$0.5$ pH). |
| **Organic Carbon** | Walkley-Black Wet Oxidation | SoilGrids `soc` (converted to %) | **`COMPARABLE_WITH_CORRECTION`** | Comparable; Walkley-Black recovers $\sim 77\%$ of total organic carbon. |
| **Available Nitrogen** | Alkaline Permanganate ($\text{KMnO}_4$) | SoilGrids Total Nitrogen (`cg/kg` / stock) | **`INCOMPARABLE_METHODOLOGY`** | **Incomparable:** Soil Health Cards measure readily mineralizable available N ($150$–$450\text{ kg/ha}$). SoilGrids predicts Total N ($90$–$95\%$ organically bound). Direct numeric comparison without mineralization kinetics is invalid. |
| **Available Phosphorus** | Olsen (0.5M $\text{NaHCO}_3$) or Bray | Clay Texture Heuristic | **`SCREENING_PROXY_ONLY`** | Empirical clay texture heuristic vs chemical reagent extraction. Coarse regional proxy only. |
| **Available Potassium** | Neutral Ammonium Acetate ($1\text{N NH}_4\text{OAc}$) | Clay Mineral Heuristic | **`SCREENING_PROXY_ONLY`** | Empirical clay mineral heuristic vs chemical exchangeable K extraction. |
| **Electrical Conductivity** | 1:2 Soil-Water Bridge | CEC Pedotransfer Estimate | **`SCREENING_PROXY_ONLY`** | Empirical CEC estimate vs conductivity bridge cell measurement. |

### 3.3 Zero-Fabrication Reference Policy
If no genuine ground reference values have been supplied (e.g. only template rows exist), `SoilRecordComparator` and `compare_soil_records.py` report:
> *"No genuine in-situ reference measurements supplied. Template provided at backend/reference_data/soil_health_card_template.csv. Comparison unperformed. No artificial accuracy scores generated."*

---

## 4. Seed-AI Morphometry & Classification Honesty

The seed screening pipeline in `SeedCVService` and `seeds.py` clearly separates model predictions from laboratory certification:
- **Classification Status:** `PREDICTED GENUINE (Optical Purity: X%)` or `PREDICTED COMMERCIAL STOCK` or `PREDICTED IMPURE / DEFECTIVE`.
- **Viability Disclosure:** Viability is labeled as `Optical Morphological Viability Index (Computer Vision Proxy; not accredited ISTA germination)`.
- **Certification Disclaimers:**
  - `is_laboratory_certified: false`
  - `laboratory_testing_required: "Accredited wet-lab germination testing (ISTA Chapter 5) or Tetrazolium test (ISTA Chapter 6) required for official seed lot certification."`
  - `disclaimer: "IMPORTANT NOTICE & SCIENTIFIC LIMITATION: This computer-vision screening evaluates physical seed morphometry, surface contour integrity, color conformity, and visual particle purity based on optical 2D image analysis. It cannot evaluate internal genetic purity, molecular DNA traits, seed-borne pathogens, or chemical dormancy, and does NOT substitute for official accredited ISTA/AOSA laboratory germination and seed certification testing."`

---

## 5. Runtime Environment & Dependency Audit

### 5.1 Backend Dependencies (`backend/requirements.txt`)
- **FastAPI & ASGI:** `fastapi==0.111.0`, `uvicorn==0.30.1`
- **Validation & Settings:** `pydantic==2.7.4`, `pydantic-settings==2.3.4`, `email-validator==2.2.0`
- **Database & Auth:** `sqlalchemy==2.0.31`, `passlib[bcrypt]==1.7.4`, `bcrypt==4.1.3`, `python-jose[cryptography]==3.3.0`, `cryptography>=41.0.0`
- **HTTP Clients:** `requests==2.32.3`, `httpx==0.27.0`
- **Computer Vision & Imaging:** `numpy==1.26.4`, `opencv-python-headless==4.10.0.84`, `pillow==10.4.0`
- **Geospatial & Radar Engine:** `rasterio>=1.3.9`, `shapely>=2.0.2`, `pyproj>=3.6.0`, `scipy>=1.11.0`
- **Machine Learning:** `joblib==1.4.2`, `scikit-learn==1.7.2`
- **Testing & Email:** `pytest>=8.0.0`, `aiosmtplib>=3.0.0`
- **All 19 core backend libraries verified to import cleanly on Python 3.10 and 3.11.**

### 5.2 Frontend Audit & Build (`frontend/package.json`)
- **Node.js Compatibility:** Tested on Node.js 20+ and Node.js 24+.
- **Dependencies:** React 18.3.1, Leaflet 1.9.4, Lucide React 0.395.0, Tailwind CSS 3.4.4, Vite 5.4.21.
- **npm audit investigation:** 9 vulnerabilities reported in dev-server dependencies (`esbuild` and `chokidar`/`braces` via Tailwind v3/Vite v5). Confirmed that resolving them requires breaking upgrades (`tailwindcss@4.x` and `vite@8.x` which break CSS directives and Vite config). Applied safe non-breaking `npm audit fix`.
- **Production Build:** `npm run build` succeeds cleanly in **25.18 seconds with 0 errors**.

---

## 6. Master Test Pyramid & Verification Results

The complete verification workflow was executed using `validate_project.py`:

| Verification Suite | Test Count | Result | Execution Time |
| :--- | :---: | :---: | :---: |
| **1. Backend Environment & Dependency Audit** (`backend/setup_env.py`) | 19 modules + ML model | **PASSED [OK]** | 6.82s |
| **2. Data-Trust Regression Suite** (`test_data_trust_regression.py`) | 14 test cases | **PASSED [OK]** | 22.63s |
| **3. Copernicus Sentinel-1 SAR Engine** (`test_sentinel1_flood.py`) | 9 test cases | **PASSED [OK]** | 142.91s |
| **4. Aadhaar Identity & Disaster Relief** (`test_identity_relief.py`) | 4 test cases | **PASSED [OK]** | 7.33s |
| **5. Soil Science Telemetry & Comparator** (`test_soil_science_regression.py`) | 7 test cases | **PASSED [OK]** | 0.90s |
| **6. E2E Multi-Hazard Workflows** (`test_e2e_workflows.py`) | 10 integration suites | **PASSED [OK]** | 214.40s |
| **7. Frontend Production Build & Chunks** (`npm run build`) | 1,539 modules | **PASSED [OK]** | 25.18s |

- **Total Pytest Unit Tests:** **34 passed** (14 Data-Trust + 9 Sentinel-1 + 4 Identity/Relief + 7 Soil Science)
- **Total E2E Integration Suites:** **10 passed** across all multi-hazard workflows
- **Master Validation Status:** `[OK] ALL VERIFICATION SUITES PASSED FLAWLESSLY!`

---

## 7. Deliverable Packaging Verification (`v6`)

- **Generated Archive:** `AgriGuard_Validated_Project_v6.zip`
- **Preserved Prior Archives (untouched):**
  - `AgriGuard_Project_Updated.zip` (19.42 MB)
  - `AgriGuard_Validated_Project.zip` (22.22 MB)
  - `AgriGuard_Validated_Project_v2.zip` (22.22 MB)
  - `AgriGuard_Validated_Project_v3.zip` (22.29 MB)
  - `AgriGuard_Validated_Project_v4.zip` (22.38 MB)
  - `AgriGuard_Validated_Project_v5.zip` (22.40 MB)
- **Archive Integrity:** `zipfile.testzip()` passed with 0 corruptions.
- **Zero Secrets / Bloat Leaks:**
  - Excluded `.env`, `.env.local`, `.env.production` (only `.env.example` included).
  - Excluded `.git`, `node_modules`, `venv`, `.pytest_cache`, `__pycache__`.
  - Excluded `.db`, `.sqlite`, `.sqlite3` database files.
  - Excluded oversized raster dumps in `uploads/` (> 5MB).
- **Clean Extraction Test:** Verified in isolated temporary directory. All backend services, frontend assets, models, guides, and testing tools extract and load correctly.

---

## 8. Operational Limitations & Scientific Boundary Conditions

1. **Soil Ground-Truth Validation:** In the absence of user-supplied Soil Health Cards or calibrated ground sensors, soil predictions represent 250m global spatial models (ISRIC SoilGrids 2.0). Accuracy cannot be claimed as independently verified for a specific private plot without local lab testing.
2. **Available vs. Total Nitrogen:** SoilGrids provides total nitrogen. Farmers must not use predicted Total N as a direct substitute for available N fertilizer recommendations without considering organic mineralization rates.
3. **Nearby Terrestrial Grid Land Cover:** Fallback queries sample regional soil properties within 500–900m when coordinates land in water channels, but land cover at that location remains unconfirmed without fine-scale land-use classification.
4. **Seed Viability vs. Germination:** Computer vision scores physical purity and morphological viability index, but cannot detect internal genetic purity, embryo death, or fungal pathogens inside the seed coat. ISTA wet-lab germination testing remains necessary for certified seed lots.
5. **Sentinel-1 SAR Radar Physics:** Radar backscatter reflects physical dielectric and roughness properties. Emerging vegetation, calm water, and smooth dry surfaces require bi-temporal baseline comparison for rigorous delineation.
