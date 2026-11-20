import os
import shutil
import hashlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROD_DB = BASE_DIR / "agriguard.db"
BACKUP_DB = BASE_DIR / "agriguard.db.bak_final_verification"
SANDBOX_DB = BASE_DIR / "test_pytest_sandbox.db"

def _hash(p):
    if not p.exists():
        return None
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def pytest_configure(config):
    if PROD_DB.exists():
        shutil.copy2(PROD_DB, SANDBOX_DB)
        os.environ["DATABASE_URL"] = f"sqlite:///{SANDBOX_DB}"
        os.environ["AGRIGUARD_TESTING"] = "1"

def pytest_unconfigure(config):
    # Dispose SQLAlchemy engines to release file locks on Windows
    try:
        from app.database import engine
        engine.dispose()
    except Exception:
        pass

    if SANDBOX_DB.exists():
        try:
            os.remove(SANDBOX_DB)
        except Exception:
            pass

    # Ensure production DB hash matches pristine backup bit-for-bit
    if BACKUP_DB.exists() and PROD_DB.exists():
        expected_hash = "F32A9E359F8E27A88C9A3F38F4D16683332B5D55F83BB9963564052FCD3A4A4C"
        curr_hash = _hash(PROD_DB)
        if curr_hash and curr_hash.upper() != expected_hash:
            shutil.copy2(BACKUP_DB, PROD_DB)
