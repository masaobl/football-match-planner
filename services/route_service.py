import os #dostop do okoljskih spremenljivk
import requests
from dotenv import load_dotenv # nalaganje podatkov iz .env
from math import ceil # zaokroževanje stevila navzgor


# Naložimo okoljske spremenljivke iz .env
load_dotenv()


# URL za izračun poti z avtomobilom
ROUTE_URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-car/json"


# Izračun poti med začetno lokacijo in stadionom
def get_route(start, stadium):

    # Pridobimo API ključ
    api_key = os.getenv("ORS_API_KEY")

    if not api_key:
        raise RuntimeError(
            "V datoteki .env manjka ORS_API_KEY."
        )

    # Pripravimo glavo HTTP zahteve
    headers = {
        "Authorization": api_key
    }

    # Pripravimo telo HTTP zahteve
    body = {
        "coordinates": [
            [start["longitude"], start["latitude"]],
            [stadium["longitude"], stadium["latitude"]]
        ],
        "units": "m",
        "instructions": False,
        "geometry": False
    }

    # Pošljemo POST zahtevo; ker izbranemu endpointu pošiljamo koordinatein nastavvitve izračuna v telesu http zahteve
    response = requests.post(
        ROUTE_URL,
        headers=headers,
        json=body,
        timeout=30
    )

    # Preverimo, ali je prišlo do HTTP napake
    response.raise_for_status()

    # Pretvorimo JSON odgovor v Python slovar
    data = response.json()

    # Preverimo, ali obstaja pot
    if not data.get("routes"):
        raise ValueError(
            "Poti do stadiona ni bilo mogoče najti."
        )

    # Pridobimo povzetek prve predlagane poti; routes predstavlja seznam poti; 0 izbere prvo predlagano pot; summary vsebuje povzetek poti
    summary = data["routes"][0]["summary"]

    # Vrnemo razdaljo v kilometrih in čas v minutah (openrouteservice vrne razdaljo v metrih in trajanje v sekundah)
    return {
        "distance_km": round(summary["distance"] / 1000, 1),
        "duration_minutes": ceil(summary["duration"] / 60)
    }