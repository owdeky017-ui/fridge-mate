"""API routes for cooking history tracking."""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from ..schemas import CookingHistoryCreate, CookingHistoryResponse
from ..services import history_service

router = APIRouter(prefix="/api/cooking-history", tags=["cooking-history"])


@router.get("", response_model=List[CookingHistoryResponse])
def list_cooking_history(
    days: Optional[int] = Query(default=None, ge=1, le=365)
) -> List[CookingHistoryResponse]:
    return history_service.list_history(days=days)


@router.post("", response_model=CookingHistoryResponse, status_code=201)
def create_cooking_history(payload: CookingHistoryCreate) -> CookingHistoryResponse:
    return history_service.create_history(payload)


@router.delete("/{entry_id}", status_code=204)
def delete_cooking_history(entry_id: int) -> Response:
    deleted = history_service.delete_history(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Cooking history entry not found")
    return Response(status_code=204)
