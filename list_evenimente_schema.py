import sqlite3, json

db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute('PRAGMA table_info(evenimente)')
cols = cur.fetchall()
print('Column count:', len(cols))
print('Columns:', [c[1] for c in cols])
conn.close()
