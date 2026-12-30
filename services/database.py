import json #pretvorba podatkov med python in json
import sqlite3 # delo s podatkovno bazo sqllite
import time # pridobivanje trenutnega časa
from contextlib import closing # samodejno zapiranje povezave s bazo
from pathlib import Path # določanje poti do datoteke


# Pot do podatkovne baze
#file - trenutna datoteka database.py; resolve pridobi absolutno pot; parent - mapa services; parent parent glavna mapa projekta; instance - mapa s podatkovno bazo; football.db - datoteka podatkovne baze
DB_PATH = Path(__file__).resolve().parent.parent / "instance" / "football.db"


# Ustvarjanje podatkovne baze in tabele
def init_db():

    # Ustvarimo mapo instance, če še ne obstaja
    DB_PATH.parent.mkdir(exist_ok=True)

    # Povezava s podatkovno bazo; če datoteka še ne obstaja jo sqllite ustvari; po koncanem delu se povezava samodejno zapre
    with closing(sqlite3.connect(DB_PATH)) as db:# closing poskrbi da se po zakljucku bloka povezava samodejno zapre

        db.execute("""
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY NOT NULL,
                data TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            )
        """)# data - podatki shranjeni v obliki JSON besedila

        db.commit()


# Shranjevanje podatkov v predpomnilnik
def save_cache(key, data):

    with closing(sqlite3.connect(DB_PATH)) as db:
# insert or replace - če zapis s ključem ne obstaja ustvari nov zapis, ce ze obstaja se nadomesti z novejsimi podatki
        db.execute("""
            INSERT OR REPLACE INTO api_cache
            (cache_key, data, updated_at)
            VALUES (?, ?, ?)
        """, (
            key,
            json.dumps(data, ensure_ascii=False), # pythonov slovar ali seznam pretvori v besediloo json ki ga shranimo v stolpec text
            int(time.time())
        ))

        db.commit()


# Pridobivanje podatkov iz predpomnilnika; pridobi zapis iz podatkovne baze glede na kljuc
def get_cache(key):

    with closing(sqlite3.connect(DB_PATH)) as db:

        row = db.execute("""
            SELECT data, updated_at
            FROM api_cache
            WHERE cache_key = ?
        """, (key,)).fetchone()

    # Če podatkov v bazi ni
    if row is None:
        return None

    # Vrnemo podatke in čas zadnje posodobitve
    return {
        "data": json.loads(row[0]),# pretvori shranjeno JSON besedilo nazaj v python podatke
        "updated_at": row[1]
    }