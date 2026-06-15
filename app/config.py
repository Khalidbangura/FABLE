"""
Application configuration.

Settings are loaded from environment variables / a `.env` file using
pydantic-settings. This keeps secrets (DB credentials, JWT secret key)
out of source code, per the project's security requirements.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Database -----------------------------------------------------
    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/fable_inventory"
    )

    # --- Auth / JWT -----------------------------------------------------
    secret_key: str = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # --- App metadata -----------------------------------------------------
    app_name: str = "FABLE Inventory & Order Management API"
    app_version: str = "1.0.0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
