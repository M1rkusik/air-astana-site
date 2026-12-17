import random
import string
from app.database import get_connection
from app import config


def generate_booking_code() -> str:
    chars = string.ascii_uppercase + string.digits
    code = "".join(random.choice(chars) for _ in range(6))
    return "KC-" + code


def calculate_ticket_price(route: str, ticket_class: str) -> int:
    route_upper = (route or "").upper()
    if "LHR" in route_upper or "FRA" in route_upper or "JFK" in route_upper or "NRT" in route_upper:
        base_economy = 185000
    elif "DXB" in route_upper or "IST" in route_upper or "BKK" in route_upper or "HKT" in route_upper:
        base_economy = 115000
    else:
        base_economy = 38000

    if ticket_class.lower() == "business":
        return int(base_economy * 2.5)
    return base_economy


def get_occupied_seats(flight_id: int) -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT tickets.seat_number FROM tickets "
            "WHERE tickets.flight_id = %s AND tickets.status = 'CONFIRMED' "
            "ORDER BY tickets.seat_number ASC;",
            (flight_id,)
        )
        return [row["seat_number"] for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def purchase_ticket(user_id: int, flight_id: int, passenger_name: str, seat_number: str, ticket_class: str) -> dict:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT flights.id, flights.flight_code, flights.aircraft, flights.route, "
            "flights.departure_time, flights.status, flights.passengers "
            "FROM flights WHERE flights.id = %s FOR UPDATE;",
            (flight_id,)
        )
        flight = cursor.fetchone()
        if not flight:
            raise ValueError("Указанный рейс не найден")
        if flight["status"].lower() == "cancelled":
            raise ValueError("Покупка невозможна: рейс отменён")
        if flight["passengers"] >= config.DEFAULT_AIRCRAFT_CAPACITY:
            raise ValueError("На данном рейсе не осталось свободных мест")

        normalized_seat = seat_number.strip().upper()

        cursor.execute(
            "SELECT tickets.id FROM tickets "
            "WHERE tickets.flight_id = %s AND UPPER(tickets.seat_number) = %s "
            "AND tickets.status = 'CONFIRMED';",
            (flight_id, normalized_seat)
        )
        if cursor.fetchone():
            raise ValueError("Место {} уже занято на этом рейсе. Выберите другое место.".format(normalized_seat))

        price_kzt = calculate_ticket_price(flight["route"], ticket_class)
        booking_code = generate_booking_code()

        cursor.execute(
            "INSERT INTO tickets (booking_code, user_id, flight_id, passenger_name, seat_number, ticket_class, price_kzt) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "RETURNING tickets.id, tickets.booking_code, tickets.passenger_name, tickets.seat_number, "
            "tickets.ticket_class, tickets.price_kzt, tickets.status, tickets.purchased_at;",
            (booking_code, user_id, flight_id, passenger_name.strip(), normalized_seat, ticket_class, price_kzt)
        )
        ticket = cursor.fetchone()

        cursor.execute(
            "UPDATE flights SET passengers = flights.passengers + 1 WHERE flights.id = %s;",
            (flight_id,)
        )
        conn.commit()

        receipt = dict(ticket)
        receipt["flight_code"] = flight["flight_code"]
        receipt["aircraft"] = flight["aircraft"]
        receipt["route"] = flight["route"]
        receipt["departure_time"] = flight["departure_time"]
        receipt["flight_status"] = flight["status"]
        return receipt
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def check_ticket_by_code(booking_code: str) -> dict:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT tickets.booking_code, tickets.passenger_name, tickets.seat_number, "
            "tickets.ticket_class, tickets.price_kzt, tickets.status AS ticket_status, tickets.purchased_at, "
            "flights.flight_code, flights.aircraft, flights.route, flights.departure_time, flights.status AS flight_status "
            "FROM tickets "
            "INNER JOIN flights ON tickets.flight_id = flights.id "
            "WHERE UPPER(tickets.booking_code) = UPPER(%s);",
            (booking_code.strip(),)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_tickets_by_user(user_id: int) -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT tickets.booking_code, tickets.passenger_name, tickets.seat_number, "
            "tickets.ticket_class, tickets.price_kzt, tickets.status AS ticket_status, tickets.purchased_at, "
            "flights.flight_code, flights.route, flights.departure_time, flights.status AS flight_status "
            "FROM tickets "
            "INNER JOIN flights ON tickets.flight_id = flights.id "
            "WHERE tickets.user_id = %s "
            "ORDER BY tickets.purchased_at DESC;",
            (user_id,)
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_all_tickets() -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT tickets.id, tickets.booking_code, tickets.passenger_name, tickets.seat_number, "
            "tickets.ticket_class, tickets.price_kzt, tickets.status AS ticket_status, tickets.purchased_at, "
            "users.username, flights.flight_code, flights.route, flights.departure_time, flights.status AS flight_status "
            "FROM tickets "
            "INNER JOIN users ON tickets.user_id = users.id "
            "INNER JOIN flights ON tickets.flight_id = flights.id "
            "ORDER BY tickets.purchased_at DESC;"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()