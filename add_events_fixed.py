import sqlite3, uuid, datetime, random

def slugify(text):
    return text.lower().replace(' ', '-').replace("'", '')

def generate_events(num):
    types = [
        'Festival Cultural & Muzică',
        'Festival Gastronomic',
        'Sport & Vin',
        'Târg Producători & Meșteșuguri',
        'Târg Sezonier',
        'Ziua Ușilor Deschise & Vin',
        'Open‑door museum',
        'Nature park',
        'Spa‑retreat',
        'Art‑craft workshop'
    ]
    cities = [
        ('Chișinău', 'Chișinău', 'Centru'),
        ('Bălți', 'Bălți', 'Centru'),
        ('Cahul', 'Cahul', 'Cahul'),
        ('Orhei', 'Orhei', 'Orhei')
    ]
    events = []
    for i in range(num):
        tip = random.choice(types)
        city, regiune, raion = random.choice(cities)
        title = f"{tip} în {city} – Eveniment {i+1}"
        ev_id = uuid.uuid4().hex
        slug = slugify(title)
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        lat = round(random.uniform(46.7, 48.5), 6)
        lng = round(random.uniform(28.5, 30.0), 6)
        pret = 'gratuit' if random.random() < 0.5 else f"{random.randint(5,20)} €"
        descriere = "Un eveniment relaxant pentru familii, cu activităţi potrivite pentru toate vârstele."
        # Columns we will fill (18 columns)
        events.append((
            ev_id,                     # id
            slug,                      # slug
            title,                     # titlu
            tip,                       # tip
            'Organizator local',       # organizator
            regiune,                   # regiune
            raion,                     # raion
            city,                      # localitate
            f"Strada Principală, nr. {random.randint(1,100)}",  # locatie_exacta
            lat,                       # lat
            lng,                       # lng
            0,                         # distanta_chisinau_km (placeholder)
            now.split(' ')[0],        # data_text (date part)
            pret,                      # pret_intrare
            descriere,                 # descriere_scurta
            1,                         # este_recomandat
            now,                       # creat_la
            now                        # actualizat_la
        ))
    return events

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    events = generate_events(20)
    cols_to_insert = (
        'id', 'slug', 'titlu', 'tip', 'organizator', 'regiune', 'raion', 'localitate',
        'locatie_exacta', 'lat', 'lng', 'distanta_chisinau_km', 'data_text',
        'pret_intrare', 'descriere_scurta', 'este_recomandat', 'creat_la', 'actualizat_la'
    )
    placeholders = ','.join(['?']*len(cols_to_insert))
    sql = f"INSERT INTO evenimente ({', '.join(cols_to_insert)}) VALUES ({placeholders})"
    cur.executemany(sql, events)
    conn.commit()
    # Verify insertion of last 20 rows
    cur.execute('SELECT id, titlu, tip, pret_intrare FROM evenimente ORDER BY ROWID DESC LIMIT 20')
    rows = cur.fetchall()
    for r in rows:
        print(r)
    conn.close()

if __name__ == '__main__':
    main()
