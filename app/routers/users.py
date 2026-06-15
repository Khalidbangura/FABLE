"""
User management endpoints (admin only).

    GET   /users               - list all users
    GET   /users/{id}            - get a single user
    PATCH /users/{id}/deactivate  - deactivate a user account
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_roles
from app.database import get_db
from app.models import User, UserRole
from app.schemas import UserOut

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=list[UserOut], summary="List users (admin only)")
async def list_users(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN)),
) -> list[User]:
    result = await db.execute(select(User).offset(skip).limit(limit))
    return list(result.scalars().all())


@router.get("/{user_id}", response_model=UserOut, summary="Get a user (admin only)")
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch(
    "/{user_id}/deactivate",
    response_model=UserOut,
    summary="Deactivate a user (admin only)",
)
async def deactivate_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: object = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_active = False
    await db.commit()
    await db.refresh(user)
    return user
