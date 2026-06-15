"""
Seed script - populates the database with an initial admin user,
categories, and a small FABLE product catalogue.

Run with:
    python -m seed
"""

import asyncio

from sqlalchemy import select

from app.auth import hash_password
from app.database import AsyncSessionLocal, init_db
from app.models import Category, Product, User, UserRole

DEFAULT_ADMIN = {
    "username": "admin",
    "email": "admin@fable.sl",
    "full_name": "FABLE Admin",
    "password": "Admin123!",
}

CATEGORY_SEED = {
    "Graphic Tees": "FABLE's signature star-logo graphic t-shirts - every piece a story.",
    "Hoodies": "Heavyweight streetwear hoodies and crewnecks.",
    "Accessories": "Caps, tote bags, and other FABLE accessories.",
}

PRODUCT_SEED = [
    {
        "sku": "FABLE-TEE-BLK",
        "name": "FABLE Star Tee - Black",
        "description": "Every piece a story - Black colorway.",
        "price": "25.00",
        "stock_quantity": 100,
        "category": "Graphic Tees",
    },
    {
        "sku": "FABLE-TEE-CRM",
        "name": "FABLE Star Tee - Cream",
        "description": "Every piece a story - Cream colorway.",
        "price": "25.00",
        "stock_quantity": 80,
        "category": "Graphic Tees",
    },
    {
        "sku": "FABLE-TEE-GRY",
        "name": "FABLE Star Tee - Grey",
        "description": "Every piece a story - Grey colorway.",
        "price": "25.00",
        "stock_quantity": 60,
        "category": "Graphic Tees",
    },
    {
        "sku": "FABLE-TEE-LBL",
        "name": "FABLE Star Tee - Light Blue",
        "description": "Every piece a story - Light Blue colorway.",
        "price": "25.00",
        "stock_quantity": 40,
        "category": "Graphic Tees",
    },
    {
        "sku": "FABLE-HOOD-BLK",
        "name": "FABLE Star Hoodie - Black",
        "description": "Heavyweight hoodie with embroidered star logo.",
        "price": "55.00",
        "stock_quantity": 30,
        "category": "Hoodies",
    },
    {
        "sku": "FABLE-CAP-BLK",
        "name": "FABLE Star Cap - Black",
        "description": "Embroidered star logo cap.",
        "price": "18.00",
        "stock_quantity": 50,
        "category": "Accessories",
    },
]


async def seed() -> None:
    await init_db()

    async with AsyncSessionLocal() as db:
        # --- Admin user ---------------------------------------------------
        result = await db.execute(select(User).where(User.username == DEFAULT_ADMIN["username"]))
        if result.scalar_one_or_none() is None:
            db.add(
                User(
                    username=DEFAULT_ADMIN["username"],
                    email=DEFAULT_ADMIN["email"],
                    full_name=DEFAULT_ADMIN["full_name"],
                    hashed_password=hash_password(DEFAULT_ADMIN["password"]),
                    role=UserRole.ADMIN,
                )
            )
            print(f"Created admin user '{DEFAULT_ADMIN['username']}' (password: {DEFAULT_ADMIN['password']})")

        # --- Categories -----------------------------------------------------
        result = await db.execute(select(Category))
        existing_categories = {c.name: c for c in result.scalars().all()}

        for name, description in CATEGORY_SEED.items():
            if name not in existing_categories:
                category = Category(name=name, description=description)
                db.add(category)
                existing_categories[name] = category

        await db.commit()

        # Refresh category map (now with IDs assigned)
        result = await db.execute(select(Category))
        category_by_name = {c.name: c for c in result.scalars().all()}

        # --- Products ---------------------------------------------------------
        result = await db.execute(select(Product.sku))
        existing_skus = set(result.scalars().all())

        for item in PRODUCT_SEED:
            if item["sku"] in existing_skus:
                continue
            db.add(
                Product(
                    sku=item["sku"],
                    name=item["name"],
                    description=item["description"],
                    price=item["price"],
                    stock_quantity=item["stock_quantity"],
                    category_id=category_by_name[item["category"]].id,
                )
            )

        await db.commit()
        print("Database seeded successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
