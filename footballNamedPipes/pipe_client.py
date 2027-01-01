import json
import time
import os # komunikacija s operacijskim sistemom
from pathlib import Path
from dotenv import load_dotenv
from multiprocessing import AuthenticationError #uvoz izjeme pri preverjanju pristosti pri komunikaciji med procesi
from multiprocessing.connection import Client #omogoča vzpovstavitev povezave s strežniškim procesom


# Naložimo .env iz korenske mape projekta
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

PIPE_ADDRESS = r"\\.\pipe\football_match_planner"

# Pridobimo avtentikacijski ključ
auth_key = os.getenv("PIPE_AUTH_KEY")

if not auth_key:
    raise RuntimeError("PIPE_AUTH_KEY manjka v .env datoteki.")

AUTH_KEY = auth_key.encode("utf-8")# kljuc v obliki bytes


# Pošiljanje podatkov strežniškemu procesu
def send_visit_data(data, retries=3):
#poskušamo povezavo večkrat (da je komunikacija obvladana, če proces ni takoj na voljo)
    for attempt in range(retries):

        try:

            # Vzpostavimo povezavo s poimenovano cevjo
            with Client(# povezava po zakljucku bloka samodejno zapre, tudi ce pride do izjeme
                PIPE_ADDRESS,
                family="AF_PIPE",# kaj je af_pipe - za komunikacijo uporabljamo windows named pipes
                authkey=AUTH_KEY
            ) as connection:

                # Pretvorimo podatke v JSON ter v byte in jih pošljemo
                connection.send_bytes(
                    json.dumps(data).encode("utf-8")
                )

                # Na odgovor čakamo največ 5 sekund, če ni vrnemo sporocilo
                if not connection.poll(5):

                    return {
                        "success": False,
                        "error": (
                            "Storitev za načrtovanje se "
                            "ni pravočasno odzvala."
                        )
                    }

                # Prejmemo odgovor strežnika
                raw_response = connection.recv_bytes()

                # Pretvorimo odgovor nazaj v Python slovar
                return json.loads(# bytes -> string -> dict
                    raw_response.decode("utf-8")
                )
        
        except (OSError, EOFError, AuthenticationError) as error:

            print("Napaka pri komunikaciji s cevjo:", error)

            # Počakamo pred naslednjim poskusom
            #poskus 1, pocakaj 0,5, poskus 2 ...
            if attempt < retries - 1:
                time.sleep(0.5)

    # Če nobena povezava ni bila uspešna
    return {
        "success": False,
        "error": "Storitev za načrtovanje trenutno ni na voljo."
    }


# Samostojno testiranje klienta
if __name__ == "__main__":

    test_data = {
        "home_team": "Arsenal FC",
        "away_team": "Chelsea FC",
        "stadium": "Emirates Stadium",
        "kickoff": "2027-01-15T18:00:00+00:00",
        "route_duration_minutes": 180,
        "weather": {
            "temperature": 6,
            "precipitation_probability": 70
        }
    }

    result = send_visit_data(test_data)

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False
    ))