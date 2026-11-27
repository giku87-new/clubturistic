import sqlite3, datetime

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM evenimente')
    total = cur.fetchone()[0]
    cur.execute('SELECT MIN(data_text), MAX(data_text) FROM evenimente')
    min_date, max_date = cur.fetchone()
    print(f'Total rows: {total}')
    print(f'Date range: {min_date} .. {max_date}')
    conn.close()

if __name__ == '__main__':
    main()
