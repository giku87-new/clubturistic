import sqlite3, datetime

DB_PATH = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'

# Compute threshold 20 minutes ago (using local time stored in DB)
now = datetime.datetime.now()
threshold = now - datetime.timedelta(minutes=20)
threshold_str = threshold.strftime('%Y-%m-%d %H:%M:%S')

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

query = '''
SELECT id, titlu, tip, pret_intrare, data_text, creat_la,
       regula_recurenta, tip_recurenta, luna_principala, luni_active, sezon
FROM evenimente
WHERE creat_la >= ?
ORDER BY creat_la DESC
'''
cur.execute(query, (threshold_str,))
rows = cur.fetchall()

print('Rows added in the last 20 minutes (since', threshold_str, '):')
for r in rows:
    (eid, titlu, tip, pret, data_text, creat_la, regula, tip_rec, luna, luni_act, sezon) = r
    print('---')
    print(f'ID: {eid}')
    print(f'Title: {titlu}')
    print(f'Type: {tip}')
    print(f'Price: {pret}')
    print(f'Date (data_text): {data_text}')
    print(f'Created at: {creat_la}')
    print('Recurrence:')
    print(f'  regula_recurenta: {regula}')
    print(f'  tip_recurenta: {tip_rec}')
    print(f'  luna_principala: {luna}')
    print(f'  luni_active: {luni_act}')
    print(f'  sezon: {sezon}')

if not rows:
    print('No records added in the last 20 minutes.')

conn.close()
