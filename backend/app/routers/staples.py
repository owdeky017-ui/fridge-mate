"""API routes for frequent staple groceries (one-click rebuy)."""

from typing import List, Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from ..schemas import (
    StapleItemCreate,
    StapleItemResponse,
    StaplesToShoppingResponse,
)
from ..services import staples_service

router = APIRouter(prefix="/api/staples", tags=["staples"])


class AddStaplesToShoppingRequest(BaseModel):
    staple_ids: Optional[List[int]] = None


@router.get("", response_model=List[StapleItemResponse])
def list_staples() -> List[StapleItemResponse]:
    return staples_service.list_staples()


@router.post("", response_model=StapleItemResponse, status_code=201)
def create_staple(payload: StapleItemCreate) -> StapleItemResponse:
    return staples_service.create_staple(payload)


@router.delete("/{staple_id}", status_code=204)
def delete_staple(staple_id: int) -> Response:
    deleted = staples_service.delete_staple(staple_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Staple item not found")
    return Response(status_code=204)


@router.post("/to-shopping", response_model=StaplesToShoppingResponse)
def push_staples_to_shopping(
    payload: AddStaplesToShoppingRequest,
) -> StaplesToShoppingResponse:
    return staples_service.add_staples_to_shopping(staple_ids=payload.staple_ids)
