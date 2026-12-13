import pandas as pd
import pytest

from glowup.transform import clean


def test_parse_dates_handles_mixed_formats_and_garbage():
    s = pd.Series(["2024-03-15", "03/16/2024", "17 Mar 2024", "2024/03/18", "not a date", None])
    out = clean.parse_dates(s)
    assert out.iloc[:4].tolist() == list(
        pd.to_datetime(["2024-03-15", "2024-03-16", "2024-03-17", "2024-03-18"])
    )
    assert out.iloc[4:].isna().all()


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("USA", "US"),
        ("  united states ", "US"),
        ("UK", "GB"),
        ("india", "IN"),
        ("Atlantis", None),
    ],
)
def test_normalize_country(raw, expected):
    out = clean.normalize_country(pd.Series([raw])).iloc[0]
    assert (pd.isna(out) and expected is None) or out == expected


def test_to_number_strips_currency_symbols():
    out = clean.to_number(pd.Series(["$1,299.50", "12", "abc", None]))
    assert out.iloc[0] == 1299.5 and out.iloc[1] == 12
    assert out.iloc[2:].isna().all()


def test_parse_discount_variants():
    out = clean.parse_discount(pd.Series(["0.1", "10%", "15", "", None, "0"]))
    assert out.tolist() == pytest.approx([0.1, 0.1, 0.15, 0.0, 0.0, 0.0])


def _orders(**overrides):
    base = {
        "order_id": "1",
        "line_no": "1",
        "order_date": "2024-05-01",
        "customer_id": "7",
        "product_id": "3",
        "channel": "Web",
        "quantity": "2",
        "unit_price": "$10.00",
        "discount": "10%",
        "currency": "usd",
    }
    return pd.DataFrame([{**base, **overrides}])


def test_clean_orders_happy_path(today):
    clean_df, rejects = clean.clean_orders(_orders(), today)
    assert rejects.empty
    row = clean_df.iloc[0]
    assert row["channel"] == "web" and row["currency"] == "USD"
    assert row["discount"] == pytest.approx(0.1) and row["quantity"] == 2


@pytest.mark.parametrize(
    "override,reason",
    [
        ({"order_date": "not a date"}, "bad_order_date"),
        ({"order_date": "2031-01-01"}, "bad_order_date"),
        ({"quantity": "-2"}, "bad_quantity"),
        ({"unit_price": "abc"}, "bad_price"),
        ({"currency": "XYZ"}, "bad_currency"),
        ({"channel": "carrier pigeon"}, "unknown_channel"),
        ({"customer_id": None}, "missing_key"),
    ],
)
def test_clean_orders_quarantines_bad_rows(today, override, reason):
    clean_df, rejects = clean.clean_orders(_orders(**override), today)
    assert clean_df.empty
    assert rejects["reject_reason"].tolist() == [reason]


def test_clean_orders_dedupes_on_business_key(today):
    df = pd.concat([_orders(), _orders()], ignore_index=True)
    clean_df, rejects = clean.clean_orders(df, today)
    assert len(clean_df) == 1
    assert rejects["reject_reason"].tolist() == ["duplicate_line"]


def test_clean_customers(today):
    raw = pd.DataFrame(
        [
            {
                "customer_id": "1",
                "name": "  aarav SHARMA ",
                "email": "A@X.COM",
                "country": "India",
                "signup_date": "01/15/2024",
            },
            {
                "customer_id": "1",
                "name": "dup",
                "email": "d@x.com",
                "country": "IN",
                "signup_date": "2024-01-15",
            },
            {
                "customer_id": None,
                "name": "ghost",
                "email": "g@x.com",
                "country": "US",
                "signup_date": "2024-01-01",
            },
            {
                "customer_id": "2",
                "name": "lost",
                "email": "l@x.com",
                "country": "Atlantis",
                "signup_date": "2024-01-01",
            },
        ]
    )
    clean_df, rejects = clean.clean_customers(raw, today)
    assert clean_df.iloc[0]["name"] == "Aarav Sharma"
    assert clean_df.iloc[0]["email"] == "a@x.com"
    assert clean_df.iloc[0]["country_code"] == "IN"
    assert sorted(rejects["reject_reason"]) == [
        "duplicate_customer",
        "missing_customer_id",
        "unknown_country",
    ]
