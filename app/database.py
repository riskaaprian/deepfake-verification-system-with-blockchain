import psycopg2
from psycopg2.extras import RealDictCursor

from app.config import get_settings


settings = get_settings()


def get_connection():
    return psycopg2.connect(
        settings.database_url,
        cursor_factory=RealDictCursor
    )


def init_db():
    try:
        conn = get_connection()
        conn.close()
        print("Database connection OK")
    except Exception as e:
        print(f"Database connection failed: {e}")
        raise