from typing import Literal

from pydantic import BaseModel


class AnalyticsOverviewResponse(BaseModel):
    total_transactions: int
    total_sales_lines: int
    total_units_sold: float

    gross_revenue: float
    total_discounts: float
    net_revenue: float
    cost_of_goods_sold: float
    gross_profit: float

    gross_margin_pct: float
    average_transaction_value: float


class SalesTrendItem(BaseModel):
    period: str
    revenue: float
    gross_profit: float
    units_sold: float
    transactions: int


class SalesTrendsResponse(BaseModel):
    granularity: Literal["daily", "monthly"]
    items: list[SalesTrendItem]
    total: int
    limit: int
    offset: int


class ProductPerformanceItem(BaseModel):
    product_id: str
    product_name: str
    category: str
    unit: str

    total_quantity: float
    revenue: float
    gross_profit: float
    transactions: int
    gross_margin_pct: float | None


class ProductPerformanceResponse(BaseModel):
    items: list[ProductPerformanceItem]
    total: int
    limit: int
    offset: int


class CategoryPerformanceItem(BaseModel):
    category: str
    products: int
    quantity_sold: float
    revenue: float
    gross_profit: float


class CategoryPerformanceResponse(BaseModel):
    items: list[CategoryPerformanceItem]
    total: int
    limit: int
    offset: int
