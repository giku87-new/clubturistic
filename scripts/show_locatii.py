import sqlite3, os, sys

db_path = os.path.abspath('clubturistic.db')
if not os.path.isfile(db_path):
    print('Database not found')
    sys.exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Show first few rows of locatii
cur.execute('SELECT * FROM locatii LIMIT 10')
rows = cur.fetchall()
col_names = [desc[0] for desc in cur.description]
print('Columns:', col_names)
for r in rows:
    print(r)
