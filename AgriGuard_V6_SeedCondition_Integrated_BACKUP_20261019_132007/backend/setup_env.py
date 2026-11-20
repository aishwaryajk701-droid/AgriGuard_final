#!/usr/bin/env python3
"""
AgriGuard Environment Setup & Dependency Verification Script
Automates verification and installation of all required dependencies for Python 3.10/3.11 environments.
"""

import sys
import os
import subprocess
import importlib
from pathlib import Path

# Safe encoding for Windows consoles and redirection pipes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

REQUIRED_MODULES = [
    ("fastapi", "FastAPI"),
    ("uvicorn", "Uvicorn"),
    ("pydantic", "Pydantic V2"),
    ("pydantic_settings", "Pydantic Settings"),
    ("sqlalchemy", "SQLAlchemy ORM"),
    ("jose", "Python-JOSE (JWT)"),
    ("passlib", "Passlib (Password Security)"),
    ("bcrypt", "Bcrypt"),
    ("requests", "Requests HTTP Client"),
    ("numpy", "NumPy"),
    ("cv2", "OpenCV Computer Vision"),
    ("PIL", "Pillow Imaging"),
    ("rasterio", "Rasterio Geospatial GDAL"),
    ("shapely", "Shapely Geometry"),
    ("pyproj", "PyProj Geodesic Coordinates"),
    ("scipy", "SciPy Interpolation"),
    ("sklearn", "Scikit-Learn ML"),
    ("joblib", "Joblib Model Serialization"),
    ("pytest", "Pytest Testing Framework"),
]

def check_python_version():
    major = sys.version_info.major
    minor = sys.version_info.minor
    print(f"[*] Detected Python: {major}.{minor}.{sys.version_info.micro} ({sys.executable})")
    if major != 3 or minor < 10:
        print(f"[!] Warning: AgriGuard recommends Python 3.10 or 3.11. Current: {major}.{minor}")
        return False
    print("[OK] Python version is compatible (>= 3.10)")
    return True

def install_requirements():
    req_file = Path(__file__).parent / "requirements.txt"
    if not req_file.exists():
        print(f"[!] Error: requirements.txt not found at {req_file}")
        return False
    print(f"[*] Installing audited dependencies from {req_file}...")
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "pip"]
    subprocess.run(cmd, check=False)
    cmd = [sys.executable, "-m", "pip", "install", "-r", str(req_file)]
    res = subprocess.run(cmd)
    return res.returncode == 0

def verify_all_imports():
    print("\n[*] Verifying required module imports...")
    missing = []
    for module_name, display_name in REQUIRED_MODULES:
        try:
            mod = importlib.import_module(module_name)
            ver = getattr(mod, "__version__", "installed")
            print(f"  [OK]   {display_name:<30} [{ver}]")
        except ImportError as e:
            print(f"  [FAIL] {display_name:<30} NOT FOUND ({e})")
            missing.append(module_name)

    if missing:
        print(f"\n[!] Missing {len(missing)} required packages: {missing}")
        return False
    print("\n[OK] All 19 critical core modules successfully imported without errors.")
    return True

def verify_ml_model():
    print("\n[*] Verifying Seed AI Machine Learning Model...")
    model_path = Path(__file__).parent / "app" / "models" / "ml" / "seed_classifier_gb.joblib"
    if not model_path.exists():
        print(f"[!] Warning: Model file not found at {model_path}")
        return False
    try:
        import joblib
        model = joblib.load(model_path)
        print(f"  [OK] Model loaded: {type(model).__name__}")
        print(f"  [OK] Features: {getattr(model, 'n_features_in_', 'N/A')}")
        print(f"  [OK] Classes: {getattr(model, 'classes_', 'N/A')}")
        return True
    except Exception as e:
        print(f"[!] Error loading ML model: {e}")
        return False

def main():
    print("=" * 60)
    print("AGRIGUARD PRODUCTION ENVIRONMENT VERIFIER & SETUP")
    print("=" * 60)

    check_python_version()

    # Verify imports first; if any missing, install requirements
    if not verify_all_imports():
        print("\n[*] Attempting automatic installation of missing requirements...")
        if not install_requirements():
            print("[!] Dependency installation failed. Please check your network and pip configuration.")
            sys.exit(1)
        if not verify_all_imports():
            print("[!] Verification failed after installation.")
            sys.exit(1)

    if not verify_ml_model():
        print("[!] ML model validation failed.")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("[SUCCESS] ENVIRONMENT READY: AgriGuard backend is fully verified!")
    print("=" * 60)
    sys.exit(0)

if __name__ == "__main__":
    main()
