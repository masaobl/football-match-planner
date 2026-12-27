import requests
import time
from functools import lru_cache


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

USER_AGENT = "football-match-planner/1.0"

STADIUM_ALIASES = {
    "Kingston Communications Stadium": "MKM Stadium, Hull",
    "Coventry Building Society Arena": "Stadium Bowl, Coventry",
    "Sardegna Arena": "Unipol Domus, Cagliari"
}
#lru - least recently used, ko se predpomninik napolni se odstrani najdlje neuporaben rezultat
@lru_cache(maxsize=200) #python dekorator, ki omogoča shranjevanje rezultatov funkcije v predpomnilnik; 200 pomeni da si funkcija lahko zapomni največ 200 različnih kombinacij vhodnih argumentov in njihovih rezultatov
def geocode_location(venue, address, country):#geokodiranje stadionov; če funkcijo večkrat pokličemo s istimi argumenti, ne bo ponovno pošiljala http zahtev na nominatim ampak vrnila že shranjen rezultat
#pridobivanje geografske koordinate prek Nominatim, ki uporablja OpenStreetMap
    if not venue: #venue - ime stadiona
        raise Exception("Ime stadiona ni na voljo.")

    headers = {
        "User-Agent": USER_AGENT
    }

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

        response = requests.get(
            NOMINATIM_URL,
            headers=headers,
            params=params,
            timeout=10 #cakanje na podatke
        )

        print("HTTP status:", response.status_code)

        response.raise_for_status()
#JSON v pythonov seznam slovarjev
        results = response.json()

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

        # Počakamo pred naslednjim poskusom
        if search_text != searches[-1]:#s pogojem preverimo ali trenutni iskalni niz ni enak zadnjemu iskalnemu nizu
            time.sleep(1.1)#če nismo pri zadnjem poskusu program počaka 1,1 sekunde

    raise Exception(
        "Lokacije stadiona ni bilo mogoče najti."
    )