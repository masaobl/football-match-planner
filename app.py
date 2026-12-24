from flask import Flask, render_template, jsonify, request
#render_template je foo za prikaz HTML datotek
from services.football_service import get_upcoming_matches


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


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


if __name__ == "__main__":
    app.run(debug=True)