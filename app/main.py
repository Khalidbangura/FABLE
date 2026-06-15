"""
FABLE Inventory & Order Management API
=========================================

Entry point for the FastAPI application.

Run locally with:
    uvicorn app.main:app --reload

Access the app:
    Frontend UI  -> http://127.0.0.1:8000/
    Swagger UI   -> http://127.0.0.1:8000/docs
    ReDoc        -> http://127.0.0.1:8000/redoc
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routers import auth_routes, categories, orders, products, users

tags_metadata = [
    {"name": "Authentication", "description": "Register, log in (OAuth2/JWT), and inspect the current user."},
    {"name": "Categories",     "description": "Manage product categories."},
    {"name": "Products",       "description": "Manage product inventory, including stock levels and currency conversion."},
    {"name": "Orders",         "description": "Place and manage customer orders."},
    {"name": "Users",          "description": "Admin-only user management."},
]

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "A FastAPI-based inventory and order management system, built for "
        "PROG315 (Object-Oriented Programming 2) at Limkokwing University "
        "of Creative Technology, Sierra Leone.\n\n"
        "**Case study:** FABLE, a Sierra Leonean streetwear brand "
        "(\"Every piece a story\"), uses this API to manage its product "
        "catalogue (graphic tees, hoodies, accessories), stock levels, "
        "and customer orders.\n\n"
        "**SDG alignment:** SDG 8 - Decent Work and Economic Growth "
        "(Target 8.3: support the formalization and growth of "
        "micro/small/medium enterprises through digital tooling)."
    ),
    version=settings.app_version,
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────────────
# Allows the frontend (served on port 8000 or opened as a local file) to call
# the API without browser same-origin errors.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routers ───────────────────────────────────────────────────────────────
app.include_router(auth_routes.router)
app.include_router(categories.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(users.router)

# ── Static files (frontend dashboard) ────────────────────────────────────────
# Serves everything inside /static/ at /static/...
# The root "/" route below serves index.html directly so the dashboard
# opens automatically when you visit http://127.0.0.1:8000/
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the FABLE dashboard frontend."""
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {
        "message": f"Welcome to the {settings.app_name}",
        "docs":    "/docs",
        "redoc":   "/redoc",
    }


@app.get("/api", tags=["Root"], summary="API status check")
async def api_root() -> dict:
    return {
        "message": f"Welcome to the {settings.app_name}",
        "docs":    "/docs",
        "redoc":   "/redoc",
        "frontend": "/",
    }
