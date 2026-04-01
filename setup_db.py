import sqlite3

# Connect to database
conn = sqlite3.connect('resume_analyzer.db')
c = conn.cursor()

try:
    # Add the new columns
    c.execute("ALTER TABLE job_post ADD COLUMN location TEXT;")
    print("✓ Added 'location' column")
except sqlite3.OperationalError as e:
    print(f"location: {e}")

try:
    c.execute("ALTER TABLE job_post ADD COLUMN company TEXT;")
    print("✓ Added 'company' column")
except sqlite3.OperationalError as e:
    print(f"company: {e}")

# Verify the schema
c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='job_post';")
schema = c.fetchone()
if schema:
    print("\n✅ Updated job_post schema:")
    print(schema[0])

conn.commit()
conn.close()
print("\n✓ Database updated successfully!")
