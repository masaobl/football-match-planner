import os # omogoča dostop do okoljskih spremenljivk

import requests # omogoča pošiljanje http zahtev na zunanje apije
from dotenv import load_dotenv # omogoča nalaganje spremenljivk iz datoteke .env.
import time
from datetime import datetime, timezone
from services.database import save_cache, get_cache

load_dotenv()

API_KEY = os.getenv("FOOTBALL_API_KEY")

BASE_URL = "https://api.football-data.org/v4"

# Veljavnost predpomnilnika tekem v sekundah (1h)
MATCH_CACHE_SECONDS = 3600
# Veljavnost predpomnilnika ekip - 7 dni
TEAM_CACHE_SECONDS = 7 * 24 * 60 * 60
# Veljavnost predpomnilnika arhiva - 6 ur
ARCHIVE_CACHE_SECONDS = 6 * 60 * 60

def get_upcoming_matches(competition_code):
    if not API_KEY:
        raise Exception(
            "FOOTBALL_API_KEY manjka v .env datoteki."
        )
    url = (
        f"{BASE_URL}/competitions/"
        f"{competition_code}/matches"
    )
    headers = {
        "X-Auth-Token": API_KEY
    }
    params = {
       "status": "SCHEDULED" 
    }
    response = requests.get(url, headers=headers, params=params, timeout=10)
    response.raise_for_status() # preveri ali je v http zahtevi prišlo do napake

    data = response.json()

    matches = []

    for match in data.get("matches", []):# poskuša iz slovarja data pridobiti vrednost pod ključem matches,če ključ ne obstaja vrne prazen seznam
        matches.append({ #za vsako tekmo ustvarim nov slovar in ga z metodo append dodam v seznam matches
            "id": match["id"],
            "date": match["utcDate"],
            "home_team": match["homeTeam"]["name"],
            "away_team": match["awayTeam"]["name"],
            "home_team_id": match["homeTeam"]["id"]
        })

    return matches

def get_team_details(team_id):
    if not API_KEY:
        raise Exception(
           "FOOTBALL_API_KEY manjka v .env datoteki." 
        )
    url = f"{BASE_URL}/teams/{team_id}"

    headers = {
        "X-Auth-Token": API_KEY
    }

    response = requests.get(url, headers=headers, timeout=10)

    response.raise_for_status()#preveri ali je v http zahtevi prišlo do napake

    data = response.json()

    return {
        "id": data["id"],
        "name": data["name"],
        "venue": data.get("venue"),
        "address": data.get("address"),
        "country": (data.get("area") or {}).get("name")
    }

def find_last_round(matches):
# za hrambo tekme posameznega kroga
    rounds = {}

    # Pregledamo vse tekme ki jih vrne API;Razvrstimo tekme po krogih
    for match in matches:
# pridobimo številko kroga posamezne tekme
        number = match.get("matchday")

        if number is None:
            continue
        # če krog še ne obstaja v slovarju zanj ustvarimo prazen seznam
        if number not in rounds:
            rounds[number] = []
# tekmo dodamo v ustrezen krog
        rounds[number].append(match)
# rounds = {14: [tekma1, tekma2, tekma3], 15: [tekma4, tekma5, tekma6],...}
    # Pregledamo kroge od največjega do najmanjšega
    for number in sorted(rounds, reverse=True):

        games = rounds[number]

        # Preverimo, ali so vse tekme zaključene
        #all preveri ali pogoj velja za vse elemente seznama
        if all(game["status"] == "FINISHED" for game in games):
            return number, games #ko najdemo popolnoma zaključen krog vrnemo njegovo številko in seznam tekem

    return None, []

def get_last_finished_round(competition_code):

    if not API_KEY:
        raise Exception(
            "FOOTBALL_API_KEY manjka v .env datoteki."
        )

    url = f"{BASE_URL}/competitions/{competition_code}/matches"

    headers = {
        "X-Auth-Token": API_KEY
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=10
    )

    response.raise_for_status()

    data = response.json()

    matches = data.get("matches", [])

    round_number, finished_matches = find_last_round(matches)

    archive = []

    for match in finished_matches:

        archive.append({
            "id": match["id"],

            "competition_id": match["competition"]["id"],
            "competition": match["competition"]["name"],

            "matchday": match["matchday"],
            "date": match["utcDate"],
            "status": match["status"],

            "home_team_id": match["homeTeam"]["id"],
            "home_team": match["homeTeam"]["name"],

            "away_team_id": match["awayTeam"]["id"],
            "away_team": match["awayTeam"]["name"],

            "home_goals": match["score"]["fullTime"]["home"],
            "away_goals": match["score"]["fullTime"]["away"]
        })

    return {
        "round": round_number,
        "matches": archive
    }

# Izločimo tekme, ki so se že začele
def future_matches(matches):

    # Trenutni datum in ura v UTC
    now = datetime.now(timezone.utc)

    result = []

    for match in matches:

        # Pretvorimo datum tekme iz niza v datetime
        kickoff = datetime.fromisoformat(
            match["date"].replace("Z", "+00:00")
        )

        # Ohranimo samo prihodnje tekme
        if kickoff > now:
            result.append(match)

    return result

# Pridobivanje prihodnjih tekem s predpomnjenjem
def get_matches_with_cache(competition_code):

    # Ustvarimo ključ za posamezno ligo; tako se podatki posameznih lig ne bodo prepisovali med seboj
    key = f"matches_{competition_code}"

    # Preverimo, ali podatki obstajajo v SQLite; ce ne potem je None
    cached = get_cache(key)

    # Če podatki obstajajo in so mlajši od ene ure
    if cached and time.time() - cached["updated_at"] < MATCH_CACHE_SECONDS:
# funkcija uporabi podatke iz SQL lite in ne izvede zunanje http zahteve
        print("Tekme pridobljene iz SQLite:", competition_code)
#vrne cache
        return (
            future_matches(cached["data"]),
            "cache",
            cached["updated_at"]
        )

    # Poskusimo pridobiti sveže podatke iz API-ja
    try:

        print("Pridobivanje tekem iz API-ja:", competition_code)

        matches = get_upcoming_matches(competition_code)

        # Izločimo že začete tekme
        upcoming = future_matches(matches)

    except requests.RequestException as error:

        print("Napaka Football-data API:", error)

        # Če nimamo shranjenih podatkov, posredujemo napako
        if cached is None:
            raise

        # Uporabimo zadnje uspešno shranjene podatke
        print("Uporabljam starejše podatke iz SQLite.")

        return (
            future_matches(cached["data"]),
            "stale",# stari podatki
            cached["updated_at"]
        )

    # Shranimo uspešno pridobljene podatke
    save_cache(key, upcoming)

    print("Tekme shranjene v SQLite:", competition_code)
# api - vir podatkov, int time - cas pridobivanja podatkov
    return upcoming, "api", int(time.time())

# Pridobivanje podatkov o ekipi s predpomnjenjem
def get_team_with_cache(team_id):

    # Ustvarimo ključ za posamezno ekipo
    key = f"team_{team_id}"

    # Preverimo, ali podatki obstajajo v SQLite
    cached = get_cache(key)

    # Če so podatki mlajši od 7 dni
    if cached and time.time() - cached["updated_at"] < TEAM_CACHE_SECONDS:

        print("Podatki o ekipi pridobljeni iz SQLite:", team_id)

        return (
            cached["data"],
            "cache",
            cached["updated_at"]
        )

    # Poskusimo pridobiti sveže podatke iz API-ja
    try:

        print("Pridobivanje podatkov o ekipi iz API-ja:", team_id)

        team = get_team_details(team_id)

    except requests.RequestException as error:

        print("Napaka Football-data API:", error)

        # Če nimamo shranjenih podatkov
        if cached is None:
            raise

        # Uporabimo starejše podatke iz SQLite
        print("Uporabljam starejše podatke o ekipi iz SQLite.")

        return (
            cached["data"],
            "stale",
            cached["updated_at"]
        )

    # Shranimo uspešno pridobljene podatke
    save_cache(key, team)

    print("Podatki o ekipi shranjeni v SQLite:", team_id)

    return team, "api", int(time.time())

# Pridobivanje arhiva tekem s predpomnjenjem
def get_archive_with_cache(competition_code):

    # Ustvarimo ključ za posamezno ligo
    key = f"archive_{competition_code}"

    # Preverimo, ali podatki obstajajo v SQLite
    cached = get_cache(key)

    # Če so podatki mlajši od 6 ur
    if cached and time.time() - cached["updated_at"] < ARCHIVE_CACHE_SECONDS:

        print("Arhiv pridobljen iz SQLite:", competition_code)

        return (
            cached["data"],
            "cache",
            cached["updated_at"]
        )

    # Poskusimo pridobiti sveže podatke iz API-ja
    try:

        print("Pridobivanje arhiva iz API-ja:", competition_code)

        archive = get_last_finished_round(
            competition_code
        )


    except requests.RequestException as error:

        print("Napaka Football-data API:", error)

        # Če nimamo shranjenih podatkov
        if cached is None:
            raise

        # Uporabimo zadnje uspešno shranjene podatke
        print("Uporabljam starejši arhiv iz SQLite.")

        return (
            cached["data"],
            "stale",
            cached["updated_at"]
        )

    # Shranimo arhiv v SQLite
    save_cache(key, archive)

    print("Arhiv shranjen v SQLite:", competition_code)

    return archive, "api", int(time.time())