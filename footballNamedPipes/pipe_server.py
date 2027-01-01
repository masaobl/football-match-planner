import json
import os
from datetime import datetime, timedelta #za računanje časa odhoda in prihoda
from multiprocessing.connection import Listener #ustvari server ki čaka na povezave prek named pipe
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

PIPE_ADDRESS = r"\\.\pipe\football_match_planner"

auth_key = os.getenv("PIPE_AUTH_KEY")

if not auth_key:
    raise RuntimeError("PIPE_AUTH_KEY manjka v .env datoteki.")

AUTH_KEY = auth_key.encode("utf-8")


def calculate_visit_plan(data):
    #iz iso v datetime
    kickoff = datetime.fromisoformat(
        data["kickoff"].replace("Z", "+00:00")
    )

    route_duration = int(data["route_duration_minutes"])

    # Želimo biti na stadionu eno uro pred tekmo
    arrival_buffer = 60

    # Dodamo 10 % rezerve zaradi prometa,
    # najmanj pa 15 minut
    travel_buffer = max(
        15,
        round(route_duration * 0.10)
    )

    recommended_arrival = kickoff - timedelta(
        minutes=arrival_buffer
    )

    recommended_departure = recommended_arrival - timedelta(
        minutes=route_duration + travel_buffer
    )

    #opozorila glede vremena
    warnings = []

    weather = data.get("weather") or {}

    temperature = weather.get("temperature")
    precipitation = weather.get("precipitation_probability")

    if precipitation is not None and precipitation >= 50:
        warnings.append(
            "Pričakovana je večja verjetnost padavin."
        )

    if temperature is not None and temperature <= 5:
        warnings.append(
            "Pričakovane so nizke temperature."
        )

    if route_duration >= 360:
        warnings.append(
            "Predvidena vožnja traja šest ur ali več."
        )

    warnings.append(
        "Priporočen je prihod na stadion najmanj 60 minut pred tekmo."
    )

    return {
        "match": f'{data["home_team"]} - {data["away_team"]}',
        "stadium": data["stadium"],
        "recommended_arrival": recommended_arrival.isoformat(),
        "recommended_departure": recommended_departure.isoformat(),
        "travel_buffer_minutes": travel_buffer,
        "warnings": warnings
    }


def main():
    print("Named Pipe server se zaganja...")
    print(f"Pipe: {PIPE_ADDRESS}")

    #to ustvari named pipe sever
    with Listener(#af pipe pove da uporabi windows named pipes
        PIPE_ADDRESS,
        family="AF_PIPE",
        authkey=AUTH_KEY
    ) as listener:

        print("Server čaka na povezave.")

        while True:
            #čakaj da se poveže klient
            connection = listener.accept()

            try:
                #server prejme podatke kot bytes
                raw_data = connection.recv_bytes()

                #json loads pretvori json v python dictionary
                request_data = json.loads(
                    raw_data.decode("utf-8")
                )

                result = calculate_visit_plan(request_data)

                response = {
                    "success": True,
                    "data": result
                }

            except Exception as exc:
                response = {
                    "success": False,
                    "error": str(exc)
                }
        
            # Pošljemo odgovor klientu
            try:
                #dict -> json string -> utf bytes -> named pipe
                connection.send_bytes(
                    json.dumps(response).encode("utf-8")
                )

            except OSError as error:

                print("Klient je prekinil povezavo:", error)

            finally:

                connection.close()


if __name__ == "__main__":
    main()