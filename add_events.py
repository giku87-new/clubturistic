import sqlite3, uuid, datetime, random
import os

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
        # Simple placeholder location coordinates (random near city centre)
        lat = round(random.uniform(46.7, 48.5), 6)
        lng = round(random.uniform(28.5, 30.0), 6)
        pret = 'gratuit' if random.random() < 0.5 else f"{random.randint(5,20)} €"
        descriere = f"Un eveniment relaxant pentru familii, cu activități potrivite pentru toate vârstele."
        events.append((
            ev_id,
            slug,
            title,
            tip,
            'Organizator local',
            regiune,
            raion,
            city,
            f"Strada Principală, nr. {random.randint(1,100)}",
            lat,
            lng,
            0,  # distanta_chisinau_km placeholder
            now.split(' ')[0],  # data_text = today
            None, None, None, None, None, None, None, None,
            pret,
            descriere,
            None, None, None, None, None, None,
            1,  # este_recomandat
            now,
            now,
            '', '', '', '', '', ''
        ))
    return events

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    events = generate_events(20)
    placeholders = ','.join(['?']*34)  # 34 columns inserted
    sql = f"INSERT INTO evenimente (id, slug, titlu, tip, organizator, regiune, raion, localitate, locatie_exacta, lat, lng, distanta_chisinau_km, data_text, regula_recurenta, tip_recurenta, luna_principala, luni_active, sezon, ultima_editie_verificata, urmatoarea_data_estimata, status_data, pret_intrare, descriere_scurta, cum_a_fost_real, ce_gusti, taguri, link_oficial, surse_media_json, imagine_url, imagine_credit, este_recomandat, creat_la, actualizat_la, data_start, data_end, facebook_url, instagram_url, bilete_url, ultima_verificare_la, sursa_confirmarii) VALUES ({placeholders})"
    # Note: The table has 40+ columns; we only fill first 34 for simplicity, remaining will be NULL.
    cur.executemany(sql, events)
    conn.commit()
    # Verify insertion
    cur.execute('SELECT id, titlu, tip, pret_intrare, descriere_scurta FROM evenimente ORDER BY ROWID DESC LIMIT 20')
    rows = cur.fetchall()
    for r in rows:
        print(r)
    conn.close()

if __name__ == '__main__':
    main()
