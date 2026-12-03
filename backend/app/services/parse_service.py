"""AI natural-language / voice transcript parser that splits a spoken shopping sentence
into structured food items for user review before saving to the database."""

from datetime import date, timedelta
import json
import re
from typing import List
import httpx

from ..config import settings
from ..presets import PRESETS
from ..schemas import ItemCreate, ParseItemsRequest, ParseItemsResponse


def _iso_plus(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _extract_json_block(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


def _detect_store_in_text(text: str, default_store: str) -> str:
    low = text.lower()
    if "aldi" in low or "奥乐齐" in text or "奥利奇" in text:
        return "Aldi"
    if "lidl" in low or "利多" in text:
        return "Lidl"
    if "tesco" in low or "特易购" in text:
        return "Tesco"
    if "dunnes" in low or "邓恩" in text:
        return "Dunnes"
    if "中超" in text or "亚超" in text or "asian" in low:
        return "Asian Market"
    return default_store or "Aldi"


def _local_parse_items(payload: ParseItemsRequest) -> List[ItemCreate]:
    """Rule-based fallback when AI key is missing or fails."""
    raw = payload.text.strip()
    detected_store = _detect_store_in_text(raw, payload.default_store)

    # Split by Chinese/English separators and conjunctions
    parts = re.split(r"[，,、。；;\n]+|\s*(?:还有|以及|另外|加上|和|and)\s*", raw)
    results: List[ItemCreate] = []

    for part in parts:
        cleaned = part.strip()
        if not cleaned:
            continue
        # Strip common leading filler phrases
        cleaned = re.sub(
            r"^(?:我今天在|今天在|刚才在|在|我买了|买了|冰箱里有|冰箱里面有|还有|一个|一盒|一袋|一瓶|一些)\s*(?:Aldi|Lidl|Tesco|Dunnes|奥乐齐|奥利奇|中超|亚超)?\s*(?:买了|有)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()
        if not cleaned or len(cleaned) < 1:
            continue

        low = cleaned.lower()
        item_state = "unopened"
        portion = "full"
        if any(k in low for k in ["剩菜", "做好", "炒的", "炖的", "cooked", "leftover", "咖喱", "米饭"]):
            item_state = "cooked"
        elif any(k in low for k in ["开封", "拆了", "切了一半", "剩一半", "半盒", "半瓶", "很久", "n年前", "opened", "half"]):
            item_state = "opened"
            portion = "half"
        if any(k in low for k in ["快用完", "一点", "一个", "low"]):
            portion = "low"

        storage_zone = "fridge"
        if any(k in low for k in ["冷冻", "冻着", "freezer", "frozen"]):
            storage_zone = "freezer"
        elif any(k in low for k in ["常温", "橱柜", "pantry"]):
            storage_zone = "pantry"

        matched_preset = None
        for preset in PRESETS:
            if (
                preset.name_zh.split(" ")[0].lower() in low
                or preset.name_en.split(" ")[0].lower() in low
            ):
                matched_preset = preset
                break

        if matched_preset:
            days = (
                matched_preset.freezer_days
                if storage_zone == "freezer"
                else matched_preset.opened_days
                if item_state == "opened"
                else matched_preset.unopened_days
            )
            results.append(
                ItemCreate(
                    name=cleaned[:120],
                    category=matched_preset.category,
                    store="Homemade" if item_state == "cooked" else detected_store,
                    storage_zone=storage_zone,
                    item_state=item_state,
                    portion=portion,
                    expiry_date=_iso_plus(days),
                    opened_shelf_days=matched_preset.opened_days,
                    freezer_shelf_days=matched_preset.freezer_days,
                    notes="",
                )
            )
        else:
            default_days = 60 if storage_zone == "freezer" else (2 if item_state in ("opened", "cooked") else 6)
            results.append(
                ItemCreate(
                    name=cleaned[:120],
                    category="other",
                    store="Homemade" if item_state == "cooked" else detected_store,
                    storage_zone=storage_zone,
                    item_state=item_state,
                    portion=portion,
                    expiry_date=_iso_plus(default_days),
                    opened_shelf_days=3,
                    freezer_shelf_days=60,
                    notes="",
                )
            )

    return results[:20]


async def _call_ai_parse_items(payload: ParseItemsRequest) -> List[ItemCreate]:
    today_str = date.today().isoformat()
    lang_hint = (
        "Keep item names concise in Simplified Chinese (matching what the user said)."
        if payload.language == "zh"
        else "Keep item names concise in English (matching what the user said)."
    )

    system_prompt = (
        "You parse casual spoken grocery or fridge inventory transcripts from a user living in Ireland "
        "(shopping at Aldi, Lidl, Tesco, Dunnes, Asian Market) into structured kitchen inventory items. "
        f"Today's date is {today_str}. {lang_hint} "
        "Rules:\n"
        "- Split every distinct food item into its own object.\n"
        "- Detect store if mentioned (Aldi / Lidl / Tesco / Dunnes / Asian Market / Homemade); otherwise use "
        f"'{payload.default_store}'. Note: '奥乐齐' or '奥利奇' means 'Aldi'.\n"
        "- Detect item_state: 'unopened' (newly bought sealed), 'opened' (opened/half-used/old unknown-age item), or 'cooked' (leftover/cooked dish).\n"
        "- Detect portion: 'full', 'half', or 'low'.\n"
        "- Detect storage_zone: 'fridge', 'freezer', or 'pantry'.\n"
        "- Estimate realistic Irish retail shelf life for expiry_date (YYYY-MM-DD): "
        "sealed meat 6d (opened 2d), sealed salmon 5d (opened 1d), milk 9d (opened 4d), cream 12d (opened 3d), "
        "eggs 14-21d (if old/unknown age ~7d), leafy greens/mushrooms 5d (opened 2d), broccoli/tomatoes 7d, "
        "potatoes 7d (sprout fast in Ireland), onions 21d (if old/unknown age ~5-7d), tofu 21d (opened 2d), "
        "old/unknown-age chili peppers ~2-3d, cooked dishes 2-3d (rice/seafood 1d).\n"
        "- Put any useful short remark (like 'old item - check condition' or quantity) in notes.\n"
        "Return ONLY valid JSON with this exact shape:\n"
        '{"items": [{"name": "...", "category": "meat|seafood|dairy|produce|pantry|cooked_meat|cooked_veg|cooked_rice|other", '
        '"store": "Aldi|Lidl|Tesco|Dunnes|Asian Market|Homemade|Other", '
        '"storage_zone": "fridge|freezer|pantry", "item_state": "unopened|opened|cooked", '
        '"portion": "full|half|low", "expiry_date": "YYYY-MM-DD", '
        '"opened_shelf_days": 3, "freezer_shelf_days": 60, "notes": "..."}]}'
    )

    url = f"{settings.ai_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.ai_model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": payload.text.strip()},
        ],
    }

    async with httpx.AsyncClient(timeout=35.0) as client:
        response = await client.post(url, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    parsed = _extract_json_block(content)
    raw_items = parsed.get("items", [])

    items: List[ItemCreate] = []
    for raw in raw_items[:25]:
        zone = raw.get("storage_zone", "fridge")
        if zone not in ("fridge", "freezer", "pantry"):
            zone = "fridge"
        state = raw.get("item_state", "unopened")
        if state not in ("unopened", "opened", "cooked"):
            state = "unopened"
        portion = raw.get("portion", "full")
        if portion not in ("full", "half", "low"):
            portion = "full"
        expiry = str(raw.get("expiry_date", _iso_plus(5)))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", expiry):
            expiry = _iso_plus(5)

        items.append(
            ItemCreate(
                name=str(raw.get("name", "Food Item")).strip()[:120] or "Food Item",
                category=str(raw.get("category", "other"))[:40],
                store=str(raw.get("store", payload.default_store))[:40],
                storage_zone=zone,
                item_state=state,
                portion=portion,
                expiry_date=expiry,
                opened_shelf_days=max(1, min(365, int(raw.get("opened_shelf_days", 3)))),
                freezer_shelf_days=max(7, min(365, int(raw.get("freezer_shelf_days", 60)))),
                notes=str(raw.get("notes", ""))[:300],
            )
        )

    if not items:
        raise ValueError("AI parsed zero items.")
    return items


async def parse_natural_items(payload: ParseItemsRequest) -> ParseItemsResponse:
    if not settings.ai_api_key:
        items = _local_parse_items(payload)
        notice = (
            "未配置 AI_API_KEY，已用本地规则帮你拆解出以下条目，请核对修改后点确认入库。"
            if payload.language == "zh"
            else "No AI_API_KEY set — parsed with local rules. Review and edit before saving."
        )
        return ParseItemsResponse(mode="local_fallback", notice=notice, items=items)

    try:
        items = await _call_ai_parse_items(payload)
        notice = (
            f"已用 AI（{settings.ai_model}）拆解成 {len(items)} 样食材，请核对名称/状态/日期无误后再确认入库。"
            if payload.language == "zh"
            else f"Parsed {len(items)} items with AI ({settings.ai_model}). Check everything below before saving."
        )
        return ParseItemsResponse(mode="ai", notice=notice, items=items)
    except Exception:
        items = _local_parse_items(payload)
        notice = (
            "AI 解析暂时失败，已切换本地规则拆解，请核对修改后点确认入库。"
            if payload.language == "zh"
            else "AI parsing failed — fell back to local splitting. Please review before saving."
        )
        return ParseItemsResponse(mode="local_fallback", notice=notice, items=items)
