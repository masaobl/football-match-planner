#app sam ne vsebuje rabbitmq kode za objavljanje dogodka;
#spletni backend
import json
import time

from flask import (
    Flask, #ustvari spletno aplikacijo
    Response,
    jsonify, #vrne JSON odgovor brskalniku
    render_template,# prikaze html
    request #prebere podatke ki jih pošlje index.html
)

from publisher import publish_visit_plan 
from rabbitmq_config import (
    create_connection, 
    NOTIFICATION_QUEUE # predstavlja football_notifications; vanj consumer pošlje sporocilo
)


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")

#browser-> rabbitmq
@app.route("/api/publish-plan", methods=["POST"])
def publish_plan():
    #prebere podatke iz html-ja; json pretvori v python dict
    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "error": "Podatki manjkajo."
        }), 400

    try:
        #app preda podatke publisherju
        publish_visit_plan(data)

        return jsonify({
            "success": True
        }), 202

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

#rabbitmq-> browser; sse enpoint
@app.route("/events")
def events():

    #generator postopoma vrača podatke z yield
    def generate():
        #ustvavri povezavo s rabbitmq
        connection = create_connection()
        #ustvari kanal
        channel = connection.channel()

        #football_notifications
        channel.queue_declare(
            queue=NOTIFICATION_QUEUE,
            durable=True
        )
        #stalno spremlja notification queue
        while True:
            #preveri ali je trenutno kaj v football_notifications
            method, properties, body = channel.basic_get(
                queue=NOTIFICATION_QUEUE,
                auto_ack=True #sporočilo ko se prebere ga avtomatissko označi kot prevzeto
            )

            if body: #body je v bytes -> string
                notification = body.decode("utf-8")
                #flask data pošlje browserju; browser ima eventsoruce.onmessage...
                yield (
                    f"data: {notification}\n\n"
                )

            else: #če rabbitmq nima novega obvestila
                yield ": keep-alive\n\n"
            #po vsakem preverjanju počaka eno sekundo
            time.sleep(1)

    return Response(
        generate(),
        mimetype="text/event-stream"
    )


if __name__ == "__main__":
    app.run(
        debug=True,
        threaded=True, #pomemben zaradi SSE, flask more istočasno držati /events odprt in sprejemati /publish-plan
        use_reloader=False #prepreči flasku da ob spremembah kode sam zažene še en proces
    )