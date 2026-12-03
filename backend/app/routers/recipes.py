"""API routes for AI / local recipe suggestions based on expiring items."""

from fastapi import APIRouter

from ..schemas import RecipeSuggestRequest, RecipeSuggestResponse
from ..services import history_service, items_service, recipe_service

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


@router.post("/suggest", response_model=RecipeSuggestResponse)
async def suggest_recipes(payload: RecipeSuggestRequest) -> RecipeSuggestResponse:
    active_items = items_service.list_items(include_consumed=False)
    avoided_recent = history_service.get_recent_dish_names(
        days=payload.avoid_recent_days
    )

    if payload.item_ids:
        id_set = set(payload.item_ids)
        chosen = [item for item in active_items if item.id in id_set]
    else:
        pool = (
            active_items
            if payload.include_freezer
            else [item for item in active_items if item.storage_zone != "freezer"]
        )
        raw_or_opened = [item for item in pool if item.item_state != "cooked"]
        chosen = (raw_or_opened or pool)[:15]

    return await recipe_service.suggest_recipes(
        items=chosen,
        language=payload.language,
        preference=payload.preference,
        avoided_recent_dishes=avoided_recent,
    )
