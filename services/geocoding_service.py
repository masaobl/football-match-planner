import requests
import time
from functools import lru_cache
from threading import Lock

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

USER_AGENT = "football-match-planner/1.0"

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

#lru - least recently used, ko se predpomninik napolni se odstrani najdlje neuporaben rezultat
@lru_cache(maxsize=200) #python dekorator, ki omogoča shranjevanje rezultatov funkcije v predpomnilnik; 200 pomeni da si funkcija lahko zapomni največ 200 različnih kombinacij vhodnih argumentov in njihovih rezultatov
def geocode_location(venue, address, country):#geokodiranje stadionov; če funkcijo večkrat pokličemo s istimi argumenti, ne bo ponovno pošiljala http zahtev na nominatim ampak vrnila že shranjen rezultat
#pridobivanje geografske koordinate prek Nominatim, ki uporablja OpenStreetMap
    if not venue: #venue - ime stadiona
        raise Exception("Ime stadiona ni na voljo.")

    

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

    

    raise Exception(
        "Lokacije stadiona ni bilo mogoče najti."
    )

# Pridobivanje koordinat začetne lokacije
@lru_cache(maxsize=200)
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