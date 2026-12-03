"""Business logic for two-layer grocery receipts and optional item price comparisons."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import sqlite3
from typing import Dict, List

from ..database import get_db
from ..schemas import (
    ItemPriceComparison,
    PriceDashboardResponse,
    PriceEntryCreate,
    PriceEntryResponse,
    ReceiptCreate,
    ReceiptResponse,
    StoreSpendSummary,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_entry(row: sqlite3.Row) -> PriceEntryResponse:
    return PriceEntryResponse(
        id=row["id"],
        receipt_id=row["receipt_id"],
        item_name=row["item_name"],
        store=row["store"],
        price_eur=round(float(row["price_eur"]), 2),
        unit_hint=row["unit_hint"],
        purchased_date=row["purchased_date"],
        created_at=row["created_at"],
    )


def create_receipt(payload: ReceiptCreate) -> ReceiptResponse:
    purchased = payload.purchased_date or date.today().isoformat()
    now = _utc_now_iso()
    created_entries: List[PriceEntryResponse] = []

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO receipts (store, total_eur, purchased_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                payload.store.strip() or "Aldi",
                round(float(payload.total_eur), 2),
                purchased,
                payload.notes.strip(),
                now,
            ),
        )
        receipt_id = cursor.lastrowid

        for item in payload.items:
            if not item.item_name.strip():
                continue
            entry_cur = conn.execute(
                """
                INSERT INTO price_entries (
                    receipt_id, item_name, store, price_eur, unit_hint, purchased_date, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    receipt_id,
                    item.item_name.strip(),
                    payload.store.strip() or "Aldi",
                    round(float(item.price_eur), 2),
                    item.unit_hint.strip(),
                    purchased,
                    now,
                ),
            )
            entry_row = conn.execute(
                "SELECT * FROM price_entries WHERE id = ?", (entry_cur.lastrowid,)
            ).fetchone()
            created_entries.append(_row_to_entry(entry_row))

        row = conn.execute(
            "SELECT * FROM receipts WHERE id = ?", (receipt_id,)
        ).fetchone()

    return ReceiptResponse(
        id=row["id"],
        store=row["store"],
        total_eur=round(float(row["total_eur"]), 2),
        purchased_date=row["purchased_date"],
        notes=row["notes"],
        items=created_entries,
        created_at=row["created_at"],
    )


def delete_receipt(receipt_id: int) -> bool:
    with get_db() as conn:
        conn.execute("DELETE FROM price_entries WHERE receipt_id = ?", (receipt_id,))
        cursor = conn.execute("DELETE FROM receipts WHERE id = ?", (receipt_id,))
    return cursor.rowcount > 0


def create_price_entry(payload: PriceEntryCreate) -> PriceEntryResponse:
    purchased = payload.purchased_date or date.today().isoformat()
    now = _utc_now_iso()

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO price_entries (
                receipt_id, item_name, store, price_eur, unit_hint, purchased_date, created_at
            ) VALUES (NULL, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.item_name.strip(),
                payload.store.strip() or "Aldi",
                round(float(payload.price_eur), 2),
                payload.unit_hint.strip(),
                purchased,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM price_entries WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return _row_to_entry(row)


def delete_price_entry(entry_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM price_entries WHERE id = ?", (entry_id,))
    return cursor.rowcount > 0


def get_price_dashboard() -> PriceDashboardResponse:
    today = date.today()
    week_cutoff = (today - timedelta(days=6)).isoformat()
    month_prefix = today.strftime("%Y-%m")

    with get_db() as conn:
        receipt_rows = conn.execute(
            "SELECT * FROM receipts ORDER BY purchased_date DESC, id DESC LIMIT 100"
        ).fetchall()
        entry_rows = conn.execute(
            "SELECT * FROM price_entries ORDER BY purchased_date DESC, id DESC LIMIT 300"
        ).fetchall()

    entries_by_receipt: Dict[int, List[PriceEntryResponse]] = defaultdict(list)
    grouped_entries: Dict[str, List[PriceEntryResponse]] = defaultdict(list)
    display_name_map: Dict[str, str] = {}

    for er in entry_rows:
        entry = _row_to_entry(er)
        if entry.receipt_id is not None:
            entries_by_receipt[entry.receipt_id].append(entry)
        norm_key = entry.item_name.strip().lower()
        if norm_key not in display_name_map:
            display_name_map[norm_key] = entry.item_name.strip()
        grouped_entries[norm_key].append(entry)

    this_week = 0.0
    this_month = 0.0
    all_time = 0.0
    store_totals: Dict[str, float] = defaultdict(float)
    store_counts: Dict[str, int] = defaultdict(int)
    receipts: List[ReceiptResponse] = []

    for rr in receipt_rows:
        amt = float(rr["total_eur"])
        pdate = rr["purchased_date"]
        store = rr["store"]

        all_time += amt
        if pdate >= week_cutoff:
            this_week += amt
        if pdate.startswith(month_prefix):
            this_month += amt
            store_totals[store] += amt
            store_counts[store] += 1

        receipts.append(
            ReceiptResponse(
                id=rr["id"],
                store=store,
                total_eur=round(amt, 2),
                purchased_date=pdate,
                notes=rr["notes"],
                items=entries_by_receipt.get(rr["id"], []),
                created_at=rr["created_at"],
            )
        )

    by_store = [
        StoreSpendSummary(
            store=st,
            total_eur=round(total, 2),
            receipt_count=store_counts[st],
        )
        for st, total in sorted(
            store_totals.items(), key=lambda pair: pair[1], reverse=True
        )
    ]

    comparisons: List[ItemPriceComparison] = []
    for norm_key, entries in grouped_entries.items():
        cheapest = min(entries, key=lambda e: e.price_eur)
        latest = entries[0]
        comparisons.append(
            ItemPriceComparison(
                item_name=display_name_map[norm_key],
                lowest_price_eur=cheapest.price_eur,
                lowest_store=cheapest.store,
                latest_price_eur=latest.price_eur,
                latest_store=latest.store,
                entry_count=len(entries),
                entries=entries[:8],
            )
        )

    comparisons.sort(key=lambda c: (-c.entry_count, c.item_name.lower()))

    return PriceDashboardResponse(
        this_week_eur=round(this_week, 2),
        this_month_eur=round(this_month, 2),
        all_time_eur=round(all_time, 2),
        receipt_count=len(receipts),
        by_store=by_store,
        receipts=receipts,
        comparisons=comparisons,
    )
