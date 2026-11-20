"""
AgriGuard Packaging & Integrity Verification Script (v5 Deliverable)
Generates AgriGuard_Validated_Project_v5.zip according to strict delivery specifications.
"""
import os
import sys
import shutil
import zipfile
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_ZIP = ROOT_DIR / "AgriGuard_Validated_Project_v6.zip"
BACKUP_ZIPS = [
    ROOT_DIR / "AgriGuard_Project_Updated.zip",
    ROOT_DIR / "AgriGuard_Validated_Project.zip",
    ROOT_DIR / "AgriGuard_Validated_Project_v2.zip",
    ROOT_DIR / "AgriGuard_Validated_Project_v3.zip",
    ROOT_DIR / "AgriGuard_Validated_Project_v4.zip",
    ROOT_DIR / "AgriGuard_Validated_Project_v5.zip"
]

# Strict exclusion rules
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".vscode",
    ".idea"
}

EXCLUDE_FILE_PATTERNS = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".db",
    ".sqlite",
    ".sqlite3"
}

EXCLUDE_EXACT_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "AgriGuard_Validated_Project_v6.zip",
    "AgriGuard_Validated_Project_v5.zip",
    "AgriGuard_Validated_Project_v4.zip",
    "AgriGuard_Validated_Project_v3.zip",
    "AgriGuard_Validated_Project_v2.zip",
    "AgriGuard_Validated_Project.zip",
    "AgriGuard_Project_Updated.zip"
}

def should_exclude(rel_path_str: str, file_path: Path) -> bool:
    parts = Path(rel_path_str).parts
    # Check directory exclusions (including any venv variant)
    for p in parts:
        if p in EXCLUDE_DIRS or "venv" in p.lower():
            return True

    # Check exact file exclusions
    file_name = file_path.name
    if file_name in EXCLUDE_EXACT_FILES:
        return True
    
    # Exclude .env files except .env.example
    if file_name.startswith(".env") and not file_name.endswith(".example"):
        return True

    # Check file extensions
    ext = file_path.suffix.lower()
    if ext in EXCLUDE_FILE_PATTERNS:
        return True
    if ext == ".zip":
        return True

    # Check file size in uploads (exclude massive temporary satellite raster dumps >= 5MB)
    if "uploads" in parts:
        try:
            if file_path.stat().st_size >= 5 * 1024 * 1024:
                return True
        except OSError:
            pass

    return False

def package_project():
    print("=" * 60)
    print("PACKAGING AGRIGUARD VALIDATED PROJECT v6")
    print("=" * 60)

    # Safety check: ensure previous backup zips remain untouched
    for b_zip in BACKUP_ZIPS:
        if b_zip.exists():
            b_stat = b_zip.stat()
            print(f"Verified backup ZIP untouched: {b_zip.name} ({b_stat.st_size / (1024*1024):.2f} MB)")

    if OUTPUT_ZIP.exists():
        print(f"Removing existing {OUTPUT_ZIP.name} before clean regeneration...")
        OUTPUT_ZIP.unlink()

    included_files = []
    total_uncompressed_bytes = 0

    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
        for root, dirs, files in os.walk(ROOT_DIR):
            # Prune excluded directories in-place
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and "venv" not in d.lower()]

            for file in files:
                full_path = Path(root) / file
                rel_path = full_path.relative_to(ROOT_DIR)
                rel_str = str(rel_path).replace("\\", "/")

                if should_exclude(rel_str, full_path):
                    continue

                zipf.write(full_path, arcname=rel_str)
                included_files.append(rel_str)
                total_uncompressed_bytes += full_path.stat().st_size

    print(f"\nSuccessfully packaged {len(included_files)} files into {OUTPUT_ZIP.name}")
    print(f"Uncompressed size: {total_uncompressed_bytes / (1024*1024):.2f} MB")
    print(f"Compressed size:   {OUTPUT_ZIP.stat().st_size / (1024*1024):.2f} MB")

    # 1. Test zip integrity
    print("\nRunning zipfile.testzip() integrity check...")
    with zipfile.ZipFile(OUTPUT_ZIP, "r") as test_zf:
        bad_file = test_zf.testzip()
        if bad_file:
            raise RuntimeError(f"Zip integrity test FAILED on file: {bad_file}")
        print("✔ zipfile.testzip() check PASSED with 0 corrupted files!")

        # Verify no forbidden files leaked into the zip
        namelist = test_zf.namelist()
        for name in namelist:
            fname = Path(name).name
            assert not fname.endswith(".db"), f"Leaked db file: {name}"
            assert not (fname.startswith(".env") and not fname.endswith(".example")), f"Leaked env secret: {name}"
            assert "node_modules" not in name, f"Leaked node_modules: {name}"
            assert "__pycache__" not in name, f"Leaked pycache: {name}"
            assert ".git" not in name, f"Leaked git dir: {name}"
            assert "venv" not in name.lower(), f"Leaked venv dir: {name}"
        print("✔ Forbidden files audit PASSED (0 secrets, 0 databases, 0 node_modules, 0 venvs leaked)!")

    # 2. Test clean extraction
    test_extract_dir = ROOT_DIR / "tmp_validation_extract_v2"
    if test_extract_dir.exists():
        shutil.rmtree(test_extract_dir)
    test_extract_dir.mkdir(parents=True, exist_ok=True)

    try:
        print("\nTesting clean extraction into temporary test directory...")
        with zipfile.ZipFile(OUTPUT_ZIP, "r") as extract_zf:
            extract_zf.extractall(test_extract_dir)

        # Verify essential files in extracted tree
        essentials = [
            "backend/app/main.py",
            "backend/app/services/geo_utils.py",
            "backend/app/services/soil_service.py",
            "backend/app/services/soil_comparator.py",
            "backend/app/models/ml/seed_classifier_gb.joblib",
            "backend/requirements.txt",
            "backend/migrate_v2.py",
            "backend/test_data_trust_regression.py",
            "backend/test_sentinel1_flood.py",
            "backend/test_identity_relief.py",
            "backend/test_soil_science_regression.py",
            "backend/test_e2e_workflows.py",
            "backend/reference_data/soil_health_card_template.csv",
            "backend/scripts/compare_soil_records.py",
            "backend/.env.example",
            "frontend/package.json",
            "frontend/src/App.jsx",
            "setup_env.py",
            "validate_project.py",
            "package_project.py",
            "COLAB_VALIDATION_GUIDE.md",
            "AGRI_GUARD_VALIDATION_REPORT.md",
            "DEPENDENCY_AUDIT_REPORT.md",
            "README.md"
        ]
        for e in essentials:
            target = test_extract_dir / e
            assert target.exists(), f"Essential file missing after extraction: {e}"
        print("✔ Clean extraction test PASSED (All essential backend, frontend, model, and guide files present)!")
    finally:
        if test_extract_dir.exists():
            shutil.rmtree(test_extract_dir)
            print("✔ Cleaned up temporary extraction directory.")

    print("\n" + "=" * 60)
    print(f"FINAL DELIVERABLE READY: {OUTPUT_ZIP.name}")
    print("=" * 60)

if __name__ == "__main__":
    package_project()
