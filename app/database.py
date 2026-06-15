"""
Database setup for the FABLE Inventory & Order Management API.

Uses SQLAlchemy 2.0's async ORM with an async PostgreSQL driver
(asyncpg) in production. The `get_db` dependency below is the
single point of Dependency Injection for database access required
by the project brief (Depends(get_db)).
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


# `echo=False` keeps SQL logging quiet by default; flip to True while debugging.
engine = create_async_engine(settings.database_url, echo=False, future=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a database session per-request.

    Used throughout the routers as `db: AsyncSession = Depends(get_db)`.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create all tables on startup.

    For a classroom project this keeps setup simple (no migration tool
    required). In a production deployment this would typically be
    replaced with Alembic migrations.
    """
    # Import models so they are registered on Base.metadata before create_all.
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
