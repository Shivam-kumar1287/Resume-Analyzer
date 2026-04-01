import sqlite3
conn = sqlite3.connect('instance/resume_analyzer.db')
c = conn.cursor()
print('Before:')
c.execute("PRAGMA table_info(application);")
print(c.fetchall())
try:
    c.execute("ALTER TABLE application ADD COLUMN next_steps TEXT;")
    print('Added next_steps')
except Exception as e:
    print('next_steps:', e)
conn.commit()
print('After:')
c.execute("PRAGMA table_info(application);")
print(c.fetchall())
conn.close()
