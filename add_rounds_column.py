import sqlite3
conn = sqlite3.connect('instance/resume_analyzer.db')
c = conn.cursor()
print('Before:')
c.execute("PRAGMA table_info(job_post);")
print(c.fetchall())
try:
    c.execute("ALTER TABLE job_post ADD COLUMN rounds TEXT;")
    print('Added rounds')
except Exception as e:
    print('rounds:', e)
conn.commit()
print('After:')
c.execute("PRAGMA table_info(job_post);")
print(c.fetchall())
conn.close()
