import sqlite3
import os
import sys
from pathlib import Path

# Add backend to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.services.auth_service import get_password_hash

DB_PATH = Path(__file__).resolve().parent / "agriguard.db"
print(f"Migrating database at: {DB_PATH}")

conn = sqlite3.connect(str(DB_PATH))
cursor = conn.cursor()

# 1. Update users table columns
cursor.execute("PRAGMA table_info(users)")
existing_cols = [c[1] for c in cursor.fetchall()]
print("Existing users columns:", existing_cols)

new_user_cols = [
    ("email_verified", "BOOLEAN NOT NULL DEFAULT 1"),  # Default 1 for existing accounts
    ("email_otp_hash", "TEXT NULL"),
    ("email_otp_expires_at", "TIMESTAMP NULL"),
    ("email_otp_attempts", "INTEGER DEFAULT 0"),
    ("email_otp_last_sent_at", "TIMESTAMP NULL"),
    ("notification_consent", "BOOLEAN NOT NULL DEFAULT 1")
]

for col_name, col_def in new_user_cols:
    if col_name not in existing_cols:
        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
        print(f"Added column {col_name} to users")

# 2. Create disaster_alert_logs table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS disaster_alert_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    disaster_type TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    affected_area_ha REAL NULL,
    affected_percentage REAL NULL,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    recipient_email TEXT NOT NULL,
    email_subject TEXT NOT NULL,
    message_body TEXT NOT NULL,
    error_message TEXT NULL,
    triggered_by TEXT DEFAULT 'SYSTEM',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(field_id) REFERENCES fields(id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
""")
print("Verified/created table disaster_alert_logs")

# 3. Create scheme_applications table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS scheme_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    field_id INTEGER NULL,
    scheme_code TEXT NOT NULL,
    scheme_name TEXT NOT NULL,
    application_reference TEXT UNIQUE NOT NULL,
    applicant_name TEXT NOT NULL,
    applicant_email TEXT NOT NULL,
    applicant_phone TEXT NULL,
    disaster_type TEXT NULL,
    claim_amount_inr REAL NULL,
    description TEXT NULL,
    documents_json TEXT DEFAULT '[]',
    status TEXT DEFAULT 'SUBMITTED',
    admin_notes TEXT NULL,
    reviewer_id INTEGER NULL,
    reviewer_name TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(field_id) REFERENCES fields(id) ON DELETE SET NULL,
    FOREIGN KEY(reviewer_id) REFERENCES users(id) ON DELETE SET NULL
);
""")
print("Verified/created table scheme_applications")

# 4. Bootstrap admin user
cursor.execute("SELECT id, email, role FROM users WHERE email = 'admin@agriguard.in'")
admin_row = cursor.fetchone()

admin_email = os.getenv("ADMIN_EMAIL", "admin@agriguard.in").lower()
admin_password = os.getenv("ADMIN_INITIAL_PASSWORD", "AgriAdmin@2026Secure")
admin_hash = get_password_hash(admin_password)

if not admin_row:
    cursor.execute("""
        INSERT INTO users (
            email, full_name, hashed_password, role, is_active,
            identity_verification_status, masked_aadhaar, verification_method,
            email_verified, notification_consent, created_at, verified_at
        ) VALUES (
            ?, 'AgriGuard Head Administrator', ?, 'admin', 1,
            'VERIFIED', 'XXXX-XXXX-0001', 'OFFICIAL_CREDENTIAL',
            1, 1, datetime('now'), datetime('now')
        )
    """, (admin_email, admin_hash))
    print(f"Created official admin user: {admin_email}")
else:
    cursor.execute("""
        UPDATE users 
        SET role = 'admin', email_verified = 1, is_active = 1, hashed_password = ?
        WHERE email = ?
    """, (admin_hash, admin_email))
    print(f"Updated official admin user: {admin_email} to role 'admin'")

# 5. Update field_analyses table columns and sanitize historical records
cursor.execute("PRAGMA table_info(field_analyses)")
existing_fa_cols = [c[1] for c in cursor.fetchall()]
new_fa_cols = [
    ("analysis_status", "VARCHAR(50) DEFAULT 'SUCCESS'"),
    ("pixels_processed", "INTEGER DEFAULT 0"),
    ("valid_analyzed_area_hectares", "REAL NULL"),
    ("inundated_area_hectares", "REAL NULL"),
    ("limitations", "TEXT NULL")
]
for col_name, col_def in new_fa_cols:
    if col_name not in existing_fa_cols:
        cursor.execute(f"ALTER TABLE field_analyses ADD COLUMN {col_name} {col_def}")
        print(f"Added column {col_name} to field_analyses")

# Retroactively sanitize historical failed analyses so they are never represented as 0% flood
cursor.execute("""
    UPDATE field_analyses
    SET analysis_status = 'DATA_UNAVAILABLE',
        flood_percentage = NULL,
        non_flooded_percentage = NULL,
        permanent_water_percentage = NULL,
        agricultural_land_percentage = NULL,
        built_up_percentage = NULL,
        valid_analyzed_area_hectares = NULL,
        soil_condition_category = 'Data Unavailable',
        recovery_days_min = 0,
        recovery_days_max = 0,
        limitations = 'Target coordinates outside SAR footprint or image retrieval unavailable'
    WHERE flood_status = 'Data Unavailable' 
       OR flood_status = 'DATA_UNAVAILABLE'
       OR analysis_status = 'PROCESSING_FAILED'
""")
print(f"Sanitized historical unverified analysis rows (set NULL percentages, DATA_UNAVAILABLE status)")

# 6. Update disaster_events table columns
cursor.execute("PRAGMA table_info(disaster_events)")
existing_de_cols = [c[1] for c in cursor.fetchall()]
new_de_cols = [
    ("source_url", "TEXT NULL"),
    ("event_id", "TEXT NULL"),
    ("event_date", "TEXT NULL"),
    ("is_historical_reference", "BOOLEAN DEFAULT 0")
]
for col_name, col_def in new_de_cols:
    if col_name not in existing_de_cols:
        cursor.execute(f"ALTER TABLE disaster_events ADD COLUMN {col_name} {col_def}")
        print(f"Added column {col_name} to disaster_events")

conn.commit()
conn.close()
print("Migration completed successfully.")
