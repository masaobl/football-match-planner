import os # omogoča dostop do okoljskih spremenljivk

import requests # omogoča pošiljanje http zahtev na zunanje apije
from dotenv import load_dotenv # omogoča nalaganje spremenljivk iz datoteke .env.

load_dotenv()

API_KEY = os.getenv("FOOTBALL_API_KEY")

BASE_URL = "https://api.football-data.org/v4"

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
