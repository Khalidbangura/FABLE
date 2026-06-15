"""
Product endpoints.

    GET    /products                  - list products (filter by category/search, paginated)
    GET    /products/{id}              - get one product
    GET    /products/{id}/price         - convert product price to another currency (async I/O demo)
    POST   /products                    - create a product (admin/staff)
    PUT    /products/{id}                - update a product (admin/staff)
    PATCH  /products/{id}/stock           - adjust stock quantity (admin/staff)
    DELETE /products/{id}                  - delete a product (admin only)
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_roles
from app.database import get_db
from app.models import Category, OrderItem, Product, UserRole
from app.schemas import ProductCreate, ProductOut, ProductUpdate, StockAdjust
from app.services.currency import convert_price

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=list[ProductOut], summary="List products")
async def list_products(
    skip: int = 0,
    limit: int = 50,
    category_id: int | None = Query(default=None, description="Filter by category id"),
    search: str | None = Query(default=None, description="Case-insensitive search on product name"),
    db: AsyncSession = Depends(get_db),
) -> list[Product]:
    stmt = select(Product)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if search:
        stmt = stmt.where(Product.name.ilike(f"%{search}%"))

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{product_id}", response_model=ProductOut, summary="Get a product")
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)) -> Product:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


@router.get(
    "/{product_id}/price",
    summary="Convert a product's price to another currency",
    description=(
        "Demonstrates an *async, I/O-bound* call to an external exchange-rate "
        "API. Falls back to a static rate table if the API is unreachable."
    ),
)
async def get_product_price_in_currency(
    product_id: int,
    currency: str = Query(default="USD", min_length=3, max_length=3, description="ISO 4217 currency code, e.g. USD, EUR, GBP"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    converted = await convert_price(float(product.price), "SLE", currency.upper())

    return {
        "product_id": product.id,
        "name": product.name,
        "base_price": float(product.price),
        "base_currency": "SLE",
        "converted_price": converted["amount"],
        "target_currency": currency.upper(),
        "rate_source": converted["source"],
    }


@router.post(
    "/",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product",
)
async def create_product(
    product_in: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
) -> Product:
    category = await db.get(Category, product_in.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category does not exist")

    existing = await db.execute(select(Product).where(Product.sku == product_in.sku))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A product with this SKU already exists")

    product = Product(**product_in.model_dump())
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.put("/{product_id}", response_model=ProductOut, summary="Update a product")
async def update_product(
    product_id: int,
    product_in: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
) -> Product:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    update_data = product_in.model_dump(exclude_unset=True)

    if "category_id" in update_data:
        category = await db.get(Category, update_data["category_id"])
        if category is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category does not exist")

    for field, value in update_data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return product


@router.patch(
    "/{product_id}/stock",
    response_model=ProductOut,
    summary="Adjust stock quantity",
    description="Increment or decrement stock by `quantity_change`. Useful for restocks or manual corrections.",
)
async def adjust_stock(
    product_id: int,
    adjustment: StockAdjust,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
) -> Product:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    new_quantity = product.stock_quantity + adjustment.quantity_change
    if new_quantity < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resulting stock quantity cannot be negative",
        )

    product.stock_quantity = new_quantity
    await db.commit()
    await db.refresh(product)
    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a product",
)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN)),
) -> None:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    order_item_count = await db.scalar(
        select(func.count()).select_from(OrderItem).where(OrderItem.product_id == product_id)
    )
    if order_item_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a product that appears in existing orders",
        )

    await db.delete(product)
    await db.commit()
