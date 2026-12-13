"""Pandera schemas: the contract each cleaned frame must satisfy before loading."""

from __future__ import annotations

import pandas as pd

try:  # pandera >= 0.24
    import pandera.pandas as pa
except ImportError:  # pragma: no cover
    import pandera as pa

from glowup.transform.clean import VALID_CURRENCIES

CHANNELS = ["web", "mobile", "store", "marketplace"]

orders_schema = pa.DataFrameSchema(
    {
        "order_id": pa.Column("Int64", nullable=False),
        "line_no": pa.Column("Int64", pa.Check.ge(1)),
        "order_date": pa.Column("datetime64[ns]", nullable=False),
        "customer_id": pa.Column("Int64"),
        "product_id": pa.Column("Int64"),
        "channel": pa.Column("string", pa.Check.isin(CHANNELS)),
        "quantity": pa.Column("Int64", pa.Check.gt(0)),
        "unit_price": pa.Column(float, pa.Check.ge(0)),
        "discount": pa.Column(float, pa.Check.in_range(0, 1)),
        "currency": pa.Column("string", pa.Check.isin(sorted(VALID_CURRENCIES))),
        "revenue_local": pa.Column(float, pa.Check.ge(0)),
        "fx_rate": pa.Column(float, pa.Check.gt(0)),
        "revenue_usd": pa.Column(float, pa.Check.ge(0)),
    },
    unique=["order_id", "line_no"],
    coerce=True,
    strict=False,
)

customers_schema = pa.DataFrameSchema(
    {
        "customer_id": pa.Column("Int64", nullable=False, unique=True),
        "country_code": pa.Column("string", pa.Check.str_length(2, 2)),
        "signup_date": pa.Column("datetime64[ns]"),
    },
    coerce=True,
    strict=False,
)

products_schema = pa.DataFrameSchema(
    {
        "product_id": pa.Column("Int64", nullable=False, unique=True),
        "title": pa.Column("string"),
        "list_price": pa.Column(float, pa.Check.ge(0)),
    },
    coerce=True,
    strict=False,
)


def validate(df: pd.DataFrame, schema: pa.DataFrameSchema) -> pd.DataFrame:
    """TIL: lazy=True reports *every* failure at once instead of stopping at the first."""
    return schema.validate(df, lazy=True)
