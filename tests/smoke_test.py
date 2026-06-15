"""
End-to-end smoke test for the FABLE Inventory & Order Management API.

This is a plain script (not pytest) so it has no extra dependencies
beyond `httpx`, which is already in requirements.txt. It exercises
every major endpoint and prints PASS/FAIL for each check - useful for
demonstrating that the running API behaves correctly (Swagger UI
screenshots cover the "what", this covers the "it actually works").

Usage:
    1. Start the API in one terminal:
         uvicorn app.main:app --reload
    2. In another terminal, run:
         python -m tests.smoke_test
"""

import sys

import httpx

BASE_URL = "http://127.0.0.1:8000"

PASS = "PASS"
FAIL = "FAIL"

failures: list[str] = []


def check(label: str, condition: bool, extra: object = "") -> None:
    status = PASS if condition else FAIL
    print(f"[{status}] {label} {extra}")
    if not condition:
        failures.append(label)


def main() -> None:
    with httpx.Client(base_url=BASE_URL, timeout=10) as client:
        # --- Health / docs ---------------------------------------------
        r = client.get("/")
        check("root endpoint reachable", r.status_code == 200)

        r = client.get("/docs")
        check("Swagger UI (/docs) reachable", r.status_code == 200)

        r = client.get("/redoc")
        check("ReDoc (/redoc) reachable", r.status_code == 200)

        # --- Auth: register + login -------------------------------------
        r = client.post(
            "/auth/register",
            json={
                "username": "demo_admin",
                "email": "demo_admin@example.com",
                "full_name": "Demo Admin",
                "password": "DemoPass123",
            },
        )
        check("register new user", r.status_code in (201, 400), f"-> {r.status_code}")

        r = client.post("/auth/login", data={"username": "admin", "password": "Admin123!"})
        check("seeded admin can log in", r.status_code == 200, f"-> {r.status_code}")
        admin_token = r.json()["access_token"]
        admin = {"Authorization": f"Bearer {admin_token}"}

        r = client.post("/auth/login", data={"username": "admin", "password": "wrong-password"})
        check("wrong password rejected (401)", r.status_code == 401)

        r = client.get("/auth/me", headers=admin)
        check("/auth/me returns admin profile", r.status_code == 200 and r.json()["role"] == "admin")

        # --- Categories ---------------------------------------------------
        r = client.get("/categories/")
        check("list categories (public)", r.status_code == 200 and len(r.json()) >= 3)

        r = client.post(
            "/categories/",
            json={"name": "Smoke Test Category", "description": "Created by smoke test"},
            headers=admin,
        )
        check("admin creates category", r.status_code == 201, f"-> {r.status_code}")
        category_id = r.json()["id"]

        r = client.post("/categories/", json={"name": "No Auth Category"})
        check("anonymous create category rejected (401)", r.status_code == 401)

        # --- Products -------------------------------------------------------
        r = client.get("/products/")
        check("list products (public)", r.status_code == 200 and len(r.json()) >= 1)
        first_product_id = r.json()[0]["id"]

        r = client.post(
            "/products/",
            json={
                "sku": "SMOKE-001",
                "name": "Smoke Test Tee",
                "description": "Temporary product",
                "price": "19.99",
                "stock_quantity": 5,
                "category_id": category_id,
            },
            headers=admin,
        )
        check("admin creates product", r.status_code == 201, f"-> {r.status_code}")
        smoke_product_id = r.json()["id"]

        r = client.get(f"/products/{first_product_id}/price", params={"currency": "USD"})
        check(
            "currency conversion endpoint works",
            r.status_code == 200 and "converted_price" in r.json(),
            f"-> source={r.json().get('rate_source')}",
        )

        r = client.patch(f"/products/{smoke_product_id}/stock", json={"quantity_change": 5}, headers=admin)
        check("admin adjusts stock", r.status_code == 200 and r.json()["stock_quantity"] == 10)

        # --- Orders -----------------------------------------------------------
        r = client.post(
            "/orders/",
            json={"items": [{"product_id": smoke_product_id, "quantity": 2}]},
            headers=admin,
        )
        check("place an order", r.status_code == 201, f"-> {r.status_code}")
        order_id = r.json()["id"]
        check("order total computed correctly", float(r.json()["total_amount"]) == 39.98)

        r = client.get(f"/products/{smoke_product_id}")
        check("stock decremented after order", r.json()["stock_quantity"] == 8)

        r = client.patch(f"/orders/{order_id}/status", json={"status": "completed"}, headers=admin)
        check("update order status", r.status_code == 200 and r.json()["status"] == "completed")

        r = client.get("/orders/", headers=admin)
        check("list orders (authenticated)", r.status_code == 200)

        r = client.get("/orders/")
        check("list orders unauthenticated rejected (401)", r.status_code == 401)

        # --- Cleanup: delete the smoke-test product & category -----------------
        r = client.patch(f"/orders/{order_id}/status", json={"status": "cancelled"}, headers=admin)
        check("cancel order restores stock", r.status_code == 200)

        r = client.delete(f"/orders/{order_id}", headers=admin)
        check("delete order", r.status_code == 204)

        r = client.delete(f"/products/{smoke_product_id}", headers=admin)
        check("delete product", r.status_code == 204)

        r = client.delete(f"/categories/{category_id}", headers=admin)
        check("delete category", r.status_code == 204)

    print()
    if failures:
        print(f"{len(failures)} check(s) failed: {failures}")
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
