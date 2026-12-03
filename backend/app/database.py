"""SQLite connection helper and schema initialization."""

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from .config import settings


def init_db() -> None:
    """Create database tables if they do not exist."""
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(settings.database_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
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
            """
            CREATE TABLE IF NOT EXISTS cooking_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            """
            CREATE TABLE IF NOT EXISTS shopping_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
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
            """
            CREATE TABLE IF NOT EXISTS staple_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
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
            """
            CREATE TABLE IF NOT EXISTS receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                store TEXT NOT NULL DEFAULT 'Aldi',
                total_eur REAL NOT NULL,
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
            """
            CREATE TABLE IF NOT EXISTS price_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_id INTEGER,
                item_name TEXT NOT NULL,
                store TEXT NOT NULL DEFAULT 'Aldi',
                price_eur REAL NOT NULL,
                unit_hint TEXT NOT NULL DEFAULT '',
                purchased_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (receipt_id) REFERENCES receipts(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_price_entries_item
            ON price_entries (item_name, purchased_date DESC)
            """
        )
        conn.commit()


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
