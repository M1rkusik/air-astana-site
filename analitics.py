from functools import reduce


def filter_delayed_flights(flights):
    filtered = filter(lambda item: item["status"].lower() == "delayed", flights)
    return list(filtered)


def format_flight_summaries(flights):
    mapped = map(
        lambda item: item["flight_code"] + " (" + item["aircraft"] + ") " + item["route"] + " - " + item["status"],
        flights
    )
    return list(mapped)


def total_passengers(flights):
    if not flights:
        return 0
    total = reduce(lambda acc, item: acc + int(item["passengers"]), flights, 0)
    return total

def average_load_factor(flights, avg_capacity=180):
    if not flights:
        return 0
    pax = total_passengers(flights)
    percentage = round((pax / (len(flights) * avg_capacity)) * 100)
    return min(percentage, 100)