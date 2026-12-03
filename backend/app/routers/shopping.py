"""API routes for grocery planning and shopping list management."""

from typing import List
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel

from ..schemas import (
    ImportCheckedResponse,
    ShoppingItemCreate,
    ShoppingItemResponse,
    ShoppingItemUpdate,
    ShoppingPlanRequest,
    ShoppingPlanResponse,
)
from ..services import history_service, items_service, shopping_service

router = APIRouter(prefix="/api/shopping", tags=["shopping"])


class BulkAddShoppingRequest(BaseModel):
    items: List[ShoppingItemCreate]
    replace_existing: bool = False


@router.get("", response_model=List[ShoppingItemResponse])
def get_shopping_list() -> List[ShoppingItemResponse]:
    return shopping_service.list_shopping_items()


@router.post("/plan", response_model=ShoppingPlanResponse)
async def plan_groceries(payload: ShoppingPlanRequest) -> ShoppingPlanResponse:
    active_items = items_service.list_items(include_consumed=False)
    recent_dishes = history_service.get_recent_dish_names(days=7)
    return await shopping_service.generate_shopping_plan(
        payload=payload,
        active_items=active_items,
        recent_dishes=recent_dishes,
    )


@router.post("/items", response_model=ShoppingItemResponse, status_code=201)
def add_shopping_item(payload: ShoppingItemCreate) -> ShoppingItemResponse:
    return shopping_service.add_shopping_item(payload)


@router.post("/items/bulk", response_model=List[ShoppingItemResponse], status_code=201)
def bulk_add_shopping_items(
    payload: BulkAddShoppingRequest,
) -> List[ShoppingItemResponse]:
    return shopping_service.bulk_add_shopping_items(
        items=payload.items,
        replace_existing=payload.replace_existing,
    )


@router.patch("/items/{item_id}", response_model=ShoppingItemResponse)
def update_shopping_item(
    item_id: int, payload: ShoppingItemUpdate
) -> ShoppingItemResponse:
    updated = shopping_service.update_shopping_item(item_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return updated


@router.delete("/items/{item_id}", status_code=204)
def delete_shopping_item(item_id: int) -> Response:
    deleted = shopping_service.delete_shopping_item(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return Response(status_code=204)


@router.delete("/items")
def clear_shopping_items(checked_only: bool = Query(default=False)) -> dict:
    removed = shopping_service.clear_shopping_items(checked_only=checked_only)
    return {"removed": removed}


@router.post("/import-checked", response_model=ImportCheckedResponse)
def import_checked_to_kitchen() -> ImportCheckedResponse:
    return shopping_service.import_checked_to_kitchen()
