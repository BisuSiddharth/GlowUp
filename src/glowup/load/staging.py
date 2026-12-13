"""Database helpers + staging loads (truncate and reload, so reruns are clean)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from glowup.config import SQL_DIR, Settings
from glowup.utils.logging import get_logger

log = get_logger(__name__)

SCHEMA_FILES = (
    "01_schemas.sql",
    "02_staging_tables.sql",
    "03_warehouse_tables.sql",
    "04_views.sql",
)

STAGING_TABLES = {
    "stg_regions": ["country_code", "country_name", "region", "sub_region"],
    "stg_customers": ["customer_id", "name", "email", "country_code", "signup_date"],
    "stg_products": ["product_id", "title", "category", "brand", "list_price"],
    "stg_orders": [
        "order_id",
        "line_no",
        "order_date",
        "customer_id",
        "product_id",
        "channel",
        "quantity",
        "unit_price",
        "discount",
        "currency",
        "revenue_local",
        "fx_rate",
        "revenue_usd",
    ],
}


def get_engine(settings: Settings) -> Engine:
    return create_engine(settings.database_url, pool_pre_ping=True)


def run_sql_file(engine: Engine, name: str) -> None:
    sql = Path(SQL_DIR / name).read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)
    log.info("Ran %s", name)


def init_db(engine: Engine) -> None:
    for name in SCHEMA_FILES:
        run_sql_file(engine, name)


def load_staging(engine: Engine, frames: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Replace the contents of each staging table inside one transaction."""
    counts: dict[str, int] = {}
    with engine.begin() as conn:
        for table, cols in STAGING_TABLES.items():
            df = frames[table][cols].copy()
            # Nullable pandas dtypes -> plain objects so the driver sees None, not pd.NA.
            df = df.astype(object).where(df.notna(), None)
            conn.execute(text(f"TRUNCATE staging.{table}"))
            df.to_sql(
                table,
                conn,
                schema="staging",
                if_exists="append",
                index=False,
                method="multi",
                chunksize=1000,
            )
            counts[table] = len(df)
            log.info("Staged %s: %d rows", table, len(df))
    return counts
