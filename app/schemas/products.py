from pydantic import BaseModel, Field, field_validator


class ProductFields(BaseModel):
    product_name: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=30)

    @field_validator("product_name", "category", "unit")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty.")

        return value


class ProductCreate(ProductFields):
    product_id: str = Field(min_length=1, max_length=32)

    @field_validator("product_id")
    @classmethod
    def normalize_product_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Product ID cannot be empty.")

        return value


class ProductUpdate(ProductFields):
    pass


class ProductResponse(ProductFields):
    product_id: str


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    limit: int
    offset: int
