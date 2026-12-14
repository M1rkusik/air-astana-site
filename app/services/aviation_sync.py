import random
import requests
from app import config
from app.repositories import flight_repo


def sync_kc_flights() -> int:
    if not config.AVIATIONSTACK_KEY or config.AVIATIONSTACK_KEY == "ВАШ_КЛЮЧ_AVIATIONSTACK":
        raise ValueError("API-ключ Aviationstack не настроен в config.py")

    try:
        response = requests.get(
            "http://api.aviationstack.com/v1/flights",
            params={"access_key": config.AVIATIONSTACK_KEY, "airline_iata": "KC", "limit": 15},
            timeout=10
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise RuntimeError("Ошибка запроса к внешнему API Aviationstack: " + str(exc))

    raw_flights = payload.get("data", [])
    status_map = {
        "scheduled": "Scheduled",
        "active": "On Time",
        "landed": "On Time",
        "cancelled": "Cancelled",
        "incident": "Delayed",
        "diverted": "Delayed"
    }

    synced_count = 0
    for item in raw_flights:
        flight_info = item.get("flight") or {}
        dep_info = item.get("departure") or {}
        arr_info = item.get("arrival") or {}
        aircraft_info = item.get("aircraft") or {}

        code = flight_info.get("iata") or flight_info.get("icao")
        if not code:
            continue

        dep_iata = dep_info.get("iata") or "NQZ"
        arr_iata = arr_info.get("iata") or "ALA"
        route = dep_iata + " - " + arr_iata

        raw_time = dep_info.get("scheduled") or "2026-12-11T12:00:00"
        dep_time = raw_time[:10] + " " + raw_time[11:16]

        raw_status = (item.get("flight_status") or "scheduled").lower()
        delay = dep_info.get("delay") or 0
        final_status = "Delayed" if int(delay) > 15 else status_map.get(raw_status, "Scheduled")

        aircraft_name = aircraft_info.get("iata") or "Airbus A321neo"
        pax = random.randint(110, 176)

        flight_repo.upsert_flight(code, aircraft_name, route, dep_time, final_status, pax)
        synced_count += 1

    return synced_count