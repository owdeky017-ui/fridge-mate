"""API routes for Ireland supermarket and cooked-dish shelf-life presets."""

from typing import List
from fastapi import APIRouter

from ..presets import PRESETS
from ..schemas import PresetItem

router = APIRouter(prefix="/api/presets", tags=["presets"])


@router.get("", response_model=List[PresetItem])
def list_presets() -> List[PresetItem]:
    return PRESETS
