"""Dual-engine database helper: local SQLite by default, PostgreSQL when DATABASE_URL is set."""

from contextlib import contextmanager
import sqlite3
from typing import Any, Iterator, Sequence

from .config import settings


class DBConnection:
    """Thin adapter exposing a uniform execute / insert_and_get_id interface for SQLite and PostgreSQL."""

    def __init__(self, raw_conn: Any, is_postgres: bool) -> None:
        self._conn = raw_conn
        self.is_postgres = is_postgres

    def _adapt_sql(self, sql: str) -> str:
        if not self.is_postgres:
            return sql
        return sql.replace("?", "%s")

    def execute(self, sql: str, params: Sequence[Any] = ()) -> Any:
        adapted = self._adapt_sql(sql)
        return self._conn.execute(adapted, params)

    def insert_and_get_id(self, sql: str, params: Sequence[Any] = ()) -> int:
        if self.is_postgres:
            adapted = self._adapt_sql(sql).rstrip().rstrip(";") + " RETURNING id"
            cur = self._conn.execute(adapted, params)
            row = cur.fetchone()
            return int(row["id"])
        cur = self._conn.execute(sql, params)
        return int(cur.lastrowid)


def _connect_raw() -> Any:
    if settings.is_postgres:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(settings.database_url, row_factory=dict_row)

    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db() -> Iterator[DBConnection]:
    """Yield a wrapped DB connection with automatic commit/rollback."""
    raw = _connect_raw()
    wrapped = DBConnection(raw, is_postgres=settings.is_postgres)
    try:
        yield wrapped
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def _ensure_column(conn: DBConnection, table: str, column: str, col_def: str) -> None:
    """Safely add a column to an existing table on both PostgreSQL and SQLite."""
    if conn.is_postgres:
        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_def}"
        )
        return

    cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
    existing = {row["name"] for row in cols}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def init_db() -> None:
    """Create database tables if they do not exist (SQLite or PostgreSQL)."""
    id_col = (
        "SERIAL PRIMARY KEY"
        if settings.is_postgres
        else "INTEGER PRIMARY KEY AUTOINCREMENT"
    )
    real_col = "DOUBLE PRECISION" if settings.is_postgres else "REAL"

    with get_db() as conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS items (
                id {id_col},
                name TEXT NOT NULL,
                name_en TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL,
                store TEXT NOT NULL DEFAULT 'Tesco',
                storage_zone TEXT NOT NULL DEFAULT 'fridge',
                item_state TEXT NOT NULL DEFAULT 'unopened',
                portion TEXT NOT NULL DEFAULT 'full',
                added_date TEXT NOT NULL,
                opened_date TEXT,
                expiry_date TEXT NOT NULL,
                opened_shelf_days INTEGER NOT NULL DEFAULT 3,
                freezer_shelf_days INTEGER NOT NULL DEFAULT 60,
                notes TEXT NOT NULL DEFAULT '',
                is_consumed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_items_active_expiry
            ON items (is_consumed, expiry_date)
            """
        )
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS cooking_history (
                id {id_col},
                dish_name TEXT NOT NULL,
                cooked_date TEXT NOT NULL,
                ingredients_used TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                had_leftovers INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_cooking_history_date
            ON cooking_history (cooked_date DESC, id DESC)
            """
        )
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS shopping_items (
                id {id_col},
                name TEXT NOT NULL,
                name_en TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'other',
                store TEXT NOT NULL DEFAULT 'Tesco',
                quantity_hint TEXT NOT NULL DEFAULT '',
                storage_zone TEXT NOT NULL DEFAULT 'fridge',
                unopened_days INTEGER NOT NULL DEFAULT 6,
                opened_days INTEGER NOT NULL DEFAULT 3,
                freezer_days INTEGER NOT NULL DEFAULT 60,
                reason TEXT NOT NULL DEFAULT '',
                is_checked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS staple_items (
                id {id_col},
                name TEXT NOT NULL,
                name_en TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'other',
                store TEXT NOT NULL DEFAULT 'Aldi',
                quantity_hint TEXT NOT NULL DEFAULT '',
                storage_zone TEXT NOT NULL DEFAULT 'fridge',
                unopened_days INTEGER NOT NULL DEFAULT 6,
                opened_days INTEGER NOT NULL DEFAULT 3,
                freezer_days INTEGER NOT NULL DEFAULT 60,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS receipts (
                id {id_col},
                store TEXT NOT NULL DEFAULT 'Aldi',
                total_eur {real_col} NOT NULL,
                purchased_date TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_receipts_date
            ON receipts (purchased_date DESC, id DESC)
            """
        )
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS price_entries (
                id {id_col},
                receipt_id INTEGER REFERENCES receipts(id) ON DELETE CASCADE,
                item_name TEXT NOT NULL,
                store TEXT NOT NULL DEFAULT 'Aldi',
                price_eur {real_col} NOT NULL,
                unit_hint TEXT NOT NULL DEFAULT '',
                purchased_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_price_entries_item
            ON price_entries (item_name, purchased_date DESC)
            """
        )

        # Lightweight migrations for existing databases
        _ensure_column(conn, "items", "name_en", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "shopping_items", "name_en", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "staple_items", "name_en", "TEXT NOT NULL DEFAULT ''")
