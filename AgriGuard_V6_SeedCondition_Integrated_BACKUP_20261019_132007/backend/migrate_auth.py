import sqlite3
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

conn = sqlite3.connect(r'C:\Users\Rammya Maryapgol\.gemini\antigravity\scratch\agriguard\backend\agriguard.db')
cursor = conn.cursor()

# Check table info
cursor.execute('PRAGMA table_info(users)')
existing_cols = [c[1] for c in cursor.fetchall()]
print('Current columns:', existing_cols)

new_cols = [
    ('role', "TEXT NOT NULL DEFAULT 'user'"),
    ('is_aadhaar_verified', 'BOOLEAN NOT NULL DEFAULT 0'),
    ('aadhaar_number', 'TEXT NULL'),
    ('biometric_type', 'TEXT NULL'),
    ('verified_at', 'TIMESTAMP NULL')
]

for col_name, col_def in new_cols:
    if col_name not in existing_cols:
        cursor.execute(f'ALTER TABLE users ADD COLUMN {col_name} {col_def}')
        print(f'Added column {col_name}')

# Check or create default admin user
cursor.execute('SELECT id, email, role FROM users WHERE email = ?', ('admin@agriguard.in',))
admin_user = cursor.fetchone()

admin_hash = pwd_context.hash('Admin@12345')

if not admin_user:
    cursor.execute('''
        INSERT INTO users (email, full_name, hashed_password, role, is_active, is_aadhaar_verified, aadhaar_number, biometric_type, verified_at, created_at)
        VALUES (?, ?, ?, ?, 1, 1, 'XXXX-XXXX-9999', 'face', datetime('now'), datetime('now'))
    ''', ('admin@agriguard.in', 'AgriGuard Administrator', admin_hash, 'admin'))
    print('Created default admin: admin@agriguard.in (pass: Admin@12345)')
else:
    cursor.execute('''
        UPDATE users SET role = 'admin', is_aadhaar_verified = 1, aadhaar_number = 'XXXX-XXXX-9999', biometric_type = 'face'
        WHERE email = 'admin@agriguard.in'
    ''')
    print('Updated admin user role and verification status')

conn.commit()

cursor.execute('SELECT id, email, full_name, role, is_aadhaar_verified, biometric_type FROM users')
rows = cursor.fetchall()
print('Users summary count:', len(rows))
for r in rows:
    print(r)

conn.close()
