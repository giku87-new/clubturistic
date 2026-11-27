import sqlite3, sys

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    # Get the last 20 inserted rows (by ROWID)
    cur.execute('SELECT * FROM evenimente ORDER BY ROWID DESC LIMIT 20')
    rows = cur.fetchall()
    # Verify NOT NULL columns (list from schema)
    cur.execute('PRAGMA table_info(evenimente)')
    cols = cur.fetchall()
    notnull_cols = [c[1] for c in cols if c[3]==1]  # notnull flag
    errors = []
    for i, row in enumerate(rows):
        for col_name, value in zip([c[1] for c in cols], row):
            if col_name in notnull_cols and (value is None or value == ''):
                errors.append(f"Row {i+1} missing required {col_name}")
    # Check for duplicate IDs (should be unique)
    ids = [r[0] for r in rows]
    if len(set(ids)) != len(ids):
        errors.append('Duplicate IDs found in latest batch')
    if errors:
        print('Validation FAILED')
        for e in errors:
            print(e)
        sys.exit(1)
    else:
        print('Validation PASSED')
    conn.close()

if __name__ == '__main__':
    main()
