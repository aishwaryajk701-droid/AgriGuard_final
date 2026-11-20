import os
import sys
import zipfile
import time
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_ZIP = ROOT_DIR / "AgriGuard_V6_SeedCondition_Integrated.zip"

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

EXCLUDE_EXTENSIONS = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".zip"
}

def make_zip():
    print("=" * 70)
    print("CREATING COMPLETE AGRIGUARD V6 PROJECT ZIP")
    print("=" * 70)
    print(f"Project root: {ROOT_DIR}")
    print(f"Output ZIP:   {OUTPUT_ZIP.name}")

    if OUTPUT_ZIP.exists():
        print(f"Removing old zip: {OUTPUT_ZIP.name}")
        OUTPUT_ZIP.unlink()

    included_count = 0
    total_uncompressed_bytes = 0
    start_time = time.time()

    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zipf:
        for root, dirs, files in os.walk(ROOT_DIR):
            # Prune excluded directories in-place
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and "venv" not in d.lower()]

            for f in files:
                full_path = Path(root) / f
                
                # Check extension
                if full_path.suffix.lower() in EXCLUDE_EXTENSIONS:
                    continue

                # Exclude root zip files or temp lock files
                if full_path == OUTPUT_ZIP:
                    continue

                rel_path = full_path.relative_to(ROOT_DIR)
                rel_str = str(rel_path).replace("\\", "/")

                # Add file under root folder name inside zip
                arcname = f"AgriGuard_V6_SeedCondition_Integrated/{rel_str}"
                zipf.write(full_path, arcname=arcname)
                
                included_count += 1
                total_uncompressed_bytes += full_path.stat().st_size

                if included_count % 100 == 0:
                    print(f"  Processed {included_count} files...")

    duration = time.time() - start_time
    zip_size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    raw_size_mb = total_uncompressed_bytes / (1024 * 1024)

    print("\n" + "=" * 70)
    print("ZIP CREATION COMPLETED SUCCESSFULLY!")
    print(f"Total files packed:    {included_count}")
    print(f"Uncompressed size:     {raw_size_mb:.2f} MB")
    print(f"Compressed ZIP size:   {zip_size_mb:.2f} MB")
    print(f"Time taken:            {duration:.1f} seconds")
    print(f"ZIP file path:         {OUTPUT_ZIP}")
    print("=" * 70)

    # Verify ZIP integrity
    print("\nVerifying ZIP archive integrity...")
    with zipfile.ZipFile(OUTPUT_ZIP, "r") as test_zf:
        bad_file = test_zf.testzip()
        if bad_file:
            raise RuntimeError(f"Zip corrupted on file: {bad_file}")
        print("✔ ZIP integrity test PASSED: 0 corrupted files.")

        namelist = test_zf.namelist()
        print(f"✔ Archive contains {len(namelist)} verified entries.")
        
        # Check essential files inside zip
        checks = [
            "AgriGuard_V6_SeedCondition_Integrated/backend/app/main.py",
            "AgriGuard_V6_SeedCondition_Integrated/backend/agriguard.db",
            "AgriGuard_V6_SeedCondition_Integrated/backend/app/models/ml/improved_best_flood_unet_weights.pth",
            "AgriGuard_V6_SeedCondition_Integrated/backend/app/models/ml/seed_condition_mobilenetv3_small.pt",
            "AgriGuard_V6_SeedCondition_Integrated/backend/app/services/government_scheme_service.py",
            "AgriGuard_V6_SeedCondition_Integrated/frontend/src/components/GovernmentSupportView.jsx",
            "AgriGuard_V6_SeedCondition_Integrated/start_agriguard.bat",
            "AgriGuard_V6_SeedCondition_Integrated/README.md"
        ]
        for c in checks:
            assert c in namelist, f"Missing critical file in zip: {c}"
        print("✔ All critical backend, database, ML models, and frontend files verified inside archive!")

if __name__ == "__main__":
    make_zip()
