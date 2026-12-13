import pandas as pd
import pytest

from glowup.transform import enrich


def _fx():
    # Friday 2024-05-03 only: no weekend rates, like the real API.
    return pd.DataFrame(
        {
            "rate_date": pd.to_datetime(["2024-05-03", "2024-05-03"]),
            "currency": ["EUR", "INR"],
            "rate": [0.9, 80.0],
        }
    )


def test_daily_fx_forward_fills_weekends():
    rates = enrich.daily_fx(_fx(), pd.Timestamp("2024-05-03"), pd.Timestamp("2024-05-05"))
    sunday_eur = rates[(rates.currency == "EUR") & (rates.rate_date == "2024-05-05")]
    assert sunday_eur["fx_rate"].iloc[0] == 0.9
    assert (rates[rates.currency == "USD"]["fx_rate"] == 1.0).all()


def test_enrich_orders_converts_to_usd_and_quarantines_unknowns():
    orders = pd.DataFrame(
        {
            "order_id": [1, 2, 3],
            "line_no": [1, 1, 1],
            "order_date": pd.to_datetime(["2024-05-04", "2024-05-04", "2024-05-04"]),  # Saturday
            "customer_id": [10, 10, 99],
            "product_id": [1, 1, 1],
            "channel": ["web"] * 3,
            "quantity": [2, 1, 1],
            "unit_price": [90.0, 80.0, 5.0],
            "discount": [0.5, 0.0, 0.0],
            "currency": ["EUR", "INR", "EUR"],
        }
    )
    customers = pd.DataFrame({"customer_id": [10]})
    products = pd.DataFrame({"product_id": [1]})
    out, rejects = enrich.enrich_orders(orders, customers, products, _fx())

    assert rejects["reject_reason"].tolist() == ["unknown_customer"]
    eur = out[out.order_id == 1].iloc[0]
    assert eur["revenue_local"] == pytest.approx(90.0)  # 2 * 90 * 0.5
    assert eur["revenue_usd"] == pytest.approx(100.0)  # 90 / 0.9
    inr = out[out.order_id == 2].iloc[0]
    assert inr["revenue_usd"] == pytest.approx(1.0)  # 80 / 80
