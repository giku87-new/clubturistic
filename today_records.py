import sqlite3, json, os, datetime, sys

db_path = r"C:\Users\geo\OneDrive\Documents\clubturistic.md\clubturistic.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()

today = datetime.date.today().isoformat()  # e.g., 2026-11-24
# For reproducibility, also allow override via env var
if 'FORCE_TODAY' in os.environ:
    today = os.environ['FORCE_TODAY']

query = f"SELECT id, titlu, localitate, data_text, creat_la FROM evenimente WHERE creat_la LIKE '{today}%';"
rows = cur.execute(query).fetchall()
print(f"New records today ({today}): {len(rows)}")
if rows:
    # Print header
    print("id\ttitlu\tlocalitate\tdate\tcreat_la")
    for r in rows:
        print("\t".join(str(x) for x in r))
    # distinct places
    cur.execute(f"SELECT COUNT(DISTINCT localitate) FROM evenimente WHERE creat_la LIKE '{today}%';")
    distinct = cur.fetchone()[0]
    print(f"Distinct places today: {distinct}")
else:
    print("No new records found for today.")
conn.close()
