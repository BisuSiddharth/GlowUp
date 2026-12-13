"""Staging -> warehouse (idempotent upserts live in sql/05_load_warehouse.sql)."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from glowup.load.staging import run_sql_file
from glowup.utils.logging import get_logger

log = get_logger(__name__)


def load_warehouse(engine: Engine) -> dict[str, int]:
    run_sql_file(engine, "05_load_warehouse.sql")
    with engine.connect() as conn:
        counts = {
            t: conn.execute(text(f"SELECT COUNT(*) FROM warehouse.{t}")).scalar_one()
            for t in ("fact_sales", "dim_customer", "dim_product", "dim_region", "dim_channel")
        }
    log.info("Warehouse row counts: %s", counts)
    return counts
