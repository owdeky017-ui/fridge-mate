"""API routes for grocery receipts and optional item price comparisons."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..schemas import (
    PriceDashboardResponse,
    PriceEntryCreate,
    PriceEntryResponse,
    ReceiptCreate,
    ReceiptResponse,
)
from ..services import prices_service

router = APIRouter(prefix="/api/prices", tags=["prices"])


@router.get("/summary", response_model=PriceDashboardResponse)
def get_price_summary() -> PriceDashboardResponse:
    return prices_service.get_price_dashboard()


@router.post("/receipts", response_model=ReceiptResponse, status_code=201)
def create_receipt(payload: ReceiptCreate) -> ReceiptResponse:
    return prices_service.create_receipt(payload)


@router.delete("/receipts/{receipt_id}", status_code=204)
def delete_receipt(receipt_id: int) -> Response:
    deleted = prices_service.delete_receipt(receipt_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return Response(status_code=204)


@router.post("/entries", response_model=PriceEntryResponse, status_code=201)
def create_price_entry(payload: PriceEntryCreate) -> PriceEntryResponse:
    return prices_service.create_price_entry(payload)


@router.delete("/entries/{entry_id}", status_code=204)
def delete_price_entry(entry_id: int) -> Response:
    deleted = prices_service.delete_price_entry(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Price entry not found")
    return Response(status_code=204)
