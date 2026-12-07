# pošiljanje rabbitmq dogodkov
#vzame podatke iz flask aplikacije in jih objavi kot dogodek v rabbitmq
import json # python slovvar pretvorimo v json  sporocilo
import pika # omogoča komunikacijo s rabbitmq

from rabbitmq_config import create_connection, EVENT_QUEUE


def publish_visit_plan(data):
    #ustvari povezavo s rabbitmq in ustvari kanal
    connection = create_connection()
    channel = connection.channel()
    #poskrbi da queue obstaja
    channel.queue_declare(
        queue=EVENT_QUEUE, #football visit events
        durable=True #queue trajen in se ne izgubi samo zaradi ponovnega zagona rabbitmq
    )

    message = {
        "event_type": "visit_plan_created",
        "data": data
    }
    #objavi sporocio v rabbitmq
    channel.basic_publish(
        exchange="",
        routing_key=EVENT_QUEUE, #kam naj gre sporocilo
        body=json.dumps(message), #slovar v json
        properties=pika.BasicProperties(
            delivery_mode=2 #sporocilo označeno kot persistent
        )
    )

    connection.close()

    print("Dogodek je bil poslan v RabbitMQ.")