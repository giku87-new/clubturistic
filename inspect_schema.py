import sqlite3, json, os, datetime, sys
db_path = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md\\clubturistic.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute("PRAGMA table_info(evenimente);")
rows = cur.fetchall()
print('Schema rows:', rows)
conn.close()
