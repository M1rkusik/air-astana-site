from functools import reduce
from app import config


def filter_delayed_flights(flights: list) -> list:
    return list(filter(lambda item: item.get("status", "").lower() == "delayed", flights))


def format_flight_summaries(flights: list) -> list:
    return list(map(
        lambda item: "{} ({}) {} - {}".format(
            item["flight_code"],
            item["aircraft"],
            item["route"],
            item["status"]
        ),
        flights
    ))


def total_passengers(flights: list) -> int:
    return reduce(lambda acc, item: acc + int(item.get("passengers", 0)), flights, 0)


def average_load_factor(flights: list) -> int:
    if not flights:
        return 0
    total_pax = total_passengers(flights)
    max_seats = len(flights) * config.DEFAULT_AIRCRAFT_CAPACITY
    ratio = round((total_pax / max_seats) * 100)
    return min(ratio, 100)