import sqlite3
import json
import os
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.services.government_scheme_service import GovernmentSchemeService

DB_PATH = backend_dir / "agriguard.db"
print(f"Connecting to database: {DB_PATH}")

conn = sqlite3.connect(str(DB_PATH))
cursor = conn.cursor()

# Check table schema
cursor.execute("PRAGMA table_info(government_schemes)")
cols = [c[1] for c in cursor.fetchall()]
print(f"Existing columns in government_schemes: {cols}")

new_columns = [
    ("helpline", "VARCHAR(100) NULL"),
    ("applicable_anomalies_json", "TEXT NULL"),
    ("scope", "VARCHAR(50) NULL DEFAULT 'CENTRAL'"),
    ("state", "VARCHAR(100) NULL DEFAULT 'All India (Central Scheme)'"),
    ("applicable_states_json", "TEXT NULL"),
    ("eligible_land_types_json", "TEXT NULL"),
    ("eligible_crops_json", "TEXT NULL"),
    ("verified_source", "VARCHAR(500) NULL"),
    ("source_status", "VARCHAR(100) NULL DEFAULT 'VERIFIED_OFFICIAL_PORTAL'")
]

for col_name, col_type in new_columns:
    if col_name not in cols:
        cursor.execute(f"ALTER TABLE government_schemes ADD COLUMN {col_name} {col_type}")
        print(f"Added column '{col_name}' to government_schemes")

schemes = GovernmentSchemeService.get_all_schemes()
print(f"Seeding all {len(schemes)} Indian Government Schemes across Central & all 28 States & 8 UTs...")

inserted = 0
updated = 0

for s in schemes:
    code = s["scheme_code"]
    name = s["scheme_name"]
    scope = s.get("scope", "CENTRAL")
    state = s.get("state", "All India (Central Scheme)")
    category = s["category"]
    desc = s["summary"]
    why = s["why_relevant"]
    elig = s["eligibility_notes"]
    guidance = s["claim_guidance"]
    evidence_json = json.dumps(s.get("required_evidence", []))
    portal = s["official_portal_url"]
    disc = s["disclaimer"]
    helpline = s.get("helpline", "1800-180-1551")
    anomalies_json = json.dumps(s.get("applicable_anomalies", []))
    app_states_json = json.dumps(s.get("applicable_states", []))
    land_types_json = json.dumps(s.get("eligible_land_types", []))
    crops_json = json.dumps(s.get("eligible_crops", []))
    verified_src = s.get("verified_source", "Official Gazette Notification")
    src_status = s.get("source_status", "VERIFIED_OFFICIAL_PORTAL")

    # Upsert by scheme_code
    cursor.execute("SELECT id FROM government_schemes WHERE scheme_code = ?", (code,))
    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
            UPDATE government_schemes
            SET scheme_name = ?,
                scope = ?,
                state = ?,
                category = ?,
                description = ?,
                why_relevant = ?,
                eligibility_notes = ?,
                claim_guidance = ?,
                required_evidence_json = ?,
                official_portal_url = ?,
                disclaimer = ?,
                helpline = ?,
                applicable_anomalies_json = ?,
                applicable_states_json = ?,
                eligible_land_types_json = ?,
                eligible_crops_json = ?,
                verified_source = ?,
                source_status = ?
            WHERE scheme_code = ?
        """, (
            name, scope, state, category, desc, why, elig, guidance, evidence_json, portal, disc, helpline,
            anomalies_json, app_states_json, land_types_json, crops_json, verified_src, src_status, code
        ))
        updated += 1
    else:
        cursor.execute("""
            INSERT INTO government_schemes (
                scheme_code, scheme_name, scope, state, category, description, why_relevant, eligibility_notes,
                claim_guidance, required_evidence_json, official_portal_url, disclaimer, helpline,
                applicable_anomalies_json, applicable_states_json, eligible_land_types_json, eligible_crops_json,
                verified_source, source_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, name, scope, state, category, desc, why, elig, guidance, evidence_json, portal, disc, helpline,
            anomalies_json, app_states_json, land_types_json, crops_json, verified_src, src_status
        ))
        inserted += 1

conn.commit()
cursor.execute("SELECT count(*) FROM government_schemes")
total_in_db = cursor.fetchone()[0]
conn.close()

print(f"Database sync successful: {inserted} inserted, {updated} updated. Total schemes in DB: {total_in_db}.")
