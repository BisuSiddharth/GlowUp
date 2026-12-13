"""Cleaning: turn messy raw strings into typed, consistent frames.

Every cleaner returns ``(clean, rejects)``. Bad rows are quarantined with a reason instead of
being silently dropped: "reject, don't delete".
"""

from __future__ import annotations

import pandas as pd

COUNTRY_ALIASES = {
    "us": "US",
    "usa": "US",
    "u.s.": "US",
    "united states": "US",
    "united states of america": "US",
    "uk": "GB",
    "gb": "GB",
    "united kingdom": "GB",
    "great britain": "GB",
    "england": "GB",
    "in": "IN",
    "india": "IN",
    "bharat": "IN",
    "de": "DE",
    "germany": "DE",
    "deutschland": "DE",
    "fr": "FR",
    "france": "FR",
    "ca": "CA",
    "canada": "CA",
    "au": "AU",
    "australia": "AU",
    "br": "BR",
    "brazil": "BR",
    "brasil": "BR",
    "jp": "JP",
    "japan": "JP",
    "sg": "SG",
    "singapore": "SG",
}

CHANNEL_ALIASES = {
    "web": "web",
    "website": "web",
    "online": "web",
    "www": "web",
    "mobile": "mobile",
    "app": "mobile",
    "ios": "mobile",
    "android": "mobile",
    "store": "store",
    "in-store": "store",
    "retail": "store",
    "pos": "store",
    "marketplace": "marketplace",
    "amazon": "marketplace",
    "market": "marketplace",
}

VALID_CURRENCIES = {"USD", "EUR", "GBP", "INR"}


def parse_dates(series: pd.Series) -> pd.Series:
    """TIL: format='mixed' parses several date styles in one column; leftovers become NaT."""
    return pd.to_datetime(series, format="mixed", errors="coerce")


def normalize_country(series: pd.Series) -> pd.Series:
    key = series.astype("string").str.strip().str.lower()
    return key.map(COUNTRY_ALIASES).astype("string")


def normalize_channel(series: pd.Series) -> pd.Series:
    key = series.astype("string").str.strip().str.lower()
    return key.map(CHANNEL_ALIASES).astype("string")


def to_number(series: pd.Series) -> pd.Series:
    """'$1,299.50' -> 1299.5. Unparseable -> NaN."""
    cleaned = series.astype("string").str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_discount(series: pd.Series) -> pd.Series:
    """Accepts 0.1, 10, '10%'. Returns a fraction between 0 and 1 (blank -> 0)."""
    s = series.astype("string").str.strip()
    is_pct = s.str.endswith("%").fillna(False).astype(bool)
    # float64 (not nullable Int64) so dividing by 100 never hits an unsafe int cast
    num = pd.to_numeric(s.str.replace("%", "", regex=False), errors="coerce").astype("float64")
    num = num.where(~is_pct, num / 100)
    num = num.where(~((num > 1) & ~is_pct), num / 100)
    return num.fillna(0.0)


def _split(df: pd.DataFrame, reason: pd.Series, label: str, rejects: list) -> pd.DataFrame:
    """Move rows where ``reason`` is True into rejects (once); return the remaining rows."""
    reason = reason.fillna(True)
    if reason.any():
        bad = df[reason].copy()
        bad["reject_reason"] = label
        rejects.append(bad)
    return df[~reason]


def _finish(clean: pd.DataFrame, rejects: list, raw_cols: list[str]):
    rej = (
        pd.concat(rejects, ignore_index=True)
        if rejects
        else pd.DataFrame(columns=raw_cols + ["reject_reason"])
    )
    return clean.reset_index(drop=True), rej


def clean_customers(raw: pd.DataFrame, today: pd.Timestamp | None = None):
    today = today or pd.Timestamp.today().normalize()
    raw_cols = list(raw.columns)
    df = raw.copy()
    rejects: list[pd.DataFrame] = []

    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce").astype("Int64")
    df = _split(df, df["customer_id"].isna(), "missing_customer_id", rejects)

    df["name"] = df["name"].astype("string").str.strip().str.title()
    df["email"] = df["email"].astype("string").str.strip().str.lower()
    df["country_code"] = normalize_country(df["country"])
    df["signup_date"] = parse_dates(df["signup_date"])

    df = _split(df, df["country_code"].isna(), "unknown_country", rejects)
    df = _split(
        df, df["signup_date"].isna() | (df["signup_date"] > today), "bad_signup_date", rejects
    )
    df = _split(df, df.duplicated("customer_id", keep="first"), "duplicate_customer", rejects)

    clean = df[["customer_id", "name", "email", "country_code", "signup_date"]]
    return _finish(clean, rejects, raw_cols)


def clean_orders(raw: pd.DataFrame, today: pd.Timestamp | None = None):
    today = today or pd.Timestamp.today().normalize()
    raw_cols = list(raw.columns)
    df = raw.copy()
    rejects: list[pd.DataFrame] = []

    for col in ("order_id", "line_no", "customer_id", "product_id"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df = _split(
        df,
        df[["order_id", "line_no", "customer_id", "product_id"]].isna().any(axis=1),
        "missing_key",
        rejects,
    )

    df["order_date"] = parse_dates(df["order_date"])
    df = _split(df, df["order_date"].isna() | (df["order_date"] > today), "bad_order_date", rejects)

    df["quantity"] = to_number(df["quantity"]).astype("Int64")
    df["unit_price"] = to_number(df["unit_price"])
    df = _split(df, df["quantity"].isna() | (df["quantity"] <= 0), "bad_quantity", rejects)
    df = _split(df, df["unit_price"].isna() | (df["unit_price"] < 0), "bad_price", rejects)

    df["discount"] = parse_discount(df["discount"])
    df["currency"] = df["currency"].astype("string").str.strip().str.upper()
    df = _split(df, ~df["currency"].isin(VALID_CURRENCIES), "bad_currency", rejects)

    df["channel"] = normalize_channel(df["channel"])
    df = _split(df, df["channel"].isna(), "unknown_channel", rejects)

    # Stuck -> Solved: appending duplicated rows doubled revenue. Dedupe on the business key.
    df = _split(df, df.duplicated(["order_id", "line_no"], keep="first"), "duplicate_line", rejects)

    cols = [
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
    ]
    return _finish(df[cols], rejects, raw_cols)


def clean_products(records: list[dict]):
    """API shape -> product dimension frame."""
    df = pd.DataFrame(records)
    out = pd.DataFrame(
        {
            "product_id": pd.to_numeric(df["id"], errors="coerce").astype("Int64"),
            "title": df["title"].astype("string").str.strip(),
            "category": df["category"].astype("string").str.strip().str.title(),
            "brand": (
                df["brand"].astype("string")
                if "brand" in df
                else pd.Series(pd.NA, index=df.index, dtype="string")
            ),
            "list_price": to_number(df["price"]),
        }
    )
    out = out.dropna(subset=["product_id"]).drop_duplicates("product_id").reset_index(drop=True)
    return out


def clean_regions(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["country_code"] = df["country_code"].astype("string").str.strip().str.upper()
    for col in ("country_name", "region", "sub_region"):
        df[col] = df[col].astype("string").str.strip()
    return df.dropna(subset=["country_code"]).drop_duplicates("country_code").reset_index(drop=True)
