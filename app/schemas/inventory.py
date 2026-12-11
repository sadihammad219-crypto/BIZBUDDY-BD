from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class InventoryRecordResponse(BaseModel):
    product_id: str
    product_name: str
    category: str
    unit: str
    snapshot_date: datetime
    stock_on_hand: float
    reorder_level: float
    lead_time_days: int


class InventoryListResponse(BaseModel):
    items: list[InventoryRecordResponse]
    total: int
    limit: int
    offset: int


class InventorySummaryResponse(BaseModel):
    products_tracked: int
    snapshot_records: int
    latest_snapshot_date: datetime | None
    products_at_or_below_reorder_level: int
    products_out_of_stock: int


class InventoryRiskResponse(BaseModel):
    product_id: str
    product_name: str
    category: str
    unit: str

    snapshot_date: date
    current_stock: float

    historical_daily_mean: float
    historical_daily_std: float
    predicted_daily_demand: float

    lead_time_days: int
    lead_time_demand: float
    safety_stock: float
    reorder_point: float
    target_stock: float

    stock_coverage_days: float | None
    estimated_stockout_date: date | None
    days_until_stockout: int | None

    suggested_reorder_quantity: float
    risk_level: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]


class InventoryRiskListResponse(BaseModel):
    items: list[InventoryRiskResponse]
    total: int
    limit: int
    offset: int
