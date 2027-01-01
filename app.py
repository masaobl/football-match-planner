from flask import Flask, render_template, jsonify, request, Response
#render_template je foo za prikaz HTML datotek
from services.football_service import (get_last_finished_round,get_matches_with_cache,get_team_with_cache,get_archive_with_cache)
from services.geocoding_service import (geocode_location,get_stadium_with_cache, geocode_start_location,StadiumNotFoundError)
from services.xml_service import pripravi_arhiv, izvozi_xml
from services.weather_service import get_weather
from services.route_service import get_route
from services.database import init_db
from footballNamedPipes.pipe_client import send_visit_data
import requests
import json 
import traceback

app = Flask(__name__)

# Inicializacija podatkovne baze
init_db()

@app.route("/")
def index():
    return render_template("index.html")

# Prikaz strani arhiva
@app.route("/arhiv")
def arhiv():
    return render_template("arhiv.html")


# Pridobivanje prihodnjih tekem izbrane lige
@app.route("/api/matches")
def matches():

    try:

        # Pridobimo oznako lige
        competition = request.args.get("competition", "PL")

        # Preverimo veljavnost lige
        allowed_competitions = [
            "PL", "PD", "BL1", "SA", "FL1", "CL"
        ]

        if competition not in allowed_competitions:
            return jsonify({
                "success": False,
                "error": "Neveljavna liga."
            }), 400

        # Pridobimo tekme, vir in čas posodobitve
        matches_data, source, updated_at = get_matches_with_cache(
            competition
        )

        return jsonify({
            "success": True,
            "matches": matches_data,
            "source": source,
            "updated_at": updated_at
        })

    except requests.RequestException as error:

        print("Napaka pri pridobivanju tekem:", error)

        return jsonify({
            "success": False,
            "error": (
                "Nogometni podatki trenutno niso na voljo. "
                "Poskusite ponovno pozneje."
            )
        }), 502

    except Exception as error:

        print("Napaka:", error)

        return jsonify({
            "success": False,
            "error": "Tekem ni bilo mogoče pridobiti."
        }), 500
    
# Pridobivanje podatkov in koordinat stadiona
@app.route("/api/stadium/<int:team_id>")
def stadium(team_id):

    try:

        print("\n========== ISKANJE STADIONA ==========")
        print("Team ID:", team_id)

        # Pridobimo podatke o ekipi
        team, source, updated_at = get_team_with_cache(team_id)

        print("Ekipa:", team["name"])
        print("Stadion:", team["venue"])

        # Osnovni podatki o stadionu
        result = {
            "success": True, #vrne ekipo
            "team": team["name"],
            "stadium": team["venue"],
            "address": team["address"],

            "source": source, #source za ekipo
            "updated_at": updated_at, #updated za ekipo

            "coordinates_available": False,
            "latitude": None,
            "longitude": None,
            "display_name": None,
            "location_source": None,
            "location_updated_at": None
        }

        # Poskusimo pridobiti še koordinate stadiona
        try:

            location, location_source, location_updated_at = (
                get_stadium_with_cache(team)
            )

            result["coordinates_available"] = True

            result["latitude"] = location["latitude"]
            result["longitude"] = location["longitude"]
            result["display_name"] = location["display_name"]

            result["location_source"] = location_source
            result["location_updated_at"] = location_updated_at

        except (StadiumNotFoundError, requests.RequestException) as error:

            print("Koordinat ni bilo mogoče pridobiti:", error)

            result["message"] = (
                "Koordinat stadiona ni bilo mogoče pridobiti."
            )

        # Vrnemo vse razpoložljive podatke v obliki jsona
        return jsonify(result)

    except requests.exceptions.Timeout:

        print("Prekoračen čas čakanja na podatke o ekipi.")

        return jsonify({
            "success": False,
            "error": (
                "Pridobivanje podatkov traja predolgo. "
                "Poskusite ponovno pozneje."
            )
        }), 504

    except requests.exceptions.RequestException as error:

        print("Napaka pri komunikaciji z API:", error)

        return jsonify({
            "success": False,
            "error": (
                "Podatki o stadionu trenutno niso na voljo. "
                "Poskusite ponovno pozneje."
            )
        }), 502

    except Exception as error:

        print("NAPAKA:", error)
        traceback.print_exc()

        return jsonify({
            "success": False,
            "error": "Podatkov o stadionu ni bilo mogoče pridobiti."
        }), 500
    
# Pridobivanje arhiva zadnjega zaključenega kroga
@app.route("/api/archive")
def archive():

    try:

        # Pridobimo izbrano ligo
        competition = request.args.get("competition", "PL")

        # Preverimo veljavnost lige
        allowed_competitions = [
            "PL", "PD", "BL1", "SA", "FL1"
        ]

        if competition not in allowed_competitions:
            return jsonify({
                "success": False,
                "error": "Neveljavna liga."
            }), 400

        # Pridobimo arhiv iz API-ja ali SQLite
        archive_data, source, updated_at = get_archive_with_cache(
            competition
        )

        # Pridobimo številko kroga in seznam tekem
        round_number = archive_data["round"]
        matches = archive_data["matches"]

        # Obdelava podatkov s pomočjo XML
        archive_matches = pripravi_arhiv(matches)

        # Vrnemo podatke frontendu
        return jsonify({
            "success": True,
            "round": round_number,
            "matches": archive_matches,
            "source": source,
            "updated_at": updated_at
        })

    except requests.RequestException as error:

        print("Napaka pri pridobivanju arhiva:", error)

        return jsonify({
            "success": False,
            "error": (
                "Arhiv tekem trenutno ni na voljo. "
                "Poskusite ponovno pozneje."
            )
        }), 502

    except Exception as error:

        print("Napaka pri obdelavi arhiva:", error)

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

# Priprava podatkov za komunikacijo preko poimenovane cevi
def prepare_pipe_data(visit_plan):

    # Pridobimo posamezne dele načrta obiska
    match = visit_plan["match"]
    stadium = visit_plan["stadium"]
    route = visit_plan["route"]

    # Vremenska napoved ni vedno na voljo
    weather = visit_plan.get("weather") or {}

    # Pripravimo podatke za pipe_server
    pipe_data = {
        "home_team": match["home_team"],
        "away_team": match["away_team"],
        "stadium": stadium["name"],
        "kickoff": match["date"],

        "route_duration_minutes": route["duration_minutes"],

        "weather": {
            "temperature": weather.get("temperature"),
            "precipitation_probability":
                weather.get("precipitation_probability")
        }
    }

    return pipe_data

# Priprava načrta obiska preko poimenovane cevi
@app.route("/api/visit-plan", methods=["POST"])# post ker posredujemo objekt z več vgnezdenih objektov, posredujemo v telesu HTTP zahteve v obliki JSON
def create_visit_plan():

    try:

        # Prejmemo JSON podatke iz frontenda in se pretvori g python podatke
        visit_plan = request.get_json(silent=True)#omogoča, da ob neveljavnem JSON dobimo None in sami pripravimo razumljivo obvestilo uporabniku

        # Preverimo, ali smo prejeli podatke
        if not isinstance(visit_plan, dict) or not visit_plan:
            return jsonify({
                "success": False,
                "error": "Podatki o obisku niso bili posredovani."
            }), 400

        # Preverimo, ali je uporabnik izbral tekmo
        if not visit_plan.get("match"):
            return jsonify({
                "success": False,
                "error": "Najprej izberite nogometno tekmo."
            }), 400

        # Preverimo podatke o stadionu
        if not visit_plan.get("stadium"):
            return jsonify({
                "success": False,
                "error": "Podatki o stadionu niso na voljo."
            }), 400

        # Preverimo, ali je uporabnik izračunal pot
        if not visit_plan.get("route"):
            return jsonify({
                "success": False,
                "error": "Najprej izračunajte pot do stadiona."
            }), 400

        # Pripravimo podatke za poimenovano cev
        pipe_data = prepare_pipe_data(visit_plan)

        # Preverimo trajanje vožnje
        duration = pipe_data["route_duration_minutes"]

        if type(duration) is not int or duration < 0:
            return jsonify({
                "success": False,
                "error": "Neveljavno trajanje vožnje."
            }), 400

        print("\n========== NAČRT OBISKA ==========")
        print("Domača ekipa:", pipe_data["home_team"])
        print("Gostujoča ekipa:", pipe_data["away_team"])
        print("Trajanje vožnje:", duration, "min")

        # Pošljemo podatke strežniškemu procesu - poklice se funkcija iz klienta ,klient se poveze s poimenovano cevjo, python slovar pretvori v json, json kodira v utf-8 bajte, podatke pošlje pipe_serverju
        result = send_visit_data(pipe_data)#pipe server po isti cevi vrne rezultat, klient pretvori odgovor v python slovar, flask vrne json brskalniku

        # Preverimo uspešnost komunikacije
        if not result.get("success"):

            print("Napaka pri komunikaciji:", result.get("error"))

            return jsonify({
                "success": False,
                "error": (
                    "Storitev za načrtovanje obiska trenutno "
                    "ni na voljo. Poskusite ponovno pozneje."
                )
            }), 503

        print("Načrt obiska uspešno pripravljen.")

        # Vrnemo rezultat frontendu
        return jsonify({
            "success": True,
            "data": result["data"]
        })

    except (KeyError, TypeError, AttributeError) as error:

        print("Neveljavni podatki:", error)

        return jsonify({
            "success": False,
            "error": "Podatki za pripravo načrta so nepopolni."
        }), 400

    except Exception as error:

        print("Napaka pri pripravi načrta:", error)

        return jsonify({
            "success": False,
            "error": "Načrta obiska ni bilo mogoče pripraviti."
        }), 500

if __name__ == "__main__":
    app.run(debug=True)