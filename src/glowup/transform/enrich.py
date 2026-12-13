"""Enrichment: join references, normalize currency, derive revenue."""

from __future__ import annotations

import pandas as pd


def daily_fx(fx: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Rates per currency on every calendar day (USD = 1.0).

    Stuck -> Solved: weekend orders had no rate because APIs publish business days only.
    Reindex to a full calendar and forward-fill (back-fill covers the very first days).
    """
    days = pd.date_range(start, end, freq="D")
    frames = []
    for currency, grp in fx.groupby("currency"):
        s = grp.set_index("rate_date")["rate"].sort_index()
        s = s[~s.index.duplicated(keep="last")]
        s = s.reindex(s.index.union(days)).ffill().bfill().reindex(days)
        frames.append(pd.DataFrame({"rate_date": days, "currency": currency, "fx_rate": s.values}))
    usd = pd.DataFrame({"rate_date": days, "currency": "USD", "fx_rate": 1.0})
    return pd.concat([usd, *frames], ignore_index=True)


def enrich_orders(
    orders: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    fx: pd.DataFrame,
):
    """Return (enriched, rejects). Rejects: unknown customer/product or no FX rate."""
    rejects: list[pd.DataFrame] = []
    df = orders.copy()

    def quarantine(mask: pd.Series, label: str) -> None:
        nonlocal df
        if mask.any():
            bad = df[mask].copy()
            bad["reject_reason"] = label
            rejects.append(bad)
        df = df[~mask]

    quarantine(~df["customer_id"].isin(customers["customer_id"]), "unknown_customer")
    quarantine(~df["product_id"].isin(products["product_id"]), "unknown_product")

    if df.empty:
        return df.assign(revenue_local=[], fx_rate=[], revenue_usd=[]), _concat(rejects)

    rates = daily_fx(fx, df["order_date"].min(), df["order_date"].max())
    df = df.merge(
        rates.rename(columns={"rate_date": "order_date"}),
        on=["order_date", "currency"],
        how="left",
    )
    quarantine(df["fx_rate"].isna(), "no_fx_rate")

    df["revenue_local"] = (df["quantity"] * df["unit_price"] * (1 - df["discount"])).round(2)
    # Rates are "units of currency per 1 USD", so USD = local / rate.
    df["revenue_usd"] = (df["revenue_local"] / df["fx_rate"]).round(2)
    return df.reset_index(drop=True), _concat(rejects)


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
