import sqlite3

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.schemas.products import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)
from app.services import retail_queries


router = APIRouter(
    prefix="/api/v1/products",
    tags=["Products"],
)


@router.get("", response_model=ProductListResponse)
def list_products(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    items, total = retail_queries.list_products(
        limit=limit,
        offset=offset,
    )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: str):
    product = retail_queries.get_product(product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return product


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(product: ProductCreate):
    try:
        return retail_queries.create_product(
            product.model_dump()
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product ID already exists.",
        ) from exc


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
)
def update_product(
    product_id: str,
    product: ProductUpdate,
):
    updated = retail_queries.update_product(
        product_id,
        product.model_dump(),
    )

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return updated


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(product_id: str):
    try:
        deleted = retail_queries.delete_product(product_id)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Product cannot be deleted because it is referenced "
                "by sales, inventory, or feedback records."
            ),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
