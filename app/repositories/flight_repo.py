from app.database import get_connection


def get_filtered_flights(flight_id=None, search=None, status=None, flight_date=None, min_pax=None, max_pax=None, sort_by="time_asc") -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = (
            "SELECT flights.id, flights.flight_code, flights.aircraft, flights.route, "
            "flights.departure_time, flights.status, flights.passengers "
            "FROM flights WHERE 1=1"
        )
        params = []

        if flight_id is not None:
            query += " AND flights.id = %s"
            params.append(flight_id)

        if search:
            pattern = "%" + search.strip().lower() + "%"
            query += (
                " AND (LOWER(flights.flight_code) LIKE %s "
                "OR LOWER(flights.route) LIKE %s "
                "OR LOWER(flights.aircraft) LIKE %s)"
            )
            params.extend([pattern, pattern, pattern])

        if status and status.lower() != "all":
            query += " AND LOWER(flights.status) = %s"
            params.append(status.strip().lower())

        if flight_date:
            query += " AND flights.departure_time LIKE %s"
            params.append(flight_date.strip() + "%")

        if min_pax is not None:
            query += " AND flights.passengers >= %s"
            params.append(min_pax)

        if max_pax is not None:
            query += " AND flights.passengers <= %s"
            params.append(max_pax)

        order_map = {
            "time_asc": "flights.departure_time ASC",
            "time_desc": "flights.departure_time DESC",
            "pax_desc": "flights.passengers DESC",
            "pax_asc": "flights.passengers ASC",
            "code_asc": "flights.flight_code ASC"
        }
        order_clause = order_map.get(sort_by, "flights.departure_time ASC")
        query += " ORDER BY " + order_clause + ";"

        cursor.execute(query, tuple(params))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def upsert_flight(flight_code: str, aircraft: str, route: str, departure_time: str, status: str, passengers: int) -> dict:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO flights (flight_code, aircraft, route, departure_time, status, passengers) "
            "VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (flight_code) DO UPDATE SET "
            "aircraft = EXCLUDED.aircraft, "
            "route = EXCLUDED.route, "
            "departure_time = EXCLUDED.departure_time, "
            "status = EXCLUDED.status, "
            "passengers = EXCLUDED.passengers "
            "RETURNING flights.id, flights.flight_code, flights.aircraft, flights.route, "
            "flights.departure_time, flights.status, flights.passengers;",
            (flight_code.strip().upper(), aircraft, route, departure_time, status, passengers)
        )
        row = cursor.fetchone()
        conn.commit()
        return dict(row)
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def update_flight_status(flight_id: int, new_status: str) -> bool:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE flights SET status = %s WHERE flights.id = %s;",
            (new_status, flight_id)
        )
        updated = cursor.rowcount > 0
        conn.commit()
        return updated
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def delete_flight(flight_id: int) -> bool:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM flights WHERE flights.id = %s;", (flight_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def insert_navigation_log(event_type: str, from_page: str, to_target: str):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO navigation_logs (event_type, from_page, to_target) VALUES (%s, %s, %s);",
            (event_type, from_page, to_target)
        )
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_recent_logs(limit: int = 50) -> list:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT navigation_logs.id, navigation_logs.event_type, navigation_logs.from_page, "
            "navigation_logs.to_target, navigation_logs.created_at "
            "FROM navigation_logs ORDER BY navigation_logs.created_at DESC LIMIT %s;",
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()