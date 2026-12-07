import sqlite3

db_path = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\clubturistic.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()
# total number of event records
cur.execute('SELECT COUNT(*) FROM evenimente')
total_events = cur.fetchone()[0]
# distinct places (localitate column)
cur.execute('SELECT COUNT(DISTINCT localitate) FROM evenimente')
distinct_places = cur.fetchone()[0]
print(f"Total events: {total_events}")
print(f"Distinct localitate values: {distinct_places}")
conn.close()
