import sqlite3
conn=sqlite3.connect('instance/resume_analyzer.db')
c=conn.cursor()
try:
    c.execute('SELECT id, location, company FROM job_post LIMIT 1')
    rows = c.fetchall()
    print('OK, query ran, rows:', rows)
except Exception as e:
    print('ERROR', e)
finally:
    conn.close()
