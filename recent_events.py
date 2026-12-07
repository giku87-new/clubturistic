import sqlite3, datetime, os

db_path = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\clubturistic.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Compute date 7 days ago
seven_days_ago = (datetime.datetime.utcnow() - datetime.timedelta(days=7)).date().isoformat()

def fetch_recent():
    query = f"SELECT id, titlu, localitate, data_text, creat_la FROM evenimente WHERE creat_la >= '{seven_days_ago} 00:00:00' ORDER BY creat_la DESC;"
    rows = cur.execute(query).fetchall()
    print(f"Events added since {seven_days_ago}: {len(rows)}")
    for r in rows:
        print("\t".join(str(x) for x in r))
    # distinct places
    distinct = cur.execute(f"SELECT COUNT(DISTINCT localitate) FROM evenimente WHERE creat_la >= '{seven_days_ago} 00:00:00';").fetchone()[0]
    print(f"Distinct places in this period: {distinct}")

fetch_recent()
conn.close()
