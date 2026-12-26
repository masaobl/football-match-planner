from flask import Flask, render_template, jsonify, request
#render_template je foo za prikaz HTML datotek
from services.football_service import (get_upcoming_matches,get_team_details)
from services.geocoding_service import (geocode_location)


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")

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
        team = get_team_details(team_id)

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
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

if __name__ == "__main__":
    app.run(debug=True)