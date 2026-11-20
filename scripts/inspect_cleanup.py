import os
import glob
import sqlite3

def inspect_db():
    print("=== DATABASE INSPECTION ===")
    conn = sqlite3.connect('backend/agriguard.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cursor.fetchall()]
    print("Tables:", tables)
    for t in tables:
        cursor.execute(f"SELECT count(*) FROM {t}")
        count = cursor.fetchone()[0]
        print(f"  {t}: {count} rows")
        if count > 0:
            cursor.execute(f"PRAGMA table_info({t})")
            cols = [c[1] for c in cursor.fetchall()]
            # Check if any column contains image paths or filenames
            for col in cols:
                if 'path' in col.lower() or 'image' in col.lower() or 'file' in col.lower():
                    cursor.execute(f"SELECT {col} FROM {t} WHERE {col} IS NOT NULL LIMIT 5")
                    samples = cursor.fetchall()
                    print(f"    col '{col}' samples: {samples}")

def inspect_satellite_uploads():
    print("\n=== SATELLITE UPLOADS ===")
    sat_files = glob.glob('backend/uploads/satellite/*')
    total_size = sum(os.path.getsize(f) for f in sat_files if os.path.isfile(f))
    print(f"Total files: {len(sat_files)}, Total size: {total_size / (1024*1024):.2f} MB")
    
    large_files = [(f, os.path.getsize(f) / (1024*1024)) for f in sat_files if os.path.isfile(f) and os.path.getsize(f) > 10*1024*1024]
    large_files.sort(key=lambda x: x[1], reverse=True)
    print(f"Files > 10MB ({len(large_files)} files):")
    for f, sz in large_files:
        print(f"  {os.path.basename(f)}: {sz:.2f} MB")

def inspect_scratch():
    print("\n=== SCRATCH AND EVIDENCE DIRECTORIES ===")
    for d in ['scratch', 'evidence_audit_20261018_124600', 'backend/uploads/seeds', 'backend/uploads/soil']:
        if os.path.exists(d):
            sz = sum(os.path.getsize(os.path.join(root, f)) for root, _, files in os.walk(d) for f in files)
            print(f"  {d}: {sz / (1024*1024):.2f} MB")

def inspect_backups():
    print("\n=== BACKUP FILES (*.bak*, *.tmp, duplicates) ===")
    backups = []
    for root, _, files in os.walk('.'):
        if '.git' in root or '.venv' in root:
            continue
        for f in files:
            if '.bak' in f.lower() or f.endswith('~') or f.endswith('.orig'):
                fp = os.path.join(root, f)
                backups.append((fp, os.path.getsize(fp) / 1024))
    print(f"Found {len(backups)} backup files:")
    for fp, sz in backups:
        print(f"  {fp}: {sz:.1f} KB")

if __name__ == '__main__':
    inspect_db()
    inspect_satellite_uploads()
    inspect_scratch()
    inspect_backups()
