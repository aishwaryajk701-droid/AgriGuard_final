#!/usr/bin/env python
"""Run a lightweight soil evaluation using local reference data.

This script reads the field soil health card CSV (and optionally the WoSIS JSON)
and produces a simple aggregate report. It does **not** make any remote API
calls, satisfying the offline execution constraint.

Output:
- `evidence_audit/soil_evaluation_<timestamp>.csv` – one row per sample with
  key parameters.
- `evidence_audit/soil_evaluation_summary_<timestamp>.json` – overall stats.
"""

import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Resolve project root (assumes this script lives under ./scripts)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
REF_DATA_DIR = PROJECT_ROOT / "backend" / "reference_data"
EVIDENCE_DIR = PROJECT_ROOT / "evidence_audit"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

SHC_CSV = REF_DATA_DIR / "field_soil_health_cards.csv"
WOSIS_JSON = REF_DATA_DIR / "wosis_soil_profiles.json"

if not SHC_CSV.exists():
    print(f"Error: {SHC_CSV} not found", file=sys.stderr)
    sys.exit(1)

# Load SHC records keyed by sample_id
samples: dict[str, dict] = {}
with SHC_CSV.open(newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        sid = row.get("sample_id", "").strip()
        if not sid or "TEMPLATE" in sid.upper():
            continue
        try:
            lat = float(row.get("latitude", 0))
            lon = float(row.get("longitude", 0))
        except ValueError:
            continue
        # Initialise per-sample dict on first encounter
        if sid not in samples:
            samples[sid] = {
                "sample_id": sid,
                "latitude": lat,
                "longitude": lon,
                "parameters": {},
            }
        pname = row.get("parameter_name", "").lower().strip()
        try:
            val = float(row.get("measured_value", ""))
        except ValueError:
            continue
        samples[sid]["parameters"][pname] = val

# Optional: load WoSIS profiles for contextual reference (not used in stats)
if WOSIS_JSON.exists():
    with WOSIS_JSON.open(encoding="utf-8") as f:
        wosis_data = json.load(f)
else:
    wosis_data = None

# Prepare CSV output
timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
csv_path = EVIDENCE_DIR / f"soil_evaluation_{timestamp}.csv"
fieldnames = [
    "sample_id",
    "latitude",
    "longitude",
    "ph",
    "organic_carbon",
    "available_nitrogen",
    "available_phosphorus",
    "available_potassium",
    "ec_salinity",
    "available_zinc",
]
with csv_path.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for s in samples.values():
        row = {k: s.get(k, "") for k in ["sample_id", "latitude", "longitude"]}
        params = s["parameters"]
        row.update({
            "ph": params.get("ph") or params.get("soil ph") or params.get("ph_h2o"),
            "organic_carbon": params.get("organic carbon") or params.get("oc") or params.get("soc"),
            "available_nitrogen": params.get("available nitrogen") or params.get("n"),
            "available_phosphorus": params.get("available phosphorus") or params.get("p"),
            "available_potassium": params.get("available potassium") or params.get("k"),
            "ec_salinity": params.get("conductivity") or params.get("ec") or params.get("salinity"),
            "available_zinc": params.get("zinc"),
        })
        writer.writerow(row)

# Compute simple summary statistics
summary = {}
numeric_keys = ["ph", "organic_carbon", "available_nitrogen", "available_phosphorus", "available_potassium", "ec_salinity", "available_zinc"]
for key in numeric_keys:
    values = [float(r["parameters"][key]) for r in samples.values() if isinstance(r["parameters"].get(key), (int, float))]
    if values:
        summary[key] = {
            "mean": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
            "count": len(values),
        }
    else:
        summary[key] = None

summary_path = EVIDENCE_DIR / f"soil_evaluation_summary_{timestamp}.json"
with summary_path.open("w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(f"Soil evaluation CSV written to {csv_path}")
print(f"Summary JSON written to {summary_path}")
