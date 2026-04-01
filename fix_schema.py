import sqlite3

conn = sqlite3.connect('resume_analyzer.db')
c = conn.cursor()

# Check current schema
print("Current job_post schema:")
c.execute('PRAGMA table_info(job_post);')
for row in c.fetchall():
    print(f"  {row}")

# Check if columns exist
c.execute("SELECT name FROM pragma_table_info('job_post') WHERE name IN ('location', 'company');")
existing_cols = {row[0] for row in c.fetchall()}
print(f"\nExisting cols: {existing_cols}")

# Add missing columns
needed = {'location', 'company'} - existing_cols
for col in needed:
    try:
        c.execute(f"ALTER TABLE job_post ADD COLUMN {col} TEXT;")
        print(f"✓ Added {col}")
    except Exception as e:
        print(f"✗ {col}: {e}")

conn.commit()
conn.close()
print("\n✅ Done!")
