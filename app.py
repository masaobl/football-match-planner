from flask import Flask, render_template, jsonify, request, Response
#render_template je foo za prikaz HTML datotek
from services.football_service import (get_upcoming_matches,get_team_details,get_last_finished_round)
from services.geocoding_service import (geocode_location, geocode_start_location)
from services.xml_service import pripravi_arhiv, izvozi_xml
from services.weather_service import get_weather
from services.route_service import get_route
import requests
import json 
import traceback

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")

# Prikaz strani arhiva
@app.route("/arhiv")
def arhiv():
    return render_template("arhiv.html")


#pridobi scheduled tekme določene lige
@app.route("/api/matches")
def matches():
    competition = request.args.get(
        "competition",
        "PL"
    )

    try:
        match_list = get_upcoming_matches(
            competition
        )

        return jsonify({
            "success": True,
            "matches": match_list
        })

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

#pridobimo koordinate stadiona iz team id
@app.route("/api/stadium/<int:team_id>")
def stadium(team_id):
    try:
        print("\n========== ISKANJE STADIONA ==========")
        print("Team ID:", team_id)

        team = get_team_details(team_id)

        print("Ekipa:", team["name"])
        print("Stadion:", team["venue"])

        location = geocode_location(team["venue"],team["address"],team["country"])

        return jsonify({
            "success": True,

            "team": team["name"],

            "stadium": team["venue"],

            "address": team["address"],

            "latitude":location["latitude"],

            "longitude":location["longitude"],

            "display_name":location["display_name"]
        })
    except Exception as error:
        
        print("NAPAKA:", error)
        traceback.print_exc()

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

# Pridobivanje tekem zadnjega zaključenega kroga
@app.route("/api/archive")
def archive():

    competition = request.args.get(
        "competition",
        "PL"
    )

    allowed_leagues = ["PL", "PD", "BL1", "SA", "FL1"]

    if competition not in allowed_leagues:
        return jsonify({
            "success": False,
            "error": "Liga ni podprta."
        }), 400

    try:

        # Pridobivanje zadnjega zaključenega kroga
        result = get_last_finished_round(competition)

        # Obdelava podatkov preko XML
        povezane_tekme = pripravi_arhiv(
            result["matches"]
        )

        return jsonify({
            "success": True,
            "round": result["round"],
            "matches": povezane_tekme
        })

    except Exception as error:

        print("Napaka pri pridobivanju arhiva:", error)

        return jsonify({
            "success": False,
            "error": "Arhiva tekem ni bilo mogoče pridobiti."
        }), 500

# Izvoz filtriranih tekem v XML ali JSON
@app.route("/api/archive/export/<format>", methods=["POST"])
def export_archive(format):

    matches = request.get_json()
# foo isinstance preveri ali je spremenljivka določenega podatkovnega tipa (v tem primeru seznam)
# not matches - preveri ali je seznam prazen oziroma je vrednost neresnicna
    if not isinstance(matches, list) or not matches:
        return jsonify({
            "success": False,
            "error": "Ni podatkov za izvoz."
        }), 400
# določa imena atributov, da prejeti podatki ne morejo dodajati poljubnih imen xml elementov
    allowed_fields = {
        "id", "datum", "casUTC", "status", "krog",
        "tekmovanje", "tekmovanjeId",
        "domacaEkipa", "domacaEkipaId",
        "gostujocaEkipa", "gostujocaEkipaId",
        "goliDomaci", "goliGostje"
    }

    for match in matches:
# 1 : ali je posamezna tekma pythonov slovar, 2: ali tekma vsebuje ID ali slovar vsebuje kljuc id, 3: ali so vsi kljuci dovoljeni
        if (not isinstance(match, dict)
                or "id" not in match
                or not set(match).issubset(allowed_fields)): # set match pridobi mnozico vseh kljucev slovarja, is subset preveri ali so vsi elementi prve mnozice vsebovani v drugi mnozici

            return jsonify({
                "success": False,
                "error": "Neveljavna struktura tekme."
            }), 400

    if format == "xml":

        xml_data = izvozi_xml(matches)

        return Response(
            xml_data,
            mimetype="application/xml",
            headers={ # brskalniku sporoci da gre za datoteko namenjeno prenosu
                "Content-Disposition":
                    "attachment; filename=tekme.xml"
            }
        )

    elif format == "json":

        json_data = json.dumps(
            matches,
            ensure_ascii=False, # ohrani posebne znake in drugi znaki v imenih ekip
            indent=4 # berljivost json dokumenta
        )

        return Response(
            json_data,
            mimetype="application/json",
            headers={
                "Content-Disposition":
                    "attachment; filename=tekme.json"
            }
        )

    else:

        return jsonify({
            "success": False,
            "error": "Nepodprt format."
        }), 400

# Pridobivanje vremenske napovedi za izbrano tekmo
@app.route("/api/weather")
def weather():

    try:
        # Pridobimo parametre iz URL-ja
        latitude = request.args.get("latitude", type=float)
        longitude = request.args.get("longitude", type=float)
        match_date = request.args.get("date")

        # Preverimo, ali smo prejeli vse potrebne podatke
        if latitude is None or longitude is None or not match_date:
            return jsonify({
                "success": False,
                "error": "Manjkajo ali so neveljavni podatki za vremensko napoved."
            }), 400

        # Preverimo veljavnost koordinat
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return jsonify({
                "success": False,
                "error": "Neveljavne koordinate."
            }), 400

        # Pokličemo funkcijo iz weather_service.py
        weather_data = get_weather(
            latitude,
            longitude,
            match_date
        )

        # Če vremenska napoved še ni na voljo
        if weather_data is None:
            return jsonify({
                "success": True,
                "available": False,
                "message": "Vremenska napoved za izbrano tekmo še ni na voljo."
            })

        # Če smo uspešno pridobili vremenske podatke
        return jsonify({
            "success": True,
            "available": True,
            "weather": weather_data
        })

    except ValueError:
        return jsonify({
            "success": False,
            "error": "Neveljavna oblika podatkov ali datuma."
        }), 400

    except Exception as error:
        print("Napaka pri pridobivanju vremena:", error)

        return jsonify({
            "success": False,
            "error": "Vremenske napovedi ni bilo mogoče pridobiti."
        }), 500

# Izračun poti od začetne lokacije do stadiona
@app.route("/api/route")
def route():

    try:
        # Pridobimo podatke iz URL-ja
        start_location = request.args.get("start")
        latitude = request.args.get("latitude", type=float)
        longitude = request.args.get("longitude", type=float)

        # Preverimo začetno lokacijo
        if not start_location or not start_location.strip():
            return jsonify({
                "success": False,
                "error": "Vnesite začetno lokacijo."
            }), 400

        # Preverimo, ali smo prejeli koordinate stadiona
        if latitude is None or longitude is None:
            return jsonify({
                "success": False,
                "error": "Manjkajo ali so neveljavne koordinate stadiona."
            }), 400

        # Preverimo veljavnost koordinat
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return jsonify({
                "success": False,
                "error": "Neveljavne koordinate stadiona."
            }), 400

        print("\n========== IZRAČUN POTI ==========")

        # Pridobimo koordinate začetne lokacije
        start = geocode_start_location(start_location)

        print("Začetna lokacija uspešno najdena.")

        # Pripravimo slovar s koordinatami stadiona
        stadium = {
            "latitude": latitude,
            "longitude": longitude
        }

        # Izračunamo pot
        route_data = get_route(start, stadium)

        print("Razdalja:", route_data["distance_km"], "km")
        print("Trajanje:", route_data["duration_minutes"], "min")

        # Vrnemo podatke frontendu
        return jsonify({
            "success": True,
            "start_location": start["display_name"],
            "distance_km": route_data["distance_km"],
            "duration_minutes": route_data["duration_minutes"]
        })
    
    except requests.exceptions.Timeout:

        print("Prekoračen čas čakanja na odgovor API-ja.")

        return jsonify({
            "success": False,
            "error": (
                "Izračun poti traja predolgo. "
                "Prosimo, poskusite ponovno."
            )
        }), 504

    except requests.exceptions.RequestException as error:

        print("Napaka pri komunikaciji z API:", error)

        return jsonify({
            "success": False,
            "error": "Pri pridobivanju podatkov o poti je prišlo do napake."
        }), 502

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception as error:

        print("Napaka pri izračunu poti:", error)

        return jsonify({
            "success": False,
            "error": "Poti do stadiona ni bilo mogoče izračunati."
        }), 500

if __name__ == "__main__":
    app.run(debug=True)