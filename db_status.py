import sqlite3

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM evenimente')
    total = cur.fetchone()[0]
    cur.execute('SELECT id, titlu, tip, pret_intrare FROM evenimente ORDER BY ROWID DESC LIMIT 5')
    rows = cur.fetchall()
    print('Total rows in evenimente:', total)
    print('Last 5 rows (id, titlu, tip, pret):')
    for r in rows:
        print(r)
    conn.close()

if __name__ == '__main__':
    main()
