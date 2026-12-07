import sqlite3, json, os

DB_PATH = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\clubturistic.db"
OUTPUT_PATH = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\sample_events.json"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("SELECT * FROM evenimente LIMIT 20")
rows = cur.fetchall()
# Get column names
col_names = [description[0] for description in cur.description]
# Convert to list of dicts
records = [dict(zip(col_names, row)) for row in rows]
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)
print(f"Wrote {len(records)} records to {OUTPUT_PATH}")
conn.close()
