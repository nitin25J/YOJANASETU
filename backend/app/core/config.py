"""Application configuration loaded strictly from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Typed backend settings. Credentials must come from environment or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "YOJANASETU API"
    app_env: str = "development"
    log_level: str = "INFO"

    cors_origins: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "https://yojanasetu-phi.vercel.app"
    )

    # Database (required for /health/database and dataset import)
    database_url: Optional[str] = Field(default=None, repr=False)

    # Optional Supabase API settings (not used in Phase 3 PostgreSQL direct layer)
    supabase_url: Optional[str] = None
    supabase_publishable_key: Optional[str] = Field(default=None, repr=False)

    # Safety toggle preventing accidental fixture imports in production
    allow_test_fixtures_import: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins cleanly."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_configured(self) -> bool:
        """Return True when a non-empty DATABASE_URL is configured."""
        return bool(self.database_url and self.database_url.strip())


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
