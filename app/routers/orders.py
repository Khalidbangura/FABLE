"""
Order endpoints.

    GET    /orders             - list orders (customers see only their own)
    GET    /orders/{id}          - get one order (owner or staff/admin)
    POST   /orders                - place a new order (any authenticated user)
    PATCH  /orders/{id}/status     - update order status (admin/staff)
    DELETE /orders/{id}              - cancel/delete an order

Placing an order is the main "business logic" endpoint: it validates
stock availability, decrements stock, snapshots unit prices, and
computes the order total inside a single database transaction.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_active_user, require_roles
from app.database import get_db
from app.models import Order, OrderItem, OrderStatus, Product, User, UserRole
from app.schemas import OrderCreate, OrderOut, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


def _order_query() -> Select:
    """Base SELECT for Order, eagerly loading items and each item's product.

    Async sessions cannot lazily load relationships on attribute access,
    so any endpoint that reads `order.items` (directly or via the
    OrderOut schema) must use this eager-loaded query.
    """
    return select(Order).options(
        selectinload(Order.items).selectinload(OrderItem.product)
    )


@router.get("/", response_model=list[OrderOut], summary="List orders")
async def list_orders(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> list[Order]:
    stmt = _order_query().order_by(Order.created_at.desc()).offset(skip).limit(limit)
    if current_user.role == UserRole.CUSTOMER:
        stmt = stmt.where(Order.user_id == current_user.id)

    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{order_id}", response_model=OrderOut, summary="Get an order")
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Order:
    order = await _get_order_or_404(db, order_id)

    if current_user.role == UserRole.CUSTOMER and order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to view this order")

    return order


@router.post(
    "/",
    response_model=OrderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Place a new order",
    description=(
        "Validates stock for each item, decrements stock, snapshots unit "
        "prices, and computes the order total - all inside one transaction."
    ),
)
async def create_order(
    order_in: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Order:
    order = Order(user_id=current_user.id, status=OrderStatus.PENDING, total_amount=0)
    total = 0

    for item in order_in.items:
        product = await db.get(Product, item.product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product {item.product_id} not found",
            )
        if product.stock_quantity < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Insufficient stock for '{product.name}' "
                    f"(requested: {item.quantity}, available: {product.stock_quantity})"
                ),
            )

        product.stock_quantity -= item.quantity
        total += float(product.price) * item.quantity

        order.items.append(
            OrderItem(
                product_id=product.id,
                quantity=item.quantity,
                unit_price=product.price,
            )
        )

    order.total_amount = total
    db.add(order)
    await db.commit()

    return await _get_order_or_404(db, order.id)


@router.patch(
    "/{order_id}/status",
    response_model=OrderOut,
    summary="Update order status",
)
async def update_order_status(
    order_id: int,
    status_in: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
) -> Order:
    order = await _get_order_or_404(db, order_id)

    # If an order transitions to CANCELLED, restock the items.
    if status_in.status == OrderStatus.CANCELLED and order.status != OrderStatus.CANCELLED:
        await _restock_items(db, order)

    order.status = status_in.status
    await db.commit()

    return await _get_order_or_404(db, order.id)


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel/delete an order",
    description="Customers may only cancel their own PENDING orders. Admins/staff may delete any order.",
)
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> None:
    order = await _get_order_or_404(db, order_id)

    if current_user.role == UserRole.CUSTOMER:
        if order.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to delete this order")
        if order.status != OrderStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only orders with status 'pending' can be cancelled",
            )

    if order.status != OrderStatus.CANCELLED:
        await _restock_items(db, order)

    await db.delete(order)
    await db.commit()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _get_order_or_404(db: AsyncSession, order_id: int) -> Order:
    result = await db.execute(_order_query().where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


async def _restock_items(db: AsyncSession, order: Order) -> None:
    """Return each item's quantity back to the corresponding product's stock."""
    for item in order.items:
        product = await db.get(Product, item.product_id)
        if product is not None:
            product.stock_quantity += item.quantity
