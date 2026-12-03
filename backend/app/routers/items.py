"""API routes for fridge, freezer, and pantry items."""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from ..schemas import (
    BulkCreateItemsRequest,
    ConsumeItemRequest,
    FreezeItemRequest,
    ItemCreate,
    ItemResponse,
    ItemUpdate,
    LogCookedDishRequest,
    OpenItemRequest,
    ParseItemsRequest,
    ParseItemsResponse,
)
from ..services import calendar_service, items_service, parse_service

router = APIRouter(prefix="/api/items", tags=["items"])


@router.get("", response_model=List[ItemResponse])
def get_items(
    storage_zone: Optional[str] = Query(default=None),
    item_state: Optional[str] = Query(default=None),
    include_consumed: bool = Query(default=False),
) -> List[ItemResponse]:
    return items_service.list_items(
        storage_zone=storage_zone,
        item_state=item_state,
        include_consumed=include_consumed,
    )


@router.post("", response_model=ItemResponse, status_code=201)
def create_item(payload: ItemCreate) -> ItemResponse:
    return items_service.create_item(payload)


@router.post("/parse-text", response_model=ParseItemsResponse)
async def parse_items_text(payload: ParseItemsRequest) -> ParseItemsResponse:
    return await parse_service.parse_natural_items(payload)


@router.post("/bulk", response_model=List[ItemResponse], status_code=201)
def create_items_bulk(payload: BulkCreateItemsRequest) -> List[ItemResponse]:
    return [items_service.create_item(item) for item in payload.items]


@router.post("/cooked-dish", status_code=201)
def log_cooked_dish(payload: LogCookedDishRequest) -> dict:
    return items_service.log_cooked_dish(payload)


@router.patch("/{item_id}", response_model=ItemResponse)
def update_item(item_id: int, payload: ItemUpdate) -> ItemResponse:
    item = items_service.update_item(item_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.post("/{item_id}/open", response_model=ItemResponse)
def open_item(item_id: int, payload: OpenItemRequest) -> ItemResponse:
    item = items_service.open_item(item_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.post("/{item_id}/freeze", response_model=ItemResponse)
def freeze_item(item_id: int, payload: FreezeItemRequest) -> ItemResponse:
    item = items_service.freeze_item(item_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.post("/{item_id}/consume", response_model=ItemResponse)
def consume_item(item_id: int, payload: ConsumeItemRequest) -> ItemResponse:
    item = items_service.consume_item(item_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int) -> Response:
    deleted = items_service.delete_item(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Item not found")
    return Response(status_code=204)


@router.get("/{item_id}/ics")
def export_item_ics(item_id: int) -> Response:
    item = items_service.get_item_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    ics_content = calendar_service.build_item_ics(item)
    return Response(
        content=ics_content,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="fridgemate-{item.id}.ics"'
        },
    )
