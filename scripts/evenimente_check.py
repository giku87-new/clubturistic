import sqlite3, os, sys

db_path = os.path.abspath('clubturistic.db')
if not os.path.isfile(db_path):
    print('DB not found at', db_path)
    sys.exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()
# Show schema for evenimente
cur.execute('PRAGMA table_info(evenimente)')
print('Schema columns (cid, name, type, notnull, dflt_value, pk):')
for row in cur.fetchall():
    print(row)

# Fetch last 4 rows with all columns
cur.execute('SELECT * FROM evenimente ORDER BY rowid DESC LIMIT 4')
rows = cur.fetchall()
col_names = [desc[0] for desc in cur.description]
print('\nLast 4 rows (all columns):')
for r in rows:
    print(dict(zip(col_names, r)))
