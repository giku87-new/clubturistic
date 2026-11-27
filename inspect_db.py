import sqlite3, json, os

db_path = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\clubturistic.db"
if not os.path.exists(db_path):
    print("Database not found")
else:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    # get tables
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cur.fetchall()]
    print("Tables:", tables)
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM {t};")
        count = cur.fetchone()[0]
        print(f"Table {t}: {count} rows")
        # fetch first 5 rows if any
        cur.execute(f"SELECT * FROM {t} LIMIT 5;")
        rows = cur.fetchall()
        if rows:
            print(f"Sample rows from {t}:")
            for r in rows:
                print(r)
    conn.close()

