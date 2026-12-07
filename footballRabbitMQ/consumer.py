#sprejemanje in obdelava rabbitmq dogodkov
import json
import pika #knjižnica za komunikacijo z rabbitmq

from rabbitmq_config import (
    create_connection, #odpre  povezavo s rabbitmq, 
    EVENT_QUEUE, # vrsta kjer comsumer čaka na dogodke (football visit events)
    NOTIFICATION_QUEUE #vrsta kamor consumer po obdelavi pošlje rezultat (football notifications)
)

#callback; rabbitmq jo poklice avtomatsko ko v event queue pride novo sporocilo
#body vsebuje dejansko sporocilo in je v bytes -> python dict
def process_message(channel, method, properties, body):
    event = json.loads(
        body.decode("utf-8")
    )

    data = event["data"]

    home_team = data.get("home_team")
    away_team = data.get("away_team")
    stadium = data.get("stadium")

    warnings = []

    temperature = data.get("temperature")
    precipitation = data.get(
        "precipitation_probability"
    )
    route_duration = data.get(
        "route_duration_minutes"
    )

    if temperature is not None and temperature <= 5:
        warnings.append(
            "Za čas tekme so napovedane nizke temperature."
        )

    if precipitation is not None and precipitation >= 50:
        warnings.append(
            "Za čas tekme je večja verjetnost padavin."
        )

    if route_duration is not None and route_duration >= 360:
        warnings.append(
            "Pot do stadiona je daljša od šestih ur."
        )

    notification = {
        "message": (
            f"Načrt obiska za tekmo "
            f"{home_team} - {away_team} "
            f"na stadionu {stadium} je pripravljen."
        ),
        "recommended_departure":
            data.get("recommended_departure"),
        "warnings": warnings
    }
    #consumer pošlje novo obvestilo v football notifications
    channel.basic_publish(
        exchange="", #privzeti rabbitmq exchange
        routing_key=NOTIFICATION_QUEUE, # v katero vrsto gre sporocilo
        body=json.dumps(notification), # dict -> json
        properties=pika.BasicProperties(
            delivery_mode=2 # sporocilo označeno kot persistent
        )
    )
    #ack - sporocilo je bilo uspešno obdelano; vhodni dogodek se lahko odstrani iz football_visit_events
    channel.basic_ack(
        delivery_tag=method.delivery_tag
    )

    print("Dogodek obdelan.")
    print(notification)


def main():
    #odprtje povezave in kanala
    connection = create_connection()
    channel = connection.channel()
    #deklariranje obeh vrst
    channel.queue_declare(
        queue=EVENT_QUEUE,
        durable=True
    )

    channel.queue_declare(
        queue=NOTIFICATION_QUEUE,
        durable=True
    )
    #consumer naj ne dobi novega nepotrjenega sporocila dokler prejšnjega ni obdelal
    channel.basic_qos(
        prefetch_count=1
    )
    # poslušaj football_visit_events in za vsako novo sporocilo poklici process message
    channel.basic_consume(
        queue=EVENT_QUEUE,
        on_message_callback=process_message
    )

    print("Consumer čaka na dogodke ...")

    try:
        #consumer čaka
        channel.start_consuming()

    except KeyboardInterrupt:
        print("Consumer se ustavlja.")

    finally:
        #zapre povezavo z rabbitmq
        connection.close()


if __name__ == "__main__":
    main()