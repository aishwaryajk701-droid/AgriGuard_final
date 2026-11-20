#!/usr/bin/env python3
"""
AgriGuard Root Setup & Environment Initializer.
Convenience wrapper that runs backend/setup_env.py to verify and install all dependencies.
"""
import sys
import os
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"

def main():
    backend_setup = BACKEND_DIR / "setup_env.py"
    if not backend_setup.exists():
        print(f"[!] Error: {backend_setup} not found.")
        sys.exit(1)

    cmd = [sys.executable, str(backend_setup)]
    res = subprocess.run(cmd, cwd=str(BACKEND_DIR))
    sys.exit(res.returncode)

if __name__ == "__main__":
    main()
