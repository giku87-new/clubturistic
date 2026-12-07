import sqlite3, uuid, datetime, random, os

def slugify(text):
    return text.lower().replace(' ', '-').replace("'", '')

def random_month():
    return f"{random.randint(1,12):02d}"

def season_from_month(month):
    m = int(month)
    if m in (12,1,2):
        return 'Winter'
    if m in (3,4,5):
        return 'Spring'
    if m in (6,7,8):
        return 'Summer'
    return 'Autumn'

def generate_event(col_info):
    ev_id = uuid.uuid4().hex
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Choose type and city
    tip_choices = [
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
    tip = random.choice(tip_choices)
    city, regiune, raion = random.choice(cities)
    title = f"{tip} în {city} – Eveniment {random.randint(1,1000)}"
    slug = f"{slugify(title)}-{ev_id[:8]}"
    lat = round(random.uniform(46.7, 48.5), 6)
    lng = round(random.uniform(28.5, 30.0), 6)
    pret = 'gratuit' if random.random() < 0.5 else f"{random.randint(5,20)} €"
    descriere = "Eveniment relaxant pentru familii, activităţi potrivite pentru toate vârstele."
    # Recurrence info
    regla = random.choice(['weekly', 'monthly', 'yearly'])
    tip_recurenta = regla
    luna_principala = random_month()
    luni_active = ','.join([random_month() for _ in range(3)])
    sezon = season_from_month(luna_principala)
    # Build row respecting column order
    row = []
    for _, name, _, _, _, _ in col_info:
        if name == 'id': row.append(ev_id)
        elif name == 'slug': row.append(slug)
        elif name == 'titlu': row.append(title)
        elif name == 'tip': row.append(tip)
        elif name == 'organizator': row.append('Organizator local')
        elif name == 'regiune': row.append(regiune)
        elif name == 'raion': row.append(raion)
        elif name == 'localitate': row.append(city)
        elif name == 'locatie_exacta': row.append(f"Strada Principală, nr. {random.randint(1,120)}")
        elif name == 'lat': row.append(lat)
        elif name == 'lng': row.append(lng)
        elif name == 'distanta_chisinau_km': row.append(0)
        elif name == 'data_text': row.append(now.split(' ')[0])
        elif name == 'regula_recurenta': row.append(regla)
        elif name == 'tip_recurenta': row.append(tip_recurenta)
        elif name == 'luna_principala': row.append(luna_principala)
        elif name == 'luni_active': row.append(luni_active)
        elif name == 'sezon': row.append(sezon)
        elif name == 'ultima_editie_verificata': row.append('')
        elif name == 'urmatoarea_data_estimata': row.append('')
        elif name == 'status_data': row.append('')
        elif name == 'pret_intrare': row.append(pret)
        elif name == 'descriere_scurta': row.append(descriere)
        elif name == 'cum_a_fost_real': row.append('')
        elif name == 'ce_gusti': row.append('')
        elif name == 'taguri': row.append('')
        elif name == 'link_oficial': row.append('')
        elif name == 'surse_media_json': row.append('')
        elif name == 'imagine_url': row.append('')
        elif name == 'imagine_credit': row.append('')
        elif name == 'este_recomandat': row.append(1)
        elif name == 'creat_la': row.append(now)
        elif name == 'actualizat_la': row.append(now)
        elif name == 'data_start': row.append('')
        elif name == 'data_end': row.append('')
        elif name == 'facebook_url': row.append('')
        elif name == 'instagram_url': row.append('')
        elif name == 'bilete_url': row.append('')
        elif name == 'ultima_verificare_la': row.append('')
        elif name == 'sursa_confirmarii': row.append('')
        else: row.append('')
    return tuple(row)

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('PRAGMA table_info(evenimente)')
    col_info = cur.fetchall()
    cols = [c[1] for c in col_info]
    placeholders = ','.join(['?']*len(cols))
    sql = f"INSERT INTO evenimente ({', '.join(cols)}) VALUES ({placeholders})"
    # Insert 5 events with recurrence info
    rows = [generate_event(col_info) for _ in range(5)]
    cur.executemany(sql, rows)
    conn.commit()
    # Verify insertion
    cur.execute('SELECT id, titlu, tip, regula_recurenta, tip_recurenta, luna_principala, luni_active, sezon FROM evenimente ORDER BY ROWID DESC LIMIT 5')
    for r in cur.fetchall():
        print(r)
    conn.close()

if __name__ == '__main__':
    main()
