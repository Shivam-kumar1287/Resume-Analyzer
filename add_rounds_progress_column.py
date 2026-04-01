import sqlite3
conn = sqlite3.connect('instance/resume_analyzer.db')
c = conn.cursor()
print('Before:')
c.execute("PRAGMA table_info(application);")
print(c.fetchall())
try:
    c.execute("ALTER TABLE application ADD COLUMN rounds_progress TEXT;")
    print('Added rounds_progress')
except Exception as e:
    print('rounds_progress:', e)
conn.commit()
print('After:')
c.execute("PRAGMA table_info(application);")
print(c.fetchall())
conn.close()
