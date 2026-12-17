import psycopg2
from psycopg2.extras import RealDictCursor
from app.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from app.security import hash_password
def get_connection():
    try:
        conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )
        return conn
    except psycopg2.OperationalError as exc:
        raise RuntimeError("Ошибка подключения к PostgreSQL: " + str(exc))


def init_db():
    conn = None
    cursor = None
    try: 
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS flights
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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                password_hash TEXT NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'passenger',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id SERIAL PRIMARY KEY,
                booking_code VARCHAR(12) UNIQUE NOT NULL,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                flight_id INTEGER REFERENCES flights(id) ON DELETE CASCADE,
                passenger_name VARCHAR(100) NOT NULL,
                seat_number VARCHAR(10) NOT NULL,
                ticket_class VARCHAR(20) NOT NULL,
                price_kzt INTEGER NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'CONFIRMED',
                purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        admin_hash = hash_password("admin123")
        cursor.execute(
            "INSERT INTO users (username, full_name, password_hash, role) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT (username) DO NOTHING;",
            ("admin", "Главный диспетчер OCC", admin_hash, "admin")
        )

        fleet_items = [
            ("Airbus A321LR", "x11", "image/a321lr.jpg", "166 PAX (16 Business / 150 Economy)", "7,400 km", "ALA - LHR (07:35)", "Pratt & Whitney PW1133G"),
            ("Airbus A321neo", "x10", "image/A321neo.jpg", "179 PAX (28 Business / 151 Economy)", "6,400 km", "NQZ - FRA (06:45)", "Pratt & Whitney PW1133G"),
            ("Airbus A320neo", "x11", "image/a320neo.jpg", "148 PAX (16 Business / 132 Economy)", "6,300 km", "NQZ - ALA (01:40)", "Pratt & Whitney PW1127G"),
            ("Airbus A321-200", "x3", "image/A321.jpg", "179 PAX (28 Business / 151 Economy)", "5,950 km", "ALA - IST (05:45)", "IAE V2533-A5"),
            ("Boeing 767-300ER", "x3", "image/B767_3.jpg", "223 PAX (30 Business / 193 Economy)", "11,070 km", "ALA - BKK / HKT (06:50)", "Pratt & Whitney PW4062"),
            ("Boeing 787-9 Dreamliner", "On Order (x3)", "image/b787_9.jpg", "Long-Haul Flagship", "14,010 km", "NQZ / ALA - JFK, NRT", "GEnx-1B")
        ]
        for aircraft in fleet_items:
            cursor.execute(
                "INSERT INTO fleet (model, badge, image_path, pax_capacity, flight_range, key_route, engines) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s);",
                aircraft
            )

        cursor.execute("SELECT COUNT(*) AS cnt FROM flights;")
        if cursor.fetchone()["cnt"] == 0:
            seed_flights = [
                ("KC851", "Airbus A321neo", "2026-12-14 08:30", "NQZ - ALA", "On Time", 162),
                ("KC901", "Boeing 767-300ER", "2026-12-14 11:15", "NQZ - LHR", "Delayed", 175),
                ("KC131", "Airbus A321LR", "2026-12-14 14:40", "ALA - DXB", "On Time", 148),
                ("KC621", "Airbus A320neo", "2026-12-14 17:20", "NQZ - PWQ", "Scheduled", 94)
            ]
            for flight in seed_flights:
                cursor.execute(
                    "INSERT INTO flights (flight_code, aircraft, departure_time, route, status, passengers) "
                    "VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (flight_code) DO NOTHING;",
                    flight
                )

        conn.commit()
    except Exception as exc:
        if conn:
            conn.rollback()
        raise RuntimeError("Ошибка инициализации БД: " + str(exc))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


