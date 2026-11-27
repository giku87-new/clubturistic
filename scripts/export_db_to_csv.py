import sqlite3, csv, os, sys

DB_PATH = os.path.abspath('clubturistic.db')
EXPORT_DIR = os.path.abspath('exported_csv')

if not os.path.isfile(DB_PATH):
    print('Database not found')
    sys.exit(1)

os.makedirs(EXPORT_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Get list of tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
tables = [row[0] for row in cur.fetchall()]

for table in tables:
    cur.execute(f'SELECT * FROM {table}')
    rows = cur.fetchall()
    col_names = [description[0] for description in cur.description]
    csv_path = os.path.join(EXPORT_DIR, f'{table}.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(col_names)
        writer.writerows(rows)
    print(f'Exported {table} to {csv_path}')

print('All tables exported.')
