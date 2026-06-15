"""
Pydantic schemas used for request validation and response serialization.

Naming convention:
    *Create  -> shape of data accepted when creating a resource
    *Update  -> shape of data accepted when partially updating a resource
    *Out     -> shape of data returned to the client
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import OrderStatus, UserRole

# ---------------------------------------------------------------------------
# Users & Auth
# ---------------------------------------------------------------------------


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50, examples=["jdoe"])
    email: EmailStr = Field(examples=["jdoe@example.com"])
    full_name: str | None = Field(default=None, examples=["Jane Doe"])


class UserCreate(UserBase):
    password: str = Field(min_length=6, examples=["StrongPass123"])


class UserOut(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------


class CategoryBase(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Graphic Tees"])
    description: str | None = Field(
        default=None, examples=["FABLE's signature star-logo graphic t-shirts"]
    )


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None


class CategoryOut(CategoryBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------


class ProductBase(BaseModel):
    sku: str = Field(min_length=2, max_length=50, examples=["FABLE-TEE-BLK"])
    name: str = Field(min_length=2, max_length=150, examples=["FABLE Star Tee - Black"])
    description: str | None = Field(
        default=None, examples=["Every piece a story - Black colorway"]
    )
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2, examples=["25.00"])
    stock_quantity: int = Field(ge=0, examples=[100])
    image_url: str | None = Field(default=None, examples=["https://example.com/tee.png"])
    category_id: int = Field(examples=[1])


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    image_url: str | None = None
    category_id: int | None = None


class StockAdjust(BaseModel):
    """Used by PATCH /products/{id}/stock to increment or decrement stock."""

    quantity_change: int = Field(
        description="Positive to add stock, negative to remove stock.",
        examples=[10, -5],
    )


class ProductOut(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductWithCategory(ProductOut):
    category: CategoryOut


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


class OrderItemCreate(BaseModel):
    product_id: int = Field(examples=[1])
    quantity: int = Field(gt=0, examples=[2])


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    product: ProductOut

    model_config = ConfigDict(from_attributes=True)


class OrderOut(BaseModel):
    id: int
    user_id: int
    status: OrderStatus
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut]

    model_config = ConfigDict(from_attributes=True)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus = Field(examples=["processing"])
