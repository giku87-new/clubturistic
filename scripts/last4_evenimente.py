import sqlite3, os, sys

# Determine path relative to this script (working dir is workspace root)
db_path = os.path.abspath('clubturistic.db')
if not os.path.isfile(db_path):
    print('Database not found at', db_path)
    sys.exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute('SELECT id, titlu, data_start, raion FROM evenimente ORDER BY rowid DESC LIMIT 4')
rows = cur.fetchall()
for row in rows:
    print(row)
