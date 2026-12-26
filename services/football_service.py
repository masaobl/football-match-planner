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