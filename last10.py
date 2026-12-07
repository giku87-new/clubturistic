import sqlite3, os, json, sys

db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
if not os.path.exists(db_path):
    print('DB file not found')
    sys.exit(1)
conn = sqlite3.connect(db_path)
cur = conn.cursor()
# Get table names
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
tables = [row[0] for row in cur.fetchall()]
print('Tables:', tables)
if not tables:
    sys.exit(0)
# Use the first table (or you may adjust)
table = tables[0]
cur.execute(f"SELECT * FROM {table} ORDER BY ROWID DESC LIMIT 10;")
rows = cur.fetchall()
print('Last 10 rows from', table, ':')
for r in rows:
    print(r)
conn.close()
