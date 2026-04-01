import sqlite3
conn = sqlite3.connect('instance/resume_analyzer.db')
c = conn.cursor()
print('Before:')
c.execute("PRAGMA table_info(job_post);")
print(c.fetchall())
try:
    c.execute("ALTER TABLE job_post ADD COLUMN location TEXT;")
    print('Added location')
except Exception as e:
    print('location:', e)
try:
    c.execute("ALTER TABLE job_post ADD COLUMN company TEXT;")
    print('Added company')
except Exception as e:
    print('company:', e)
conn.commit()
print('After:')
c.execute("PRAGMA table_info(job_post);")
print(c.fetchall())
conn.close()
