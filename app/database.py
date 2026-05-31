from contextlib import contextmanager
from typing import Any, Optional

import psycopg2
import psycopg2.extras

from app.config import get_settings


settings = get_settings()


@contextmanager
def get_connection():
    # conn = psycopg2.connect(settings.database_url)
    conn = psycopg2.connect(settings.resolved_database_url)
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """
    Membuat tabel minimal untuk kebutuhan lab.
    Tidak menggunakan ORM agar sederhana dan mudah dipahami.
    """

    create_table_sql = """
    CREATE TABLE IF NOT EXISTS videos (
        video_id UUID PRIMARY KEY,
        original_filename TEXT NOT NULL,
        stored_filename TEXT NOT NULL,
        content_type TEXT,
        file_path TEXT NOT NULL,

        sha256_hash TEXT NOT NULL,
        cid TEXT UNIQUE,

        detection_status TEXT NOT NULL DEFAULT 'not_started',
        detection_label TEXT,
        detection_confidence NUMERIC(5, 4),
        detection_message TEXT,

        review_status TEXT NOT NULL DEFAULT 'pending',
        review_decision TEXT,
        reviewer_notes TEXT,

        blockchain_status TEXT NOT NULL DEFAULT 'not_submitted',
        blockchain_network TEXT,
        blockchain_tx_signature TEXT,
        blockchain_message TEXT,

        created_at TIMESTAMP NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(create_table_sql)
        conn.commit()


def fetch_one(query: str, params: Optional[tuple[Any, ...]] = None) -> Optional[dict]:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None


def fetch_all(query: str, params: Optional[tuple[Any, ...]] = None) -> list[dict]:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
            return [dict(row) for row in rows]


def execute_one(query: str, params: Optional[tuple[Any, ...]] = None) -> Optional[dict]:
    """
    Dipakai untuk INSERT/UPDATE/DELETE dengan RETURNING.
    """

    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone() if cur.description else None
        conn.commit()

    return dict(row) if row else None