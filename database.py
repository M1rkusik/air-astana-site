import psycopg2
from psycopg2.extras import RealDictCursor

DB_HOST = "localhost"
DB_PORT = 5433
DB_NAME = "westwind_flights"
DB_USER = "postgres"
DB_PASSWORD = "12345"


def get_connection():
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS flights")
    cursor.execute(
        """
        CREATE TABLE flights
        (
            id SERIAL PRIMARY KEY,
            flight_code VARCHAR(20) UNIQUE NOT NULL,
            aircraft VARCHAR(100) NOT NULL,
            departure_time VARCHAR(50) NOT NULL,
            route VARCHAR(100) NOT NULL,
            status VARCHAR(50) NOT NULL,
            passengers INTEGER NOT NULL
        )
        """
    )
    cursor.execute("DROP TABLE IF EXISTS fleet")
    cursor.execute(
        """
        CREATE TABLE fleet(
            id SERIAL PRIMARY KEY,
            model VARCHAR(100) NOT NULL,
            badge VARCHAR(50) NOT NULL,
            image_path VARCHAR(255) NOT NULL,
            pax_capacity VARCHAR(120) NOT NULL,
            flight_range VARCHAR(80) NOT NULL,
            key_route VARCHAR(120) NOT NULL,
            engines VARCHAR(120) NOT NULL 
            )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS navigation_logs(
        id SERIAL PRIMARY KEY,
        event_type VARCHAR(50) NOT NULL,
        from_page VARCHAR(120) NOT NULL,
        to_target VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    fleet_items=[
        ("Airbus A321LR", "x11", "image/a321lr.jpg", "166 PAX (16 Business / 150 Economy)", "7,400 km", "ALA - LHR (07:35)", "Pratt & Whitney PW1133G"),
        ("Airbus A321neo", "x10", "image/A321neo.jpg", "179 PAX (28 Business / 151 Economy)", "6,400 km", "NQZ - FRA (06:45)", "Pratt & Whitney PW1133G"),
        ("Airbus A320neo", "x11", "image/a320neo.jpg", "148 PAX (16 Business / 132 Economy)", "6,300 km", "NQZ - ALA (01:40)", "Pratt & Whitney PW1127G"),
        ("Airbus A321-200", "x3", "image/A321.jpg", "179 PAX (28 Business / 151 Economy)", "5,950 km", "ALA - IST (05:45)", "IAE V2533-A5"),
        ("Boeing 767-300ER", "x3", "image/B767_3.jpg", "223 PAX (30 Business / 193 Economy)", "11,070 km", "ALA - BKK / HKT (06:50)", "Pratt & Whitney PW4062"),
        ("Boeing 787-9 Dreamliner", "On Order (x3)", "image/b787_9.jpg", "Long-Haul Flagship", "14,010 km", "NQZ / ALA - JFK, NRT", "GEnx-1B")
    ]
    for aircraft in fleet_items:
        cursor.execute(
            "INSERT INTO fleet (model, badge, image_path, pax_capacity, flight_range, key_route, engines) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            aircraft
        )
    conn.commit()
    cursor.close()
    conn.close()

def get_all_fleet():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, model, badge, image_path, pax_capacity, flight_range, key_route, engines FROM fleet ORDER BY fleet.id ASC"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "model": r["model"],
            "badge": r["badge"],
            "image_path": r["image_path"],
            "pax_capacity": r["pax_capacity"],
            "flight_range": r["flight_range"],
            "key_route": r["key_route"],
            "engines": r["engines"]
        })
    return result

def get_filtered_flights(flight_id=None, search=None, status=None, flight_date=None, min_pax=None, max_pax=None, sort_by="time_asc"):
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT id, flight_code, aircraft, route, departure_time, status, passengers FROM flights WHERE 1=1"
    params = []
    if flight_id is not None:
        query += " AND flights.id = %s"
        params.append(int(flight_id))
    if search:
        query += " AND (LOWER(flights.flight_code) LIKE %s OR LOWER(flights.route) LIKE %s OR LOWER(flights.aircraft) LIKE %s)"
        pattern = "%" + search.strip().lower() + "%"
        params.extend([pattern, pattern, pattern])
    if status:
        query += " AND LOWER(flights.status) = %s"
        params.append(status.strip().lower())
    if flight_date:
        query += " AND flights.departure_time LIKE %s"
        params.append(flight_date.strip( + '%'))
    if min_pax is not None:
        query += " AND flights.passengers >= %s"
        params.append(int(min_pax))
    if max_pax is not None:
        query += " AND flights.passengers <= %s"
        params.append(int(min_pax))  
    order_map = {
        "time_asc": "flights.departure_time ASC, flights.id ASC",
        "time_desc": "flights.departure_time DESC, flights.id DESC",
        "id_asc": "flights.id ASC",
        "id_desc": "flights.id DESC",
        "pax_desc": "flights.passengers DESC",
        "pax_asc": "flights.passengers ASC"
    }
    order_clause = order_map.get(sort_by, "flights.departure_time ASC, flights.id ASC")
    query += " ORDER BY " + order_clause
    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "flight_code": r["flight_code"],
            "aircraft": r["aircraft"],
            "route": r["route"],
            "departure_time": r["departure_time"],
            "status": r["status"],
            "passengers": r["passengers"]
        })
    return result
    


def upsert_flight(flight_code, aircraft, route, departure_time, status, passengers):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO flights (flight_code, aircraft, route, departure_time, status, passengers)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (flight_code) DO UPDATE SET
            aircraft = EXCLUDED.aircraft,
            route = EXCLUDED.route,
            departure_time = EXCLUDED.departure_time,
            status = EXCLUDED.status
        """,
        (flight_code, aircraft, route, departure_time, status, int(passengers))
    )
    conn.commit()
    cursor.close()
    conn.close()

def update_flight_status(flight_id, new_status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE flights SET status = %s WHERE id = %s", (new_status, int(flight_id)))
    conn.commit()
    updated = cursor.rowcount
    cursor.close()
    conn.close()
    return updated > 0


def delete_flight(flight_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM flights WHERE id = %s", (int(flight_id),))
    conn.commit()
    deleted = cursor.rowcount
    cursor.close()
    conn.close()
    return deleted > 0

def clear_flights():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("TRUNCATE TABLE flights RESTART IDENTITY")
    conn.commit()
    cursor.close()
    conn.close()

def insert_navigation_log(event_type, from_page, to_target):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO navigation_logs (event_type, from_page, to_target) VALUES (%s, %s, %s)",
        (event_type, from_page, to_target)    
    )
    conn.commit()
    cursor.close()
    conn.close()

def get_recent_navigation_logs(limit=25):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, event_type, from_page, to_target, TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI:SS') AS logged_at FROM navigation_logs ORDER BY navigation_logs.id DESC LIMIT %s",
        (int(limit),)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [dict(r) for r in rows]