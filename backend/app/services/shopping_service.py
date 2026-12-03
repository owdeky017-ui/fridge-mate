"""Grocery planning (AI + shelf-life-aware local fallback) and shopping list management."""

from datetime import date, datetime, timedelta, timezone
import sqlite3
from typing import Dict, List, Optional

from ..config import settings
from ..database import get_db
from ..schemas import (
    ImportCheckedResponse,
    ItemResponse,
    PlannedMealDay,
    ShoppingItemCreate,
    ShoppingItemResponse,
    ShoppingItemUpdate,
    ShoppingPlanRequest,
    ShoppingPlanResponse,
)
from .ai_client import call_ai_json
from .items_service import _row_to_item


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_shopping(row: sqlite3.Row) -> ShoppingItemResponse:
    return ShoppingItemResponse(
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
        reason=row["reason"],
        is_checked=bool(row["is_checked"]),
        created_at=row["created_at"],
    )


def list_shopping_items() -> List[ShoppingItemResponse]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM shopping_items ORDER BY is_checked ASC, id DESC"
        ).fetchall()
    return [_row_to_shopping(r) for r in rows]


def add_shopping_item(payload: ShoppingItemCreate) -> ShoppingItemResponse:
    now = _utc_now_iso()
    with get_db() as conn:
        new_id = conn.insert_and_get_id(
            """
            INSERT INTO shopping_items (
                name, name_en, category, store, quantity_hint, storage_zone,
                unopened_days, opened_days, freezer_days, reason, is_checked, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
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
                payload.reason.strip(),
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM shopping_items WHERE id = ?", (new_id,)
        ).fetchone()
    return _row_to_shopping(row)


def bulk_add_shopping_items(
    items: List[ShoppingItemCreate], replace_existing: bool = False
) -> List[ShoppingItemResponse]:
    now = _utc_now_iso()
    with get_db() as conn:
        if replace_existing:
            conn.execute("DELETE FROM shopping_items")

        for item in items:
            conn.execute(
                """
                INSERT INTO shopping_items (
                    name, name_en, category, store, quantity_hint, storage_zone,
                    unopened_days, opened_days, freezer_days, reason, is_checked, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    item.name.strip(),
                    item.name_en.strip(),
                    item.category,
                    item.store,
                    item.quantity_hint.strip(),
                    item.storage_zone,
                    item.unopened_days,
                    item.opened_days,
                    item.freezer_days,
                    item.reason.strip(),
                    now,
                ),
            )
        rows = conn.execute(
            "SELECT * FROM shopping_items ORDER BY is_checked ASC, id DESC"
        ).fetchall()
    return [_row_to_shopping(r) for r in rows]


def update_shopping_item(
    item_id: int, payload: ShoppingItemUpdate
) -> Optional[ShoppingItemResponse]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM shopping_items WHERE id = ?", (item_id,)
            ).fetchone()
        return _row_to_shopping(row) if row else None

    if "is_checked" in updates:
        updates["is_checked"] = 1 if updates["is_checked"] else 0
    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()
    if "name_en" in updates and updates["name_en"] is not None:
        updates["name_en"] = updates["name_en"].strip()
    if "quantity_hint" in updates and updates["quantity_hint"] is not None:
        updates["quantity_hint"] = updates["quantity_hint"].strip()

    set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
    values = list(updates.values()) + [item_id]

    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE shopping_items SET {set_clause} WHERE id = ?", values
        )
        if cursor.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT * FROM shopping_items WHERE id = ?", (item_id,)
        ).fetchone()
    return _row_to_shopping(row)


def delete_shopping_item(item_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM shopping_items WHERE id = ?", (item_id,))
    return cursor.rowcount > 0


def clear_shopping_items(checked_only: bool = False) -> int:
    with get_db() as conn:
        if checked_only:
            cursor = conn.execute("DELETE FROM shopping_items WHERE is_checked = 1")
        else:
            cursor = conn.execute("DELETE FROM shopping_items")
    return cursor.rowcount


def import_checked_to_kitchen() -> ImportCheckedResponse:
    """Move all checked shopping list items into kitchen inventory as unopened packs."""
    today = date.today()
    now = _utc_now_iso()
    imported: List[ItemResponse] = []

    with get_db() as conn:
        checked_rows = conn.execute(
            "SELECT * FROM shopping_items WHERE is_checked = 1 ORDER BY id ASC"
        ).fetchall()

        for row in checked_rows:
            expiry = (today + timedelta(days=row["unopened_days"])).isoformat()
            note = row["quantity_hint"] or row["reason"]
            new_item_id = conn.insert_and_get_id(
                """
                INSERT INTO items (
                    name, name_en, category, store, storage_zone, item_state, portion,
                    added_date, opened_date, expiry_date, opened_shelf_days,
                    freezer_shelf_days, notes, is_consumed, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'unopened', 'full', ?, NULL, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    row["name"],
                    row["name_en"] if "name_en" in row.keys() and row["name_en"] else "",
                    row["category"],
                    row["store"],
                    row["storage_zone"],
                    today.isoformat(),
                    expiry,
                    row["opened_days"],
                    row["freezer_days"],
                    note,
                    now,
                    now,
                ),
            )
            new_row = conn.execute(
                "SELECT * FROM items WHERE id = ?", (new_item_id,)
            ).fetchone()
            imported.append(_row_to_item(new_row))
            conn.execute("DELETE FROM shopping_items WHERE id = ?", (row["id"],))

    return ImportCheckedResponse(imported_count=len(imported), imported_items=imported)


# --- Shelf-life-aware local grocery templates for Ireland (Lidl / Tesco / Dunnes) ---

LOCAL_PLAN_BLOCKS: List[Dict[str, object]] = [
    {
        "tier": "early",  # Eat on Day 1-2 (shorter shelf life)
        "keywords": ["salmon", "三文鱼", "spinach", "菠菜"],
        "en": {
            "dish": "Pan-Seared Salmon & Garlic Spinach",
            "shelf_note": "Eat on Day 1-2 while fish and leafy greens are freshest.",
        },
        "zh": {
            "dish": "香煎三文鱼配蒜蓉菠菜",
            "shelf_note": "第 1–2 天先吃，趁鱼排和嫩叶菜最新鲜不浪费。",
        },
        "items": [
            {
                "name_en": "Salmon Fillets (2-pack)",
                "name_zh": "三文鱼排（2 片装）",
                "category": "seafood",
                "store": "Lidl",
                "quantity_hint_en": "1 pack (~250g)",
                "quantity_hint_zh": "1 盒（约 250g）",
                "storage_zone": "fridge",
                "unopened_days": 5,
                "opened_days": 1,
                "freezer_days": 60,
                "reason_en": "Day 1-2 dinner protein",
                "reason_zh": "第 1–2 天主菜蛋白",
                "match_keys": ["salmon", "三文鱼"],
            },
            {
                "name_en": "Baby Spinach Bag",
                "name_zh": "袋装嫩菠菜",
                "category": "produce",
                "store": "Lidl",
                "quantity_hint_en": "1 bag (200g)",
                "quantity_hint_zh": "1 袋（200g）",
                "storage_zone": "fridge",
                "unopened_days": 5,
                "opened_days": 2,
                "freezer_days": 30,
                "reason_en": "Quick greens for Day 1-2",
                "reason_zh": "前两天快手绿叶菜",
                "match_keys": ["spinach", "菠菜", "salad", "沙拉"],
            },
        ],
    },
    {
        "tier": "early",
        "keywords": ["tomato", "番茄", "egg", "鸡蛋", "mushroom", "蘑菇"],
        "en": {
            "dish": "Tomato Egg Stir-Fry & Garlic Mushrooms",
            "shelf_note": "Mushrooms keep best within Day 1-3.",
        },
        "zh": {
            "dish": "番茄炒蛋 + 蒜香炒口蘑",
            "shelf_note": "蘑菇前 3 天内炒完口感最好。",
        },
        "items": [
            {
                "name_en": "Tomatoes (6-pack)",
                "name_zh": "番茄（6 个装）",
                "category": "produce",
                "store": "Tesco",
                "quantity_hint_en": "1 pack",
                "quantity_hint_zh": "1 盒",
                "storage_zone": "fridge",
                "unopened_days": 7,
                "opened_days": 2,
                "freezer_days": 60,
                "reason_en": "Fast stir-fry or soup",
                "reason_zh": "番茄炒蛋或煮汤",
                "match_keys": ["tomato", "番茄", "西红柿"],
            },
            {
                "name_en": "Mushrooms Punnet",
                "name_zh": "口蘑 / 蘑菇盒装",
                "category": "produce",
                "store": "Tesco",
                "quantity_hint_en": "1 punnet (250g)",
                "quantity_hint_zh": "1 盒（250g）",
                "storage_zone": "fridge",
                "unopened_days": 5,
                "opened_days": 2,
                "freezer_days": 60,
                "reason_en": "Use within first 3 days",
                "reason_zh": "前 3 天消耗",
                "match_keys": ["mushroom", "蘑菇", "口蘑"],
            },
            {
                "name_en": "Eggs (6-pack)",
                "name_zh": "鸡蛋（6 枚装）",
                "category": "dairy",
                "store": "Lidl",
                "quantity_hint_en": "6 pack",
                "quantity_hint_zh": "6 枚装",
                "storage_zone": "fridge",
                "unopened_days": 21,
                "opened_days": 14,
                "freezer_days": 30,
                "reason_en": "Versatile backup protein",
                "reason_zh": "万能快手蛋白",
                "match_keys": ["egg", "蛋"],
            },
        ],
    },
    {
        "tier": "mid",  # Day 3-4 (medium shelf life)
        "keywords": ["chicken", "鸡", "broccoli", "西兰花"],
        "en": {
            "dish": "Garlic Chicken & Broccoli Stir-Fry",
            "shelf_note": "Sealed chicken & whole broccoli easily hold to Day 3-4.",
        },
        "zh": {
            "dish": "蒜香鸡胸肉炒西兰花",
            "shelf_note": "密封鸡胸肉和整颗西兰花撑到第 3–4 天很稳。",
        },
        "items": [
            {
                "name_en": "Chicken Breast Fillets",
                "name_zh": "鸡胸肉",
                "category": "meat",
                "store": "Lidl",
                "quantity_hint_en": "1 pack (~400g)",
                "quantity_hint_zh": "1 盒（约 400g，吃一半冻一半）",
                "storage_zone": "fridge",
                "unopened_days": 6,
                "opened_days": 2,
                "freezer_days": 90,
                "reason_en": "Mid-week stir-fry / pasta",
                "reason_zh": "周中主菜蛋白",
                "match_keys": ["chicken", "鸡"],
            },
            {
                "name_en": "Broccoli",
                "name_zh": "西兰花",
                "category": "produce",
                "store": "Tesco",
                "quantity_hint_en": "1 head",
                "quantity_hint_zh": "1 颗",
                "storage_zone": "fridge",
                "unopened_days": 7,
                "opened_days": 3,
                "freezer_days": 60,
                "reason_en": "Holds well 6-7 days in fridge",
                "reason_zh": "耐放 6–7 天的绿菜",
                "match_keys": ["broccoli", "西兰花"],
            },
        ],
    },
    {
        "tier": "late",  # Day 4-7 (long shelf life / meal-prep friendly)
        "keywords": ["beef", "牛", "potato", "土豆", "onion", "洋葱", "curry", "咖喱"],
        "en": {
            "dish": "One-Pot Beef / Chicken Potato Curry (2 meals)",
            "shelf_note": "Potatoes, onions & curry paste last 1-2+ weeks; ideal for Day 4-6.",
        },
        "zh": {
            "dish": "一锅咖喱牛肉土豆（可吃两顿）",
            "shelf_note": "土豆洋葱常温放两周都不坏，牛肉密封或先冻，第 4–6 天做最省心。",
        },
        "items": [
            {
                "name_en": "Beef Mince / Diced Beef",
                "name_zh": "牛肉馅 / 炖牛肉块",
                "category": "meat",
                "store": "Dunnes",
                "quantity_hint_en": "1 pack (400g)",
                "quantity_hint_zh": "1 盒（400g）",
                "storage_zone": "fridge",
                "unopened_days": 6,
                "opened_days": 2,
                "freezer_days": 90,
                "reason_en": "Day 4-5 curry or stir-fry",
                "reason_zh": "后半周炖咖喱或炒菜",
                "match_keys": ["beef", "牛"],
            },
            {
                "name_en": "Potatoes & Onions",
                "name_zh": "土豆 + 洋葱",
                "category": "pantry",
                "store": "Lidl",
                "quantity_hint_en": "Small bag each",
                "quantity_hint_zh": "各一小袋",
                "storage_zone": "pantry",
                "unopened_days": 14,
                "opened_days": 4,
                "freezer_days": 60,
                "reason_en": "Long-keeping pantry base",
                "reason_zh": "耐放根茎菜，不怕坏",
                "match_keys": ["potato", "土豆", "onion", "洋葱"],
            },
        ],
    },
    {
        "tier": "late",
        "keywords": ["tofu", "豆腐", "noodle", "面", "sauce", "酱"],
        "en": {
            "dish": "Tofu & Veg Noodle Bowl",
            "shelf_note": "Vacuum tofu lasts 2-4 weeks unopened — great late-week safety meal.",
        },
        "zh": {
            "dish": "快手鲜菇豆腐汤面 / 焖豆腐",
            "shelf_note": "真空豆腐未开封能放 3 周，放一周最后两天兜底完全不怕坏。",
        },
        "items": [
            {
                "name_en": "Vacuum-Sealed Tofu",
                "name_zh": "真空盒装豆腐",
                "category": "produce",
                "store": "Asian Market",
                "quantity_hint_en": "1 block",
                "quantity_hint_zh": "1 盒",
                "storage_zone": "fridge",
                "unopened_days": 21,
                "opened_days": 2,
                "freezer_days": 60,
                "reason_en": "Long fridge life backup meal",
                "reason_zh": "后半周耐放兜底蛋白",
                "match_keys": ["tofu", "豆腐"],
            },
            {
                "name_en": "Fresh Milk (1L)",
                "name_zh": "鲜牛奶 1L",
                "category": "dairy",
                "store": "Lidl",
                "quantity_hint_en": "1L carton",
                "quantity_hint_zh": "1L 装（小瓶不易过期）",
                "storage_zone": "fridge",
                "unopened_days": 9,
                "opened_days": 4,
                "freezer_days": 30,
                "reason_en": "Daily breakfast / coffee",
                "reason_zh": "日常早餐/咖啡",
                "match_keys": ["milk", "奶"],
            },
        ],
    },
]


def _build_plan_copy_prompt(
    payload: ShoppingPlanRequest,
    active_items: List[ItemResponse],
    recent_dishes: List[str],
) -> str:
    fridge_lines = [
        f"- {i.name} ({i.item_state}, {i.portion}, {i.days_left}d left)"
        for i in active_items[:15]
    ]
    fridge_str = "\n".join(fridge_lines) if fridge_lines else "- (fridge is empty)"
    recent_str = ", ".join(recent_dishes) if recent_dishes else "(none)"

    store_text = (
        "Aldi / Lidl / Tesco / Dunnes"
        if payload.preferred_store.strip().lower() in ("any", "")
        else payload.preferred_store.strip()
    )

    if payload.language == "zh":
        pref = f"\n额外偏好：{payload.preference.strip()}" if payload.preference.strip() else ""
        return (
            f"我人在爱尔兰，这趟准备去 {store_text} 买 {payload.days} 天的菜。\n"
            f"目前冰箱里还有：\n{fridge_str}\n"
            f"最近一周已经做过（不想重样）：{recent_str}{pref}\n"
            "请按爱尔兰超市食材耐放程度帮我排一份买菜计划（前两天吃易坏生鲜，后几天吃耐放菜），"
            "列出只需新买的食材清单（冰箱已有的不要重复买）和建议分量。"
        )

    pref = f"\nExtra preference: {payload.preference.strip()}" if payload.preference.strip() else ""
    return (
        f"I live in Ireland and am shopping at {store_text}. Plan a {payload.days}-day grocery shop.\n"
        f"Currently in my kitchen:\n{fridge_str}\n"
        f"Dishes I already cooked in the last 7 days (avoid repeating): {recent_str}{pref}\n"
        "Pace meals by shelf life (perishable greens/fish on Day 1-2, longer-keeping veg/meat later) "
        "and list only the new items I need to buy with practical pack sizes."
    )


async def _call_ai_shopping_plan(
    payload: ShoppingPlanRequest,
    active_items: List[ItemResponse],
    recent_dishes: List[str],
) -> tuple[List[PlannedMealDay], List[ShoppingItemCreate], str]:
    lang_instruction = (
        "Respond strictly in Simplified Chinese (简体中文)."
        if payload.language == "zh"
        else "Respond strictly in concise English."
    )
    user_prompt = _build_plan_copy_prompt(payload, active_items, recent_dishes)
    system_prompt = (
        "You are a practical grocery planner for a student living in Ireland (Aldi, Lidl, Tesco, Dunnes). "
        f"{lang_instruction} "
        "Avoid duplicating items already well-stocked in the user's fridge and avoid repeating recent dishes. "
        "For EVERY item in recommended_items, ALSO provide 'name_en' as the exact English name printed on Irish/UK supermarket packaging (e.g. 'Chicken Breast Fillets', 'Baby Spinach', 'Spring Onions'). "
        "Return ONLY valid JSON with this exact shape: "
        '{"meal_outline": [{"day_range": "Day 1-2", "dish": "...", "shelf_note": "..."}], '
        '"recommended_items": [{"name": "...", "name_en": "...", "category": "meat|seafood|dairy|produce|pantry|other", '
        '"store": "Aldi|Lidl|Tesco|Dunnes|Asian Market", "quantity_hint": "1 pack", '
        '"storage_zone": "fridge|freezer|pantry", "unopened_days": 6, "opened_days": 2, '
        '"freezer_days": 60, "reason": "..."}]}.'
    )

    parsed, used_model = await call_ai_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.6,
        timeout=45.0,
    )

    outline = [
        PlannedMealDay(
            day_range=str(m.get("day_range", "Day 1-2")),
            dish=str(m.get("dish", "")),
            shelf_note=str(m.get("shelf_note", "")),
        )
        for m in parsed.get("meal_outline", [])
        if m.get("dish")
    ]
    rec_items = []
    for raw in parsed.get("recommended_items", []):
        zone = raw.get("storage_zone", "fridge")
        if zone not in ("fridge", "freezer", "pantry"):
            zone = "fridge"
        rec_items.append(
            ShoppingItemCreate(
                name=str(raw.get("name", "Grocery Item")),
                name_en=str(raw.get("name_en", "")).strip()[:120],
                category=str(raw.get("category", "other")),
                store=str(raw.get("store", "Aldi")),
                quantity_hint=str(raw.get("quantity_hint", "")),
                storage_zone=zone,
                unopened_days=max(1, min(365, int(raw.get("unopened_days", 6)))),
                opened_days=max(1, min(365, int(raw.get("opened_days", 3)))),
                freezer_days=max(7, min(365, int(raw.get("freezer_days", 60)))),
                reason=str(raw.get("reason", "")),
            )
        )
    if not outline or not rec_items:
        raise ValueError("AI returned an incomplete shopping plan.")
    return outline, rec_items, used_model


def _find_logged_lowest_prices() -> Dict[str, tuple[float, str]]:
    """Read the user's own logged price_entries to surface real historical lowest prices."""
    lowest: Dict[str, tuple[float, str]] = {}
    try:
        with get_db() as conn:
            rows = conn.execute(
                "SELECT item_name, price_eur, store FROM price_entries"
            ).fetchall()
        for r in rows:
            key = str(r["item_name"]).strip().lower()
            price = round(float(r["price_eur"]), 2)
            store = str(r["store"])
            if key and (key not in lowest or price < lowest[key][0]):
                lowest[key] = (price, store)
    except Exception:
        pass
    return lowest


def _annotate_with_logged_price(
    items: List[ShoppingItemCreate], is_zh: bool
) -> List[ShoppingItemCreate]:
    logged = _find_logged_lowest_prices()
    if not logged:
        return items

    for item in items:
        item_low = item.name.strip().lower()
        match = None
        for logged_name, info in logged.items():
            if logged_name in item_low or item_low in logged_name:
                if match is None or info[0] < match[0]:
                    match = info
        if match:
            hint = (
                f"你记过最低 €{match[0]:.2f} @ {match[1]}"
                if is_zh
                else f"Your lowest logged: €{match[0]:.2f} @ {match[1]}"
            )
            item.reason = f"{item.reason} · {hint}" if item.reason else hint
    return items


def _local_shopping_plan(
    payload: ShoppingPlanRequest,
    active_items: List[ItemResponse],
    recent_dishes: List[str],
) -> tuple[List[PlannedMealDay], List[ShoppingItemCreate], List[str]]:
    # Pick how many meal blocks to plan based on days (2-3d -> 2 blocks, 4-5d -> 3 blocks, 6+d -> 4 blocks)
    target_blocks = 2 if payload.days <= 3 else (3 if payload.days <= 5 else 4)
    recent_lower = " ".join(recent_dishes).lower()

    def block_penalty(block: Dict[str, object]) -> int:
        kws = [k.lower() for k in block["keywords"]]  # type: ignore[index]
        return 1 if any(k in recent_lower for k in kws) else 0

    ordered_blocks = sorted(LOCAL_PLAN_BLOCKS, key=block_penalty)
    chosen_blocks = ordered_blocks[:target_blocks]
    # Re-sort chosen blocks by shelf-life tier: early -> mid -> late
    tier_order = {"early": 0, "mid": 1, "late": 2}
    chosen_blocks.sort(key=lambda b: tier_order.get(str(b["tier"]), 1))

    is_zh = payload.language == "zh"
    fridge_haystack = " ".join(i.name.lower() for i in active_items)
    chosen_store = payload.preferred_store.strip()
    single_store = chosen_store if chosen_store in ("Aldi", "Lidl", "Tesco", "Dunnes") else ""

    day_slots = (
        ["第 1–2 天", "第 3 天", "第 4–5 天", "第 6–7 天"]
        if is_zh
        else ["Day 1–2", "Day 3", "Day 4–5", "Day 6–7"]
    )
    meal_outline: List[PlannedMealDay] = []
    rec_items: List[ShoppingItemCreate] = []
    already_have: List[str] = []
    seen_names = set()

    for idx, block in enumerate(chosen_blocks):
        loc = block["zh" if is_zh else "en"]  # type: ignore[index]
        meal_outline.append(
            PlannedMealDay(
                day_range=day_slots[min(idx, len(day_slots) - 1)],
                dish=loc["dish"],
                shelf_note=loc["shelf_note"],
            )
        )
        for item in block["items"]:  # type: ignore[index]
            display_name = item["name_zh" if is_zh else "name_en"]
            if display_name in seen_names:
                continue
            seen_names.add(display_name)
            match_keys = [k.lower() for k in item["match_keys"]]
            if any(k in fridge_haystack for k in match_keys):
                already_have.append(display_name)
                continue
            item_store = single_store or item["store"]
            rec_items.append(
                ShoppingItemCreate(
                    name=display_name,
                    name_en=item["name_en"],
                    category=item["category"],
                    store=item_store,
                    quantity_hint=item["quantity_hint_zh" if is_zh else "quantity_hint_en"],
                    storage_zone=item["storage_zone"],
                    unopened_days=item["unopened_days"],
                    opened_days=item["opened_days"],
                    freezer_days=item["freezer_days"],
                    reason=item["reason_zh" if is_zh else "reason_en"],
                )
            )

    rec_items = _annotate_with_logged_price(rec_items, is_zh=is_zh)
    return meal_outline, rec_items, already_have


async def generate_shopping_plan(
    payload: ShoppingPlanRequest,
    active_items: List[ItemResponse],
    recent_dishes: List[str],
) -> ShoppingPlanResponse:
    copy_prompt = _build_plan_copy_prompt(payload, active_items, recent_dishes)
    fridge_names = [i.name for i in active_items]

    if not settings.ai_api_key:
        outline, rec_items, skipped = _local_shopping_plan(
            payload, active_items, recent_dishes
        )
        notice = (
            f"当前为本地爱尔兰超市耐放度规划（{payload.days} 天，已跳过冰箱已有食材并避开近期做过的菜）。填入 AI_API_KEY 可启用实时定制规划。"
            if payload.language == "zh"
            else f"Local shelf-life-paced {payload.days}-day plan (skipped items already in your kitchen and avoided recent dishes). Add AI_API_KEY for live custom plans."
        )
        return ShoppingPlanResponse(
            mode="local_fallback",
            notice=notice,
            days=payload.days,
            already_in_fridge=skipped or fridge_names[:6],
            avoided_recent_dishes=recent_dishes,
            meal_outline=outline,
            recommended_items=rec_items,
            copy_prompt=copy_prompt,
        )

    try:
        outline, rec_items, used_model = await _call_ai_shopping_plan(
            payload, active_items, recent_dishes
        )
        rec_items = _annotate_with_logged_price(
            rec_items, is_zh=(payload.language == "zh")
        )
        notice = (
            f"已通过 AI（{used_model}）结合冰箱库存与近 7 天做菜记录生成 {payload.days} 天买菜规划。"
            if payload.language == "zh"
            else f"Generated a {payload.days}-day grocery plan live with AI ({used_model})."
        )
        return ShoppingPlanResponse(
            mode="ai",
            notice=notice,
            days=payload.days,
            already_in_fridge=fridge_names[:8],
            avoided_recent_dishes=recent_dishes,
            meal_outline=outline,
            recommended_items=rec_items,
            copy_prompt=copy_prompt,
        )
    except Exception as exc:
        outline, rec_items, skipped = _local_shopping_plan(
            payload, active_items, recent_dishes
        )
        reason = str(exc)
        notice = (
            f"AI 接口调用失败（{reason}），已自动降级为本地耐放度买菜规划。"
            if payload.language == "zh"
            else f"AI request failed ({reason}) — fell back to the local shelf-life-paced grocery planner."
        )
        return ShoppingPlanResponse(
            mode="local_fallback",
            notice=notice,
            days=payload.days,
            already_in_fridge=skipped or fridge_names[:6],
            avoided_recent_dishes=recent_dishes,
            meal_outline=outline,
            recommended_items=rec_items,
            copy_prompt=copy_prompt,
        )
