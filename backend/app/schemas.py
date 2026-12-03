"""Pydantic schemas for requests and responses."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

StorageZone = Literal["fridge", "freezer", "pantry"]
ItemState = Literal["unopened", "opened", "cooked"]
PortionLevel = Literal["full", "half", "low"]
UrgencyLevel = Literal["expired", "urgent", "soon", "fresh"]


class ItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    name_en: str = Field(default="", max_length=120)
    category: str = Field(default="other", max_length=40)
    store: str = Field(default="Tesco", max_length=40)
    storage_zone: StorageZone = "fridge"
    item_state: ItemState = "unopened"
    portion: PortionLevel = "full"
    expiry_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    opened_shelf_days: int = Field(default=3, ge=1, le=365)
    freezer_shelf_days: int = Field(default=60, ge=7, le=365)
    notes: str = Field(default="", max_length=300)


class ParseItemsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    language: Literal["en", "zh"] = "zh"
    default_store: str = Field(default="Aldi", max_length=40)


class ParseItemsResponse(BaseModel):
    mode: Literal["ai", "local_fallback"]
    notice: str
    items: List[ItemCreate]


class BulkCreateItemsRequest(BaseModel):
    items: List[ItemCreate] = Field(..., min_length=1, max_length=50)


class ItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    name_en: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=40)
    store: Optional[str] = Field(default=None, max_length=40)
    storage_zone: Optional[StorageZone] = None
    item_state: Optional[ItemState] = None
    portion: Optional[PortionLevel] = None
    expiry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    opened_shelf_days: Optional[int] = Field(default=None, ge=1, le=365)
    freezer_shelf_days: Optional[int] = Field(default=None, ge=7, le=365)
    notes: Optional[str] = Field(default=None, max_length=300)


class OpenItemRequest(BaseModel):
    portion: PortionLevel = "half"
    custom_days: Optional[int] = Field(default=None, ge=1, le=60)


class FreezeItemRequest(BaseModel):
    custom_days: Optional[int] = Field(default=None, ge=7, le=365)


class ConsumeItemRequest(BaseModel):
    reason: Literal["eaten", "discarded"] = "eaten"


class IngredientUsageUpdate(BaseModel):
    item_id: int
    action: Literal["finished", "opened_half", "opened_low"]


class LogCookedDishRequest(BaseModel):
    dish_name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(default="cooked_meat", max_length=40)
    storage_zone: Literal["fridge", "freezer"] = "fridge"
    portion: PortionLevel = "full"
    expiry_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    freezer_shelf_days: int = Field(default=60, ge=7, le=365)
    notes: str = Field(default="", max_length=300)
    save_as_leftover: bool = True
    ingredient_updates: List[IngredientUsageUpdate] = Field(default_factory=list)


class ItemResponse(BaseModel):
    id: int
    name: str
    name_en: str = ""
    category: str
    store: str
    storage_zone: StorageZone
    item_state: ItemState
    portion: PortionLevel
    added_date: str
    opened_date: Optional[str]
    expiry_date: str
    opened_shelf_days: int
    freezer_shelf_days: int
    notes: str
    is_consumed: int
    days_left: int
    urgency: UrgencyLevel
    created_at: str
    updated_at: str


class PresetItem(BaseModel):
    key: str
    name_en: str
    name_zh: str
    category: str
    item_state: ItemState
    default_zone: StorageZone
    unopened_days: int
    opened_days: int
    freezer_days: int
    tip_en: str
    tip_zh: str


class CookingHistoryCreate(BaseModel):
    dish_name: str = Field(..., min_length=1, max_length=120)
    cooked_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    ingredients_used: str = Field(default="", max_length=300)
    notes: str = Field(default="", max_length=300)
    had_leftovers: bool = False


class CookingHistoryResponse(BaseModel):
    id: int
    dish_name: str
    cooked_date: str
    ingredients_used: str
    notes: str
    had_leftovers: bool
    days_ago: int
    created_at: str


class RecipeSuggestRequest(BaseModel):
    item_ids: List[int] = Field(default_factory=list)
    language: Literal["en", "zh"] = "en"
    preference: str = Field(default="", max_length=150)
    avoid_recent_days: int = Field(default=7, ge=0, le=30)
    include_freezer: bool = False


class RecipeIdea(BaseModel):
    title: str
    time_minutes: int
    used_ingredients: List[str]
    extra_ingredients: List[str]
    prep_steps: List[str] = Field(default_factory=list)
    marinade_steps: List[str] = Field(default_factory=list)
    steps: List[str]
    leftover_tip: str


class RecipeSuggestResponse(BaseModel):
    mode: Literal["ai", "local_fallback"]
    notice: str
    selected_ingredients: List[str]
    avoided_recent_dishes: List[str]
    recipes: List[RecipeIdea]
    copy_prompt: str


class ShoppingItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    name_en: str = Field(default="", max_length=120)
    category: str = Field(default="other", max_length=40)
    store: str = Field(default="Tesco", max_length=40)
    quantity_hint: str = Field(default="", max_length=80)
    storage_zone: StorageZone = "fridge"
    unopened_days: int = Field(default=6, ge=1, le=365)
    opened_days: int = Field(default=3, ge=1, le=365)
    freezer_days: int = Field(default=60, ge=7, le=365)
    reason: str = Field(default="", max_length=200)


class ShoppingItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    name_en: Optional[str] = Field(default=None, max_length=120)
    store: Optional[str] = Field(default=None, max_length=40)
    quantity_hint: Optional[str] = Field(default=None, max_length=80)
    is_checked: Optional[bool] = None


class ShoppingItemResponse(BaseModel):
    id: int
    name: str
    name_en: str = ""
    category: str
    store: str
    quantity_hint: str
    storage_zone: StorageZone
    unopened_days: int
    opened_days: int
    freezer_days: int
    reason: str
    is_checked: bool
    created_at: str


class ShoppingPlanRequest(BaseModel):
    days: int = Field(default=5, ge=2, le=10)
    language: Literal["en", "zh"] = "en"
    preferred_store: str = Field(default="Lidl / Tesco", max_length=60)
    preference: str = Field(default="", max_length=500)


class PlannedMealDay(BaseModel):
    day_range: str
    dish: str
    shelf_note: str


class ShoppingPlanResponse(BaseModel):
    mode: Literal["ai", "local_fallback"]
    notice: str
    days: int
    already_in_fridge: List[str]
    avoided_recent_dishes: List[str]
    meal_outline: List[PlannedMealDay]
    recommended_items: List[ShoppingItemCreate]
    copy_prompt: str


class ImportCheckedResponse(BaseModel):
    imported_count: int
    imported_items: List[ItemResponse]


class StapleItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    name_en: str = Field(default="", max_length=120)
    category: str = Field(default="other", max_length=40)
    store: str = Field(default="Aldi", max_length=40)
    quantity_hint: str = Field(default="", max_length=80)
    storage_zone: StorageZone = "fridge"
    unopened_days: int = Field(default=6, ge=1, le=365)
    opened_days: int = Field(default=3, ge=1, le=365)
    freezer_days: int = Field(default=60, ge=7, le=365)


class StapleItemResponse(BaseModel):
    id: int
    name: str
    name_en: str = ""
    category: str
    store: str
    quantity_hint: str
    storage_zone: StorageZone
    unopened_days: int
    opened_days: int
    freezer_days: int
    created_at: str


class StaplesToShoppingResponse(BaseModel):
    added_count: int
    skipped_count: int
    shopping_items: List[ShoppingItemResponse]


class PriceEntryInline(BaseModel):
    item_name: str = Field(..., min_length=1, max_length=120)
    price_eur: float = Field(..., gt=0, le=9999)
    unit_hint: str = Field(default="", max_length=60)


class PriceEntryCreate(PriceEntryInline):
    store: str = Field(default="Aldi", max_length=40)
    purchased_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class PriceEntryResponse(BaseModel):
    id: int
    receipt_id: Optional[int]
    item_name: str
    store: str
    price_eur: float
    unit_hint: str
    purchased_date: str
    created_at: str


class ReceiptCreate(BaseModel):
    store: str = Field(default="Aldi", max_length=40)
    total_eur: float = Field(..., gt=0, le=99999)
    purchased_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: str = Field(default="", max_length=250)
    items: List[PriceEntryInline] = Field(default_factory=list)


class ReceiptResponse(BaseModel):
    id: int
    store: str
    total_eur: float
    purchased_date: str
    notes: str
    items: List[PriceEntryResponse] = Field(default_factory=list)
    created_at: str


class StoreSpendSummary(BaseModel):
    store: str
    total_eur: float
    receipt_count: int


class ItemPriceComparison(BaseModel):
    item_name: str
    lowest_price_eur: float
    lowest_store: str
    latest_price_eur: float
    latest_store: str
    entry_count: int
    entries: List[PriceEntryResponse]


class PriceDashboardResponse(BaseModel):
    this_week_eur: float
    this_month_eur: float
    all_time_eur: float
    receipt_count: int
    by_store: List[StoreSpendSummary]
    receipts: List[ReceiptResponse]
    comparisons: List[ItemPriceComparison]
