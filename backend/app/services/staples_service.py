"""Business logic for frequent staple groceries (one-click rebuy)."""

from datetime import datetime, timezone
import sqlite3
from typing import List, Optional

from ..database import get_db
from ..schemas import (
    ShoppingItemResponse,
    StapleItemCreate,
    StapleItemResponse,
    StaplesToShoppingResponse,
)
from .shopping_service import _row_to_shopping


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_staple(row: sqlite3.Row) -> StapleItemResponse:
    return StapleItemResponse(
        id=row["id"],
        name=row["name"],
        name_en=row["name_en"] if "name_en" in row.keys() and row["name_en"] else "",
        category=row["category"],
        store=row["store"],
        quantity_hint=row["quantity_hint"],
        storage_zone=row["storage_zone"],
        unopened_days=row["unopened_days"],
        opened_days=row["opened_days"],
        freezer_days=row["freezer_days"],
        created_at=row["created_at"],
    )


def list_staples() -> List[StapleItemResponse]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM staple_items ORDER BY store ASC, id DESC"
        ).fetchall()
    return [_row_to_staple(r) for r in rows]


def create_staple(payload: StapleItemCreate) -> StapleItemResponse:
    now = _utc_now_iso()
    with get_db() as conn:
        new_id = conn.insert_and_get_id(
            """
            INSERT INTO staple_items (
                name, name_en, category, store, quantity_hint, storage_zone,
                unopened_days, opened_days, freezer_days, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name.strip(),
                payload.name_en.strip(),
                payload.category,
                payload.store,
                payload.quantity_hint.strip(),
                payload.storage_zone,
                payload.unopened_days,
                payload.opened_days,
                payload.freezer_days,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM staple_items WHERE id = ?", (new_id,)
        ).fetchone()
    return _row_to_staple(row)


def delete_staple(staple_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM staple_items WHERE id = ?", (staple_id,))
    return cursor.rowcount > 0


def add_staples_to_shopping(
    staple_ids: Optional[List[int]] = None,
) -> StaplesToShoppingResponse:
    """Copy selected (or all) frequent staples into the shopping list, skipping duplicates."""
    now = _utc_now_iso()
    added_count = 0
    skipped_count = 0

    with get_db() as conn:
        if staple_ids:
            placeholders = ",".join("?" for _ in staple_ids)
            staples = conn.execute(
                f"SELECT * FROM staple_items WHERE id IN ({placeholders}) ORDER BY id ASC",
                staple_ids,
            ).fetchall()
        else:
            staples = conn.execute(
                "SELECT * FROM staple_items ORDER BY id ASC"
            ).fetchall()

        existing_rows = conn.execute(
            "SELECT LOWER(TRIM(name)) AS norm_name FROM shopping_items"
        ).fetchall()
        existing_names = {r["norm_name"] for r in existing_rows}

        for st in staples:
            norm = st["name"].strip().lower()
            if norm in existing_names:
                skipped_count += 1
                continue

            conn.execute(
                """
                INSERT INTO shopping_items (
                    name, name_en, category, store, quantity_hint, storage_zone,
                    unopened_days, opened_days, freezer_days, reason, is_checked, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Frequent staple', 0, ?)
                """,
                (
                    st["name"],
                    st["name_en"] if "name_en" in st.keys() and st["name_en"] else "",
                    st["category"],
                    st["store"],
                    st["quantity_hint"],
                    st["storage_zone"],
                    st["unopened_days"],
                    st["opened_days"],
                    st["freezer_days"],
                    now,
                ),
            )
            existing_names.add(norm)
            added_count += 1

        rows = conn.execute(
            "SELECT * FROM shopping_items ORDER BY is_checked ASC, id DESC"
        ).fetchall()

    return StaplesToShoppingResponse(
        added_count=added_count,
        skipped_count=skipped_count,
        shopping_items=[_row_to_shopping(r) for r in rows],
    )
