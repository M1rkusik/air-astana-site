import os

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5433"))
DB_NAME = os.getenv("DB_NAME", "westwind_flights")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "12345")

SECRET_KEY = os.getenv("SECRET_KEY", "air_astana_occ_secret_key_2026")
AVIATIONSTACK_KEY = os.getenv("AVIATIONSTACK_KEY", "c289dd3a2180003917e88b500569cf77")
DEFAULT_AIRCRAFT_CAPACITY = 180