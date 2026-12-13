"""Cached SQL queries for the dashboard.

Stuck -> Solved: Streamlit reruns the script on every click, so queries fired constantly.
@st.cache_data(ttl=600) makes filter changes feel instant.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
from sqlalchemy import text

from glowup.config import get_settings
from glowup.load.staging import get_engine


@st.cache_resource
def engine():
    return get_engine(get_settings())


def _query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


@st.cache_data(ttl=600)
def filter_options() -> dict:
    return {
        "dates": _query(
            "SELECT MIN(full_date) lo, MAX(full_date) hi FROM warehouse.fact_sales f "
            "JOIN warehouse.dim_date d USING (date_key)"
        )
        .iloc[0]
        .to_dict(),
        "regions": _query("SELECT DISTINCT region FROM warehouse.dim_region ORDER BY 1")[
            "region"
        ].tolist(),
        "categories": _query("SELECT DISTINCT category FROM warehouse.dim_product ORDER BY 1")[
            "category"
        ].tolist(),
        "channels": _query("SELECT channel_name FROM warehouse.dim_channel ORDER BY 1")[
            "channel_name"
        ].tolist(),
    }


_BASE = """
FROM warehouse.fact_sales f
JOIN warehouse.dim_date d     USING (date_key)
JOIN warehouse.dim_product p  USING (product_key)
JOIN warehouse.dim_channel ch USING (channel_key)
LEFT JOIN warehouse.dim_region r USING (region_key)
WHERE d.full_date BETWEEN :start AND :end
  AND r.region = ANY(:regions)
  AND p.category = ANY(:categories)
  AND ch.channel_name = ANY(:channels)
"""


def _params(f: dict) -> dict:
    return {
        "start": f["start"],
        "end": f["end"],
        "regions": f["regions"],
        "categories": f["categories"],
        "channels": f["channels"],
    }


@st.cache_data(ttl=600)
def kpis(f: dict) -> dict:
    row = _query(
        f"""
        SELECT COALESCE(SUM(f.revenue_usd), 0) AS revenue,
               COUNT(DISTINCT f.order_id)       AS orders,
               COUNT(DISTINCT f.customer_key)   AS customers
        {_BASE}""",
        _params(f),
    ).iloc[0]
    orders = int(row["orders"])
    return {
        "revenue": float(row["revenue"]),
        "orders": orders,
        "customers": int(row["customers"]),
        "aov": float(row["revenue"]) / orders if orders else 0.0,
    }


@st.cache_data(ttl=600)
def monthly_revenue(f: dict) -> pd.DataFrame:
    return _query(
        f"""
        SELECT DATE_TRUNC('month', d.full_date)::DATE AS month, SUM(f.revenue_usd) AS revenue_usd
        {_BASE} GROUP BY 1 ORDER BY 1""",
        _params(f),
    )


@st.cache_data(ttl=600)
def top_products(f: dict, limit: int = 10) -> pd.DataFrame:
    return _query(
        f"""
        SELECT p.title, p.category, SUM(f.revenue_usd) AS revenue_usd, SUM(f.quantity) AS units
        {_BASE} GROUP BY p.title, p.category ORDER BY revenue_usd DESC LIMIT {int(limit)}""",
        _params(f),
    )


@st.cache_data(ttl=600)
def revenue_by_category(f: dict) -> pd.DataFrame:
    return _query(
        f"""
        SELECT p.category, SUM(f.revenue_usd) AS revenue_usd
        {_BASE} GROUP BY 1 ORDER BY 2 DESC""",
        _params(f),
    )


@st.cache_data(ttl=600)
def regional(f: dict) -> pd.DataFrame:
    return _query(
        f"""
        SELECT r.region, r.country_code, r.country_name,
               SUM(f.revenue_usd) AS revenue_usd,
               COUNT(DISTINCT f.order_id) AS orders,
               ROUND(SUM(f.revenue_usd)
                      / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_order_value
        {_BASE} GROUP BY r.region, r.country_code, r.country_name ORDER BY revenue_usd DESC""",
        _params(f),
    )


@st.cache_data(ttl=600)
def cohorts() -> pd.DataFrame:
    return _query("SELECT * FROM warehouse.vw_customer_cohorts ORDER BY 1, 2")
