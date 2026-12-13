"""Settings loaded from environment variables (.env supported)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    postgres_host: str = field(default_factory=lambda: _env("POSTGRES_HOST", "localhost"))
    postgres_port: int = field(default_factory=lambda: int(_env("POSTGRES_PORT", "5432")))
    postgres_db: str = field(default_factory=lambda: _env("POSTGRES_DB", "glowup_dw"))
    postgres_user: str = field(default_factory=lambda: _env("POSTGRES_USER", "glowup_user"))
    postgres_password: str = field(default_factory=lambda: _env("POSTGRES_PASSWORD", "change_me"))
    products_api_url: str = field(
        default_factory=lambda: _env("PRODUCTS_API_URL", "https://fakestoreapi.com")
    )
    fx_api_url: str = field(
        default_factory=lambda: _env("FX_API_URL", "https://api.frankfurter.app")
    )
    raw_data_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / _env("RAW_DATA_DIR", "data/raw")
    )
    processed_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "processed")
    sample_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "sample")
    log_level: str = field(default_factory=lambda: _env("LOG_LEVEL", "INFO"))

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


def get_settings() -> Settings:
    return Settings()
