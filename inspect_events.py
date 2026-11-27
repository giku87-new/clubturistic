import sqlite3, json, sys

db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()
# Get schema info
cur.execute('PRAGMA table_info(evenimente)')
columns = cur.fetchall()
print('Columns:', columns)
# Fetch distinct types if column exists named 'tip' or 'category'
col_names = [c[1] for c in columns]
if 'tip' in col_names:
    cur.execute('SELECT DISTINCT tip FROM evenimente')
    types = cur.fetchall()
    print('Distinct tip:', types)
elif 'category' in col_names:
    cur.execute('SELECT DISTINCT category FROM evenimente')
    types = cur.fetchall()
    print('Distinct category:', types)
else:
    # fallback: show first 5 rows
    cur.execute('SELECT * FROM evenimente LIMIT 5')
    rows = cur.fetchall()
    print('Sample rows:', rows)
conn.close()
