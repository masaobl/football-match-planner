import requests
from datetime import datetime, timezone, timedelta


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather(latitude, longitude, match_date):

    # Pretvorimo datum tekme iz niza v datetime, z nadomestimo s 00.00, ki predstavlja UTC
    match_time = datetime.fromisoformat(
        match_date.replace("Z", "+00:00")
    )

    # Pretvorimo čas tekme v UTC
    match_time = match_time.astimezone(timezone.utc)

    # Trenutni datum v UTC, samo datum, brez ure, minut, sekund
    today = datetime.now(timezone.utc).date()

    # Preverimo, ali je napoved za ta datum že na voljo
    if match_time.date() >= today + timedelta(days=16):
        return None

    # Pripravimo parametre za Open-Meteo
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "temperature_2m,"
            "precipitation_probability,"
            "precipitation,"
            "wind_speed_10m"
        ),
        "timezone": "GMT",
        "forecast_days": 16
    }

    print("\n========== VREMENSKA NAPOVED ==========")
    print("Latitude:", latitude)
    print("Longitude:", longitude)
    print("Datum tekme:", match_time)

    # Pošljemo HTTP zahtevo
    response = requests.get(
        WEATHER_URL,
        params=params,
        timeout=10
    )

    print("HTTP status:", response.status_code)

    response.raise_for_status()

    # Pretvorimo JSON odgovor v Python slovar
    data = response.json()

    # Pridobimo urne vremenske podatke
    hourly = data["hourly"]

    # Zaokrožimo čas tekme na najbližjo polno uro
    #minute - pridobimo minute iz objekta datetime; če stevilo minut vecje ali enako30 casu pristejemo eno uro
    if match_time.minute >= 30:
        match_time = match_time + timedelta(hours=1)

    match_time = match_time.replace(
        minute=0,
        second=0,
        microsecond=0
    )

    # Pretvorimo datum v obliko, ki jo uporablja Open-Meteo
    search_time = match_time.strftime("%Y-%m-%dT%H:%M")

    print("Iskana ura:", search_time)

    # Preverimo, ali obstaja napoved za iskano uro
    if search_time not in hourly["time"]:
        return None

    # Poiščemo indeks ustrezne ure in datuma
    # POIŠČE indeks (položaj ) iskanega datuma in časa v seznamu hourly time ter ga shrani v spremelnjivko index
    index = hourly["time"].index(search_time)

    # Vrnemo vremenske podatke za izbrano uro
    return {
        "time": search_time + "Z",
        "temperature": hourly["temperature_2m"][index],
        "precipitation_probability":
            hourly["precipitation_probability"][index],
        "precipitation": hourly["precipitation"][index],
        "wind_speed": hourly["wind_speed_10m"][index]
    }