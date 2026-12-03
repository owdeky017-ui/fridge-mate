"""Business logic for cooking history tracking and recent-dish deduplication."""

from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
import sqlite3

from ..database import get_db
from ..schemas import CookingHistoryCreate, CookingHistoryResponse


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_history(row: sqlite3.Row) -> CookingHistoryResponse:
    cooked = date.fromisoformat(row["cooked_date"])
    days_ago = max(0, (date.today() - cooked).days)
    return CookingHistoryResponse(
        id=row["id"],
        dish_name=row["dish_name"],
        cooked_date=row["cooked_date"],
        ingredients_used=row["ingredients_used"],
        notes=row["notes"],
        had_leftovers=bool(row["had_leftovers"]),
        days_ago=days_ago,
        created_at=row["created_at"],
    )


def list_history(days: Optional[int] = None) -> List[CookingHistoryResponse]:
    with get_db() as conn:
        if days is not None and days > 0:
            cutoff = (date.today() - timedelta(days=days)).isoformat()
            rows = conn.execute(
                """
                SELECT * FROM cooking_history
                WHERE cooked_date >= ?
                ORDER BY cooked_date DESC, id DESC
                """,
                (cutoff,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM cooking_history ORDER BY cooked_date DESC, id DESC LIMIT 100"
            ).fetchall()
    return [_row_to_history(row) for row in rows]


def get_recent_dish_names(days: int = 7) -> List[str]:
    if days <= 0:
        return []
    entries = list_history(days=days)
    seen = set()
    names: List[str] = []
    for entry in entries:
        key = entry.dish_name.strip().lower()
        if key and key not in seen:
            seen.add(key)
            names.append(entry.dish_name.strip())
    return names


def create_history(payload: CookingHistoryCreate) -> CookingHistoryResponse:
    cooked_date = payload.cooked_date or date.today().isoformat()
    now = _utc_now_iso()

    with get_db() as conn:
        new_id = conn.insert_and_get_id(
            """
            INSERT INTO cooking_history (
                dish_name, cooked_date, ingredients_used, notes, had_leftovers, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.dish_name.strip(),
                cooked_date,
                payload.ingredients_used.strip(),
                payload.notes.strip(),
                1 if payload.had_leftovers else 0,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM cooking_history WHERE id = ?", (new_id,)
        ).fetchone()
    return _row_to_history(row)


def delete_history(entry_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM cooking_history WHERE id = ?", (entry_id,))
    return cursor.rowcount > 0
