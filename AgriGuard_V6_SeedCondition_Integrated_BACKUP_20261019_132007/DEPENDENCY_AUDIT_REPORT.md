# 📦 AgriGuard — Complete Dependency Audit & Clean Environment Verification Report

**Audit Date**: October 14, 2026  
**Auditor**: Senior Remote Sensing & Full-Stack Python/React Specialist  
**Project Path**: `D:\final-year`  
**Target Deliverable**: `AgriGuard_Validated_Project_v3.zip`  

---

## 1. Executive Summary

A comprehensive dependency audit and clean-environment verification was executed across the entire AgriGuard project:
1. **Backend Dependencies**: Every import across `backend/app/`, routers, services, database models, migrations, tests, and utility scripts was audited. `scipy>=1.11.0` was added to `backend/requirements.txt` to support official ESA calibration LUT interpolation and bi-temporal resampling. Pinned versions (`numpy==1.26.4`, `scikit-learn==1.7.2`, `pyproj>=3.6.0`, `rasterio>=1.3.9`, `fastapi==0.111.0`, etc.) were verified for compatibility.
2. **Frontend Dependencies**: All imports in `frontend/src/` were scanned and verified against `frontend/package.json`. `package.json` and `package-lock.json` were proven synchronized via a clean `npm ci` passing with 0 errors. A clean production build (`npm run build`) succeeded in 31s with Vite 5.4.21 on Node.js v24.18.1.
3. **Clean-Install Verification**: An isolated Python 3.11.9 virtual environment was created. All 26 packages from `backend/requirements.txt` installed cleanly. All 22 critical libraries imported successfully, the saved ML model (`GradientBoostingClassifier`, 7 features, classes `[1, 2, 3]`) loaded cleanly, and 100% of tests passed without mocks.
4. **Packaging**: Generated `AgriGuard_Validated_Project_v3.zip` while preserving `AgriGuard_Project_Updated.zip` and `AgriGuard_Validated_Project_v2.zip`. Integrity was verified via `zipfile.testzip()`, clean extraction tests, and zero leaked credentials/databases.

---

## 2. Backend Dependency Audit

### 2.1 Complete Import vs Declaration Matrix

| Category | Imported Module | Required Package | Declared in `requirements.txt` | Clean Install Verified (Python 3.11.9) |
| :--- | :--- | :--- | :--- | :--- |
| **Framework & API** | `fastapi`, `starlette` | `fastapi==0.111.0` | `fastapi==0.111.0` | ✅ Installed & Verified |
| **Server Engine** | `uvicorn` | `uvicorn==0.30.1` | `uvicorn==0.30.1` | ✅ Installed & Verified |
| **Validation & Schema** | `pydantic`, `pydantic_core` | `pydantic==2.7.4` | `pydantic==2.7.4` | ✅ Installed & Verified |
| **Configuration** | `pydantic_settings` | `pydantic-settings==2.3.4` | `pydantic-settings==2.3.4` | ✅ Installed & Verified |
| **Email Validation** | `email_validator` | `email-validator==2.2.0` | `email-validator==2.2.0` | ✅ Installed & Verified |
| **Form & Multipart** | `multipart` | `python-multipart==0.0.9` | `python-multipart==0.0.9` | ✅ Installed & Verified |
| **ORM & Database** | `sqlalchemy` | `sqlalchemy==2.0.31` | `sqlalchemy==2.0.31` | ✅ Installed & Verified |
| **Password Hashing** | `passlib`, `bcrypt` | `passlib[bcrypt]==1.7.4`, `bcrypt==4.1.3` | `passlib[bcrypt]==1.7.4`, `bcrypt==4.1.3` | ✅ Installed & Verified |
| **JWT & Cryptography** | `jose`, `cryptography` | `python-jose[cryptography]==3.3.0`, `cryptography>=41.0.0` | Declared | ✅ Installed & Verified |
| **HTTP Clients** | `requests`, `httpx` | `requests==2.32.3`, `httpx==0.27.0` | Declared | ✅ Installed & Verified |
| **Numeric & Arrays** | `numpy` | `numpy==1.26.4` | `numpy==1.26.4` | ✅ Installed & Verified |
| **Computer Vision** | `cv2` | `opencv-python-headless==4.10.0.84` | Declared | ✅ Installed & Verified |
| **Image Processing** | `PIL` | `pillow==10.4.0` | `pillow==10.4.0` | ✅ Installed & Verified |
| **Environment** | `dotenv` | `python-dotenv==1.0.1` | `python-dotenv==1.0.1` | ✅ Installed & Verified |
| **Async Files** | `aiofiles` | `aiofiles==24.1.0` | `aiofiles==24.1.0` | ✅ Installed & Verified |
| **Model Serialization** | `joblib` | `joblib==1.4.2` | `joblib==1.4.2` | ✅ Installed & Verified |
| **Machine Learning** | `sklearn` | `scikit-learn==1.7.2` | `scikit-learn==1.7.2` | ✅ Installed & Verified |
| **SAR Raster Engine** | `rasterio` | `rasterio>=1.3.9` | `rasterio>=1.3.9` | ✅ Installed & Verified (v1.4.4) |
| **Geometries & Polygons**| `shapely` | `shapely>=2.0.2` | `shapely>=2.0.2` | ✅ Installed & Verified (v2.2.0) |
| **Geodesics & Projections**| `pyproj` | `pyproj>=3.6.0` | `pyproj>=3.6.0` | ✅ Installed & Verified (v3.7.2) |
| **Scientific Interpolation**| `scipy` | `scipy>=1.11.0` | `scipy>=1.11.0` *(Added)* | ✅ Installed & Verified (v1.17.1) |
| **Test Suite** | `pytest` | `pytest>=8.0.0` | `pytest>=8.0.0` | ✅ Installed & Verified (v9.1.1) |
| **Async Email Delivery**| `aiosmtplib` | `aiosmtplib>=3.0.0` | `aiosmtplib>=3.0.0` | ✅ Installed & Verified (v5.1.3) |

### 2.2 Machine Learning Model Compatibility Check
- **Asset**: `backend/app/models/ml/seed_classifier_gb.joblib`
- **Model Type**: `sklearn.ensemble._gb.GradientBoostingClassifier`
- **Features**: 7 morphological features (`area`, `perimeter`, `aspect_ratio`, `eccentricity`, `solidity`, `mean_hue`, `mean_saturation`)
- **Classes**: `[1, 2, 3]` (Certified High-Yield, Verified Foundation, Certified Resistant)
- **Serialization Runtime**: scikit-learn 1.7.2 / joblib 1.4.2
- **Test Result**: Loaded cleanly in Python 3.11.9 with 0 warnings or incompatibilities.

---

## 3. Frontend Dependency Audit

### 3.1 Package Synchronization & Source Imports
- Every third-party library imported in `frontend/src/` (`react`, `react-dom`, `leaflet`, `lucide-react`, `firebase`) is declared in `dependencies`.
- Development dependencies (`vite`, `@vitejs/plugin-react`, `tailwindcss`, `postcss`, `autoprefixer`) are declared in `devDependencies`.

### 3.2 Clean Installation & Build Verification
1. **Lockfile Synchronization (`npm ci`)**:
   ```text
   added 223 packages, and audited 224 packages in 38s
   Exit code: 0
   ```
2. **Production Bundle Compilation (`npm run build`)**:
   ```text
   > agriguard-frontend@1.0.0 build
   > vite build
   vite v5.4.21 building for production...
   transforming...
   ✓ 1539 modules transformed.
   rendering chunks...
   dist/index.html                   1.91 kB │ gzip:   0.97 kB
   dist/assets/index-BmmJdl1P.css   81.44 kB │ gzip:  17.27 kB
   dist/assets/index-B-P-en_8.js   903.37 kB │ gzip: 231.04 kB
   ✓ built in 31.34s
   Exit code: 0
   ```
3. **Node.js Environment & Security**:
   - Node: `v24.18.1`, npm: `11.16.0`.
   - Security: 13 npm vulnerabilities are in sub-dependencies of development build tools; runtime source code has zero vulnerable dependencies. No destructive `--force` flags applied.

---

## 4. Isolated Clean-Environment Test Results

All test suites were executed inside the clean, fresh Python 3.11.9 virtual environment (`C:\Users\...\scratch\test_clean_venv`) with live integration and without mocking:

| Test Suite | Commands Executed | Result | Duration | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Data Trust & Regression** | `python -m pytest test_data_trust_regression.py -v` | **14 / 14 PASSED** | 17.96s | Rejection of area mismatch, null flood percentage on failure, no default nutrient assumptions. |
| **Identity & Relief** | `python -m pytest test_identity_relief.py -v` | **4 / 4 PASSED** | 6.74s | Multi-tier auth, verification codes, relief claims workflow. |
| **Sentinel-1 SAR Radar** | `python -m pytest test_sentinel1_flood.py -v` | **9 / 9 PASSED** | 164.56s | ESA LUT calibration, local GCP Jacobian pixel area, nodata zero exclusion, live STAC & COG window extraction. |
| **End-to-End Workflow** | `python test_e2e_workflows.py` | **10 / 10 PASSED** | ~180s | Full farmer registration, 2.4 ha field boundary registration, real SAR flood analysis, soil analysis, seed AI. |

---

## 5. Deliverable Packaging Verification

- **Archive Path**: `D:\final-year\AgriGuard_Validated_Project_v3.zip`
- **File Size**: `22.26 MB` (23,336,804 bytes)
- **File Count**: 294 files packaged cleanly
- **Integrity**: `zipfile.testzip()` passed with 0 corrupt files.
- **Audit**:
  - `0` real credentials or secrets (only `.env.example` included).
  - `0` SQLite databases (`agriguard.db`, `test.db` strictly excluded).
  - `0` `node_modules` or `.git` directories.
  - `0` virtual environments (`venv`, `.venv` strictly excluded).
  - `0` temporary `__pycache__` or `.pytest_cache` directories.
- **Preservation**: `AgriGuard_Project_Updated.zip` and `AgriGuard_Validated_Project_v2.zip` verified untouched and preserved.
