import json
import time
from multiprocessing.connection import Client

PIPE_ADDRESS = r"\\.\pipe\football_match_planner"
AUTH_KEY = b"football-planner"


def send_visit_data(data, retries=3):
    last_error = None
    #poskušamo povezavo večkrat (da je komunikacija obvladana, če proces ni takoj na voljo)
    for attempt in range(retries):
        try:
            connection = Client(
                PIPE_ADDRESS,
                family="AF_PIPE",
                authkey=AUTH_KEY
            )
#python dict -> json -> utf-8 bytes  ->named pipe
            connection.send_bytes(
                json.dumps(data).encode("utf-8")
            )

            raw_response = connection.recv_bytes()

            connection.close()
# bytes -> string -> dict
            return json.loads(
                raw_response.decode("utf-8")
            )
#če pipe ne obstaja/ server ni zagnan, client ne crasha
        except (FileNotFoundError, ConnectionRefusedError, OSError) as exc:
            last_error = exc
#poskus 1, počakaj 0,5 postkus 2 ,...
            if attempt < retries - 1:
                time.sleep(0.5)
#po 3 poskusih še vedno ne gre
    return {
        "success": False,
        "error": "Storitev za načrtovanje trenutno ni na voljo."
    }

if __name__ == "__main__":
    test_data = {
        "home_team": "Arsenal FC",
        "away_team": "Chelsea FC",
        "stadium": "Emirates Stadium",
        "kickoff": "2026-12-05T18:00:00+00:00",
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