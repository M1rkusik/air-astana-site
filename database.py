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
    conn.commit()
    cursor.close()
    conn.close()


def get_all_flights():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, flight_code, aircraft, route, departure_time, status, passengers FROM flights ORDER BY departure_time, id")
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