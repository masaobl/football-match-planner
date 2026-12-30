import requests
import time
from functools import lru_cache
from threading import Lock
from services.database import save_cache, get_cache

# Izjema, kadar koordinat stadiona ni mogoče pridobiti
class StadiumNotFoundError(Exception):# exception - dedujemo lastnosti in funkcionalnosti pythonovega razreda Exception
    pass # ne dodajamo nobenih novih metod ali lastnosti

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

USER_AGENT = "football-match-planner/1.0"

# Veljavnost predpomnilnika koordinat stadionov - 30 dni
STADIUM_CACHE_SECONDS = 30 * 24 * 60 * 60

STADIUM_ALIASES = {
    "Kingston Communications Stadium": "MKM Stadium, Hull",
    "Coventry Building Society Arena": "Stadium Bowl, Coventry",
    "Sardegna Arena": "Unipol Domus, Cagliari"
}
# Zaklep za preprečevanje sočasnih zahtev; preprečuje sočasno pošiljanje zahtev - ena nit čaka na lock
nominatim_lock = Lock()

# Čas začetka zadnje zahteve na nominatim
last_request_time = 0


# Skupna funkcija za pošiljanje zahtev na Nominatim
def search_nominatim(params):
# omogoča spreminjanje globalne spremenljivke, ki je definirana zunaj
    global last_request_time

    headers = {
        "User-Agent": USER_AGENT
    }

    with nominatim_lock:#ob vstopu v ta blok se zaklep pridobi; ko se izvajanje with konca se spusti lock

        # Izračunamo pretečen čas od zadnje zahteve - pretečen čas;monotonic omogoča merjenje pretečenega časa - monotona ura je namenjena merjenju pretečenega časa in se ne spremeni zaradi sprememb sistemske ure
        elapsed = time.monotonic() - last_request_time

        # Če še ni minilo 1,1 sekunde, počakamo
        if elapsed < 1.1:
            time.sleep(1.1 - elapsed)# sleep začasno ustavi izvajanje

        last_request_time = time.monotonic() # posodobi se last request time

        response = requests.get(
            NOMINATIM_URL,
            headers=headers,
            params=params,
            timeout=10
        )

    response.raise_for_status()
#pretvori odgovor v python podatke
    return response.json()


def geocode_location(venue, address, country):#geokodiranje stadionov;
#pridobivanje geografske koordinate prek Nominatim, ki uporablja OpenStreetMap
    if not venue: #venue - ime stadiona
        raise StadiumNotFoundError("Ime stadiona ni na voljo.")

    

    # Pripravimo različne načine iskanja
    searches = []

    if venue in STADIUM_ALIASES:
        searches.append(STADIUM_ALIASES[venue])
#če naslov na voljo združimo ime stadiona in njegov naslov
    if address:
        searches.append(f"{venue}, {address}")
#iskanje po imenu in državi - če država na voljo združimo ime stadiona in državo
    if country:
        searches.append(f"{venue}, {country}")
#iskanje samo po imenu: na koncu v seznam vedno dodamo samo še ime staiona - zadnji poksus iskanja
    searches.append(venue)

    # Poskusimo z različnimi iskalnimi nizi/sprehod skozi različne iskalne nize
    for search_text in searches:
#za vsak niz pošljemo ločeno http zahtevo za api
#če stadion najdemo že v prvem poskusu se ostali poskusi ne izvedejo

        params = {
            "q": search_text,
            "format": "jsonv2",
            "limit": 5
        }#limit 5 - največje število rezultatov za posamezen iskalni niz

        print("\nIskanje:", search_text)

        results = search_nominatim(params) 

        print("Število rezultatov:", len(results))

        

        # Poiščemo rezultat, ki predstavlja stadion
        for location in results:

            if location.get("type") == "stadium":

                print("Najden stadion:", location.get("name"))

                return {
                    "latitude": float(location["lat"]),
                    "longitude": float(location["lon"]),
                    "display_name": location["display_name"]
                }

    
# sprožimo izjemo
    raise StadiumNotFoundError(
    "Koordinat stadiona ni bilo mogoče pridobiti."
)

# Pridobivanje koordinat začetne lokacije
@lru_cache(maxsize=200)#lru - least recently used, ko se predpomninik napolni se odstrani najdlje neuporaben rezultat;#python dekorator, ki omogoča shranjevanje rezultatov funkcije v predpomnilnik; 200 pomeni da si funkcija lahko zapomni največ 200 različnih kombinacij vhodnih argumentov in njihovih rezultatov
def geocode_start_location(start_location):

    # Preverimo, ali je uporabnik vnesel lokacijo
    if not start_location or not start_location.strip():
        raise ValueError("Vnesite začetno lokacijo.")

    # Odstranimo odvečne presledke
    start_location = start_location.strip()

    # Pripravimo parametre za Nominatim
    params = {
        "q": start_location,
        "format": "jsonv2",
        "featureType": "settlement",# omejitev iskanja na poseljena območja
        "limit": 1
    }

    # Pridobimo rezultate
    results = search_nominatim(params)

    # Preverimo, ali je bila lokacija najdena
    if not results:
        raise ValueError(
            "Začetne lokacije ni bilo mogoče najti."
        )

    # Izberemo prvi rezultat
    location = results[0]

    # Vrnemo koordinate in ime lokacije
    return {
        "latitude": float(location["lat"]),
        "longitude": float(location["lon"]),
        "display_name": location["display_name"]
    }

# Pridobivanje koordinat stadiona s predpomnjenjem
def get_stadium_with_cache(team):

    # Ustvarimo ključ na podlagi ID-ja ekipe; kljuc pomeni trenutno znanega domacecga stadiona ekipe z idjem id
    key = f"stadium_{team['id']}"

    # Podatki, ki jih uporabljamo za iskanje stadiona
    search = {
        "venue": team["venue"],
        "address": team["address"],
        "country": team["country"],
        "alias": STADIUM_ALIASES.get(team["venue"])
    }

    # Preverimo, ali podatki obstajajo v SQLite
    cached = get_cache(key)

    # Če so se podatki o stadionu spremenili,
    # ne uporabimo prejšnjih koordinat
    if cached and cached["data"]["search"] != search:
        cached = None

    # Če so koordinate mlajše od 30 dni
    if cached and time.time() - cached["updated_at"] < STADIUM_CACHE_SECONDS:

        print("Koordinate stadiona pridobljene iz SQLite.")

        return (
            cached["data"]["location"],
            "cache",
            cached["updated_at"]
        )

    # Poskusimo pridobiti koordinate iz Nominatima
    try:

        print("Pridobivanje koordinat iz Nominatim API-ja.")

        location = geocode_location(
            team["venue"],
            team["address"],
            team["country"]
        )

    except requests.RequestException as error:

        print("Napaka Nominatim API:", error)

        # Če nimamo shranjenih koordinat
        if cached is None:
            raise

        # Uporabimo starejše koordinate
        print("Uporabljam starejše koordinate iz SQLite.")

        return (
            cached["data"]["location"],
            "stale",
            cached["updated_at"]
        )

    # Pripravimo podatke za shranjevanje
    stadium_data = {
        "search": search,
        "location": location
    }

    # Shranimo podatke v SQLite
    save_cache(key, stadium_data)

    print("Koordinate stadiona shranjene v SQLite.")

    return location, "api", int(time.time())