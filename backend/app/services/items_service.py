"""Core business logic for managing fridge, freezer, and pantry items."""

from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import sqlite3

from ..database import get_db
from ..schemas import (
    ConsumeItemRequest,
    FreezeItemRequest,
    ItemCreate,
    ItemResponse,
    ItemUpdate,
    LogCookedDishRequest,
    OpenItemRequest,
    UrgencyLevel,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today_str() -> str:
    return date.today().isoformat()


def _parse_date(date_str: str) -> date:
    return date.fromisoformat(date_str)


def _compute_urgency(expiry_str: str) -> Tuple[int, UrgencyLevel]:
    days_left = (_parse_date(expiry_str) - date.today()).days
    if days_left < 0:
        return days_left, "expired"
    if days_left <= 2:
        return days_left, "urgent"
    if days_left <= 4:
        return days_left, "soon"
    return days_left, "fresh"


def _row_to_item(row: sqlite3.Row) -> ItemResponse:
    days_left, urgency = _compute_urgency(row["expiry_date"])
    return ItemResponse(
        id=row["id"],
        name=row["name"],
        name_en=row["name_en"] if "name_en" in row.keys() and row["name_en"] else "",
        category=row["category"],
        store=row["store"],
        storage_zone=row["storage_zone"],
        item_state=row["item_state"],
        portion=row["portion"],
        added_date=row["added_date"],
        opened_date=row["opened_date"],
        expiry_date=row["expiry_date"],
        opened_shelf_days=row["opened_shelf_days"],
        freezer_shelf_days=row["freezer_shelf_days"],
        notes=row["notes"],
        is_consumed=row["is_consumed"],
        days_left=days_left,
        urgency=urgency,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def list_items(
    storage_zone: Optional[str] = None,
    item_state: Optional[str] = None,
    include_consumed: bool = False,
) -> List[ItemResponse]:
    clauses = []
    params: list = []

    if not include_consumed:
        clauses.append("is_consumed = 0")
    if storage_zone and storage_zone != "all":
        clauses.append("storage_zone = ?")
        params.append(storage_zone)
    if item_state and item_state != "all":
        clauses.append("item_state = ?")
        params.append(item_state)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM items {where_sql} ORDER BY expiry_date ASC, id DESC"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_item(row) for row in rows]


def get_item_by_id(item_id: int) -> Optional[ItemResponse]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(row) if row else None


def create_item(payload: ItemCreate) -> ItemResponse:
    now = _utc_now_iso()
    today = _today_str()
    opened_date = today if payload.item_state == "opened" else None

    with get_db() as conn:
        new_id = conn.insert_and_get_id(
            """
            INSERT INTO items (
                name, name_en, category, store, storage_zone, item_state, portion,
                added_date, opened_date, expiry_date, opened_shelf_days,
                freezer_shelf_days, notes, is_consumed, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                payload.name.strip(),
                payload.name_en.strip(),
                payload.category,
                payload.store,
                payload.storage_zone,
                payload.item_state,
                payload.portion,
                today,
                opened_date,
                payload.expiry_date,
                payload.opened_shelf_days,
                payload.freezer_shelf_days,
                payload.notes.strip(),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM items WHERE id = ?", (new_id,)).fetchone()
    return _row_to_item(row)


def update_item(item_id: int, payload: ItemUpdate) -> Optional[ItemResponse]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_item_by_id(item_id)

    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()
    if "name_en" in updates and updates["name_en"] is not None:
        updates["name_en"] = updates["name_en"].strip()
    if "notes" in updates and updates["notes"] is not None:
        updates["notes"] = updates["notes"].strip()

    updates["updated_at"] = _utc_now_iso()
    set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
    values = list(updates.values()) + [item_id]

    with get_db() as conn:
        cursor = conn.execute(f"UPDATE items SET {set_clause} WHERE id = ?", values)
        if cursor.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(row)


def open_item(item_id: int, payload: OpenItemRequest) -> Optional[ItemResponse]:
    """Mark an item as opened / half-used and tighten its expiry date."""
    today = date.today()
    now = _utc_now_iso()

    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None

        existing_expiry = _parse_date(row["expiry_date"])
        if payload.custom_days is not None:
            new_expiry = today + timedelta(days=payload.custom_days)
        else:
            opened_limit = today + timedelta(days=row["opened_shelf_days"])
            # Opening an item should not extend past its printed Use-By date.
            new_expiry = min(existing_expiry, opened_limit)

        conn.execute(
            """
            UPDATE items
            SET item_state = 'opened',
                portion = ?,
                opened_date = ?,
                expiry_date = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                payload.portion,
                today.isoformat(),
                new_expiry.isoformat(),
                now,
                item_id,
            ),
        )
        updated = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(updated)


def freeze_item(item_id: int, payload: FreezeItemRequest) -> Optional[ItemResponse]:
    """Move an item into the freezer and extend its shelf life."""
    today = date.today()
    now = _utc_now_iso()

    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None

        freeze_days = (
            payload.custom_days
            if payload.custom_days is not None
            else row["freezer_shelf_days"]
        )
        new_expiry = today + timedelta(days=freeze_days)

        conn.execute(
            """
            UPDATE items
            SET storage_zone = 'freezer',
                expiry_date = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (new_expiry.isoformat(), now, item_id),
        )
        updated = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(updated)


def consume_item(item_id: int, payload: ConsumeItemRequest) -> Optional[ItemResponse]:
    """Mark an item as eaten (1) or discarded (2)."""
    status_code = 1 if payload.reason == "eaten" else 2
    now = _utc_now_iso()

    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE items SET is_consumed = ?, updated_at = ? WHERE id = ?",
            (status_code, now, item_id),
        )
        if cursor.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(row)


def delete_item(item_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    return cursor.rowcount > 0


def log_cooked_dish(payload: LogCookedDishRequest) -> Dict[str, object]:
    """Atomically record cooking history, optionally add leftover dish, and update ingredients."""
    today = date.today()
    now = _utc_now_iso()
    updated_ids: List[int] = []
    used_names: List[str] = []
    dish_item: Optional[ItemResponse] = None

    with get_db() as conn:
        if payload.save_as_leftover:
            dish_id = conn.insert_and_get_id(
                """
                INSERT INTO items (
                    name, category, store, storage_zone, item_state, portion,
                    added_date, opened_date, expiry_date, opened_shelf_days,
                    freezer_shelf_days, notes, is_consumed, created_at, updated_at
                ) VALUES (?, ?, 'Homemade', ?, 'cooked', ?, ?, NULL, ?, 2, ?, ?, 0, ?, ?)
                """,
                (
                    payload.dish_name.strip(),
                    payload.category,
                    payload.storage_zone,
                    payload.portion,
                    today.isoformat(),
                    payload.expiry_date,
                    payload.freezer_shelf_days,
                    payload.notes.strip(),
                    now,
                    now,
                ),
            )
            dish_row = conn.execute(
                "SELECT * FROM items WHERE id = ?", (dish_id,)
            ).fetchone()
            dish_item = _row_to_item(dish_row)

        for upd in payload.ingredient_updates:
            ing = conn.execute(
                "SELECT * FROM items WHERE id = ? AND is_consumed = 0",
                (upd.item_id,),
            ).fetchone()
            if not ing:
                continue

            used_names.append(ing["name"])
            if upd.action == "finished":
                conn.execute(
                    "UPDATE items SET is_consumed = 1, updated_at = ? WHERE id = ?",
                    (now, upd.item_id),
                )
                updated_ids.append(upd.item_id)
            elif upd.action in ("opened_half", "opened_low"):
                new_portion = "half" if upd.action == "opened_half" else "low"
                existing_expiry = _parse_date(ing["expiry_date"])
                opened_limit = today + timedelta(days=ing["opened_shelf_days"])
                new_expiry = min(existing_expiry, opened_limit)
                conn.execute(
                    """
                    UPDATE items
                    SET item_state = 'opened',
                        portion = ?,
                        opened_date = ?,
                        expiry_date = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        new_portion,
                        today.isoformat(),
                        new_expiry.isoformat(),
                        now,
                        upd.item_id,
                    ),
                )
                updated_ids.append(upd.item_id)

        hist_id = conn.insert_and_get_id(
            """
            INSERT INTO cooking_history (
                dish_name, cooked_date, ingredients_used, notes, had_leftovers, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.dish_name.strip(),
                today.isoformat(),
                ", ".join(used_names),
                payload.notes.strip(),
                1 if payload.save_as_leftover else 0,
                now,
            ),
        )

    return {
        "dish": dish_item,
        "history_id": hist_id,
        "updated_ingredient_ids": updated_ids,
    }
