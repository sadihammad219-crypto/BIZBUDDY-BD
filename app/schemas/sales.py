from datetime import datetime

from pydantic import BaseModel


class SaleResponse(BaseModel):
    sale_id: str
    transaction_id: str
    transaction_date: datetime
    product_id: str
    product_name: str
    quantity: float
    unit_price: float
    unit_cost: float
    discount_amount: float
    gross_revenue: float
    net_revenue: float
    gross_profit: float


class SalesListResponse(BaseModel):
    items: list[SaleResponse]
    total: int
    limit: int
    offset: int


class SalesSummaryResponse(BaseModel):
    sales_records: int
    transactions: int
    units_sold: float
    gross_revenue: float
    total_discount: float
    net_revenue: float
    cost_of_goods_sold: float
    gross_profit: float
    average_transaction_value: float
