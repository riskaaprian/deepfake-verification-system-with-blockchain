"""
Semua setup database: SQLAlchemy ORM + psycopg2 connection pool + query helpers.
"""
from contextlib import contextmanager
from typing import Optional

import psycopg2
import psycopg2.extras
from psycopg2.pool import SimpleConnectionPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import get_settings

settings = get_settings()

# ── SQLAlchemy ────────────────────────────────────────────────────────────────
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── psycopg2 connection pool ──────────────────────────────────────────────────
_pool: Optional[SimpleConnectionPool] = None


def init_pool() -> None:
    global _pool
    if _pool is not None:
        return
    _pool = SimpleConnectionPool(1, 10, settings.DATABASE_URL, connect_timeout=5)


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None


@contextmanager
def get_connection():
    """Context manager untuk mendapatkan koneksi dari pool. Auto-rollback on error."""
    init_pool()
    conn = _pool.getconn()
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)


# ── Query helpers ─────────────────────────────────────────────────────────────
def fetch_one(query: str, params=None) -> Optional[dict]:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None


def fetch_all(query: str, params=None) -> list[dict]:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
            return [dict(row) for row in rows]


def execute_one(query: str, params=None) -> Optional[dict]:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone() if cur.description else None
        conn.commit()
    return dict(row) if row else None
