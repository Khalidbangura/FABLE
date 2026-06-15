# FABLE Inventory & Order Management API

A FastAPI-based **E-Commerce Inventory API** built for **PROG315 - Object-Oriented
Programming 2** (Semester 4, Limkokwing University of Creative Technology, Sierra
Leone). It implements industry-standard practices for a secure, async, well-documented
REST API backed by PostgreSQL.

**Case study:** the API is modelled around **FABLE**, a Sierra Leonean streetwear
brand ("*Every piece a story*"), to give the project a concrete, real-world inventory
and order-management scenario.

---

## 1. Features

| Requirement (per project brief)        | Implementation                                                                 |
|------------------------------------------|---------------------------------------------------------------------------------|
| Framework                                  | FastAPI                                                                          |
| CRUD operations                            | Categories, Products, Orders, Users                                              |
| Database integration                        | PostgreSQL + SQLAlchemy 2.0 (async ORM)                                          |
| Dependency Injection                         | `Depends(get_db)` for DB sessions throughout                                     |
| Authentication & Authorization                | OAuth2 password flow + JWT, role-based access control (admin / staff / customer) |
| REST standards                                | Predictable `/resource/{id}` routes, correct HTTP verbs & status codes          |
| Automatic documentation                        | Swagger UI (`/docs`) and ReDoc (`/redoc`)                                       |
| Asynchronous programming                       | Fully async DB access; async external API call for currency conversion          |
| Type annotations                                | Python type hints throughout (models, schemas, function signatures)             |
| SDG alignment                                    | SDG 8 - Decent Work & Economic Growth (see [Section 7](#7-sdg-alignment))         |

---

## 2. Tech Stack

- **Framework:** FastAPI
- **Language:** Python 3.11+
- **Database:** PostgreSQL (via `asyncpg`)
- **ORM:** SQLAlchemy 2.0 (async)
- **Validation:** Pydantic v2
- **Auth:** OAuth2 password flow + JWT (`python-jose`), `passlib`/`bcrypt` for hashing
- **HTTP client (async I/O demo):** `httpx`

---

## 3. Project Structure

```
fable-inventory-api/
├── app/
│   ├── main.py            # FastAPI app instance, routers, metadata
│   ├── config.py          # Settings loaded from environment / .env
│   ├── database.py        # Async engine, session factory, get_db dependency
│   ├── models.py          # SQLAlchemy ORM models (User, Category, Product, Order, OrderItem)
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── auth.py             # Password hashing, JWT, RBAC dependencies
│   ├── routers/
│   │   ├── auth_routes.py   # /auth/register, /auth/login, /auth/me
│   │   ├── categories.py     # /categories CRUD
│   │   ├── products.py       # /products CRUD + stock + currency conversion
│   │   ├── orders.py          # /orders CRUD + business logic
│   │   └── users.py            # /users admin management
│   └── services/
│       └── currency.py          # Async external exchange-rate API call
├── tests/
│   └── smoke_test.py              # End-to-end smoke test script
├── seed.py                          # Seeds an admin user + sample FABLE catalogue
├── requirements.txt
├── .env.example                     # Copy to .env and fill in your own values
├── .gitignore
└── LICENSE                            # MIT
```

---

## 4. Data Model (ER Diagram)

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    CATEGORY ||--o{ PRODUCT : contains
    ORDER ||--o{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : "referenced by"

    USER {
        int id
        string username
        string email
        string hashed_password
        enum role
        bool is_active
    }
    CATEGORY {
        int id
        string name
        string description
    }
    PRODUCT {
        int id
        string sku
        string name
        numeric price
        int stock_quantity
        int category_id
    }
    ORDER {
        int id
        int user_id
        enum status
        numeric total_amount
    }
    ORDER_ITEM {
        int id
        int order_id
        int product_id
        int quantity
        numeric unit_price
    }
```

---

## 5. Getting Started

### 5.1 Prerequisites

- Python 3.11+
- PostgreSQL 13+ (running locally or remotely)

### 5.2 Clone & install dependencies

```bash
git clone https://github.com/<your-username>/fable-inventory-api.git
cd fable-inventory-api

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 5.3 Create the database

In `psql` or pgAdmin:

```sql
CREATE DATABASE fable_inventory;
```

### 5.4 Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set:

- `DATABASE_URL` - your PostgreSQL connection string (`postgresql+asyncpg://user:password@host:port/dbname`)
- `SECRET_KEY` - a long random string (e.g. `python -c "import secrets; print(secrets.token_hex(32))"`)

### 5.5 Seed the database (optional but recommended)

This creates tables, an admin user, and a small FABLE product catalogue:

```bash
python -m seed
```

Default admin credentials (change after first login in a real deployment):

| Username | Password    |
|------------|---------------|
| `admin`     | `Admin123!`    |

### 5.6 Run the API

```bash
uvicorn app.main:app --reload
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

### 5.7 Run the smoke test (optional)

With the server running in another terminal:

```bash
python -m tests.smoke_test
```

---

## 6. API Overview

### 6.1 Roles

| Role        | Can do                                                                |
|---------------|--------------------------------------------------------------------|
| `customer`   | Register/login, browse products & categories, place & cancel own orders |
| `staff`        | Everything a customer can, plus manage products/categories, update order status |
| `admin`         | Everything staff can, plus delete categories/products, manage users      |

New registrations via `/auth/register` default to the `customer` role. To create
staff/admin accounts, register normally, then promote the user directly in the
database (e.g. via pgAdmin) by setting `role = 'staff'` or `role = 'admin'`.

### 6.2 Authentication (Swagger UI)

1. `POST /auth/register` to create an account (or use the seeded `admin` user).
2. `POST /auth/login` with `username` and `password` (form data) to receive a JWT.
3. Click **Authorize** in `/docs` and paste the token (Swagger adds the `Bearer ` prefix automatically).

### 6.3 Endpoints

| Method | Endpoint                     | Description                              | Auth required      |
|--------|--------------------------------|----------------------------------------------|---------------------|
| POST   | `/auth/register`                 | Register a new user                            | No                   |
| POST   | `/auth/login`                     | Get a JWT access token                          | No                   |
| GET    | `/auth/me`                         | Get the current user's profile                  | Yes                  |
| GET    | `/categories/`                       | List categories                                  | No                   |
| GET    | `/categories/{id}`                    | Get a category                                    | No                   |
| POST   | `/categories/`                          | Create a category                                  | admin/staff          |
| PUT    | `/categories/{id}`                       | Update a category                                   | admin/staff          |
| DELETE | `/categories/{id}`                        | Delete a category (must be empty)                    | admin                  |
| GET    | `/products/`                                | List products (filter by `category_id`, `search`)     | No                     |
| GET    | `/products/{id}`                             | Get a product                                            | No                     |
| GET    | `/products/{id}/price?currency=USD`           | Convert price to another currency (async, live API)   | No                     |
| POST   | `/products/`                                    | Create a product                                          | admin/staff             |
| PUT    | `/products/{id}`                                 | Update a product                                            | admin/staff             |
| PATCH  | `/products/{id}/stock`                            | Adjust stock quantity                                         | admin/staff             |
| DELETE | `/products/{id}`                                   | Delete a product (must have no order history)                  | admin                     |
| GET    | `/orders/`                                            | List orders (own orders for customers, all for staff/admin)       | Yes                       |
| GET    | `/orders/{id}`                                          | Get an order                                                          | Yes (owner/staff/admin)    |
| POST   | `/orders/`                                                | Place an order (validates & decrements stock)                          | Yes                         |
| PATCH  | `/orders/{id}/status`                                       | Update order status (cancelling restocks items)                          | admin/staff                  |
| DELETE | `/orders/{id}`                                                | Cancel/delete an order                                                       | owner (pending only) / staff / admin |
| GET    | `/users/`                                                        | List users                                                                     | admin                          |
| GET    | `/users/{id}`                                                       | Get a user                                                                       | admin                          |
| PATCH  | `/users/{id}/deactivate`                                              | Deactivate a user                                                                  | admin                          |

All list endpoints support `skip` and `limit` query parameters for pagination.

---

## 7. SDG Alignment

**Primary SDG: 8 - Decent Work and Economic Growth** (Target 8.3 - *"promote
development-oriented policies that support... entrepreneurship... and encourage
the formalisation and growth of micro-, small- and medium-sized enterprises"*).

Many small Sierra Leonean businesses - including creative/streetwear brands like
FABLE - manage stock and sales using spreadsheets, notebooks, or messaging apps.
This makes it difficult to track inventory accurately, fulfil orders reliably, or
present organised financial records when seeking loans or partnerships.

This API gives such a business a **free, open-source, self-hostable backend** to:

- maintain an accurate, real-time view of stock levels across product variants
  (e.g. FABLE's four colorways: Black, Cream, Grey, Light Blue),
- record orders and automatically adjust stock, reducing manual errors,
- support role-based staff accounts as the business grows beyond a single owner,
- (via the currency-conversion endpoint) quote prices to international customers
  buying in USD/EUR/GBP, supporting export-oriented growth.

**Secondary SDG: 9 - Industry, Innovation and Infrastructure** (Target 9.3 -
improving small enterprises' access to digital tools and integration into
markets/value chains).

---

## 8. Collaborative Development (GitHub)

- Open-source license: **MIT** (see [`LICENSE`](./LICENSE)).
- Use GitHub **Issues** to track tasks/bugs and **Pull Requests** for code review,
  referencing the issue each PR closes (e.g. `Closes #4`).
- Create a feature branch per task (e.g. `feature/orders-endpoint`) and merge via PR
  rather than committing directly to `main`.
- Add your lecturer as a repository collaborator.

---

## 9. Future Improvements

- Alembic migrations for schema versioning.
- Refresh tokens / token revocation.
- Pagination metadata (total counts) and rate limiting.
- Caching of category/product lists (e.g. with Redis) for scalability.

---

## License

This project is licensed under the [MIT License](./LICENSE).
