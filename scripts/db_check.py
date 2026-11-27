import sqlite3, os, json, sys

db_path = os.path.join(os.path.dirname(__file__), '..', 'clubturistic.db')
if not os.path.exists(db_path):
    print('Database not found at', db_path)
    sys.exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()

# List tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables:', cur.fetchall())

for tbl in ['evenimente', 'search_fts', 'swarm_120_runs']:
    cur.execute(f'SELECT COUNT(*) FROM {tbl}')
    print(f'{tbl} rows:', cur.fetchone()[0])

# Last 5 events
cur.execute('SELECT id, titlu, data_start, raion FROM evenimente ORDER BY rowid DESC LIMIT 5')
print('Last 5 evenimente:', cur.fetchall())

# Check checkpoint
checkpoint_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'swarm_120_checkpoint.json')
print('Checkpoint exists:', os.path.exists(checkpoint_path))
