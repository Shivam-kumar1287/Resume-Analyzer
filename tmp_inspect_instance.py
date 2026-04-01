import sqlite3
conn = sqlite3.connect('instance/resume_analyzer.db')
c = conn.cursor()
for row in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table';"):
    print('TABLE:', row[0])
    print(row[1])
    print()
conn.close()
