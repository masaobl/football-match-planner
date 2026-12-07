#centraliziramo vse podatke za povezavo
import os
from pathlib import Path

import pika
from dotenv import load_dotenv

#poišče mapo kjer se nahaja rabbitmq_config.py
BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "127.0.0.1")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))

RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD")

EVENT_QUEUE = os.getenv(
    "RABBITMQ_EVENT_QUEUE",
    "football_visit_events"
)

NOTIFICATION_QUEUE = os.getenv(
    "RABBITMQ_NOTIFICATION_QUEUE",
    "football_notifications"
)

#ustvarjanje povezave s rabbitmq strežnikom
def create_connection():
    if not RABBITMQ_USER or not RABBITMQ_PASSWORD:
        raise RuntimeError(
            "RabbitMQ uporabniško ime ali geslo manjka v .env datoteki."
        )
#ustvari priajvne podatke za rabbitmq
    credentials = pika.PlainCredentials(
        RABBITMQ_USER,
        RABBITMQ_PASSWORD
    )
#pripravi nastravitve povezave
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=60 #klient in rabbitmq občasno preverjata če je povezava še vedno živa
    )
#dejansko ustvari povezavo in jo vrne
    return pika.BlockingConnection(parameters)