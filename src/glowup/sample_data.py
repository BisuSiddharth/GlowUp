"""Generate a deliberately messy, reproducible sample dataset (so the repo runs offline).

The mess is intentional: mixed date formats, country/channel aliases, '$1,234.50' prices,
duplicates, impossible quantities, unknown customers, weekend-less FX rates.
"""

from __future__ import annotations

import json
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

COUNTRIES = {  # code: (name, region, sub_region, currency, weight)
    "US": ("United States", "Americas", "Northern America", "USD", 30),
    "CA": ("Canada", "Americas", "Northern America", "USD", 6),
    "BR": ("Brazil", "Americas", "South America", "USD", 5),
    "GB": ("United Kingdom", "Europe", "Northern Europe", "GBP", 12),
    "DE": ("Germany", "Europe", "Western Europe", "EUR", 10),
    "FR": ("France", "Europe", "Western Europe", "EUR", 6),
    "IN": ("India", "Asia", "Southern Asia", "INR", 20),
    "JP": ("Japan", "Asia", "Eastern Asia", "USD", 3),
    "SG": ("Singapore", "Asia", "South-eastern Asia", "USD", 2),
    "AU": ("Australia", "Oceania", "Australia and New Zealand", "USD", 6),
}
COUNTRY_ALIAS_POOL = {
    "US": ["US", "USA", "United States", "us", "U.S."],
    "GB": ["GB", "UK", "United Kingdom", "uk", "England"],
    "IN": ["IN", "India", "india", "Bharat"],
    "DE": ["DE", "Germany", "germany"],
    "FR": ["FR", "France"],
    "CA": ["CA", "Canada"],
    "AU": ["AU", "Australia"],
    "BR": ["BR", "Brazil", "Brasil"],
    "JP": ["JP", "Japan"],
    "SG": ["SG", "Singapore"],
}
CHANNEL_POOL = {
    "web": ["web", "Web", "online", "Website"],
    "mobile": ["mobile", "Mobile", "app", "iOS", "Android"],
    "store": ["store", "Store", "in-store", "POS"],
    "marketplace": ["marketplace", "Marketplace", "Amazon"],
}
CHANNEL_WEIGHTS = {"web": 45, "mobile": 30, "store": 15, "marketplace": 10}
BASE_FX = {"EUR": 0.92, "GBP": 0.79, "INR": 83.0}

PRODUCTS = [
    (1, "Everyday Backpack", "men's clothing", 109.95),
    (2, "Slim Fit T-Shirt", "men's clothing", 22.30),
    (3, "Cotton Jacket", "men's clothing", 55.99),
    (4, "Casual Slim Pants", "men's clothing", 15.99),
    (5, "Silver Dragon Bracelet", "jewelery", 695.00),
    (6, "Solid Gold Petite Micropave", "jewelery", 168.00),
    (7, "White Gold Plated Princess", "jewelery", 9.99),
    (8, "Rose Gold Hoop Earrings", "jewelery", 10.99),
    (9, "Portable 2TB Hard Drive", "electronics", 64.00),
    (10, "1TB Solid State Drive", "electronics", 109.00),
    (11, "512GB SATA SSD", "electronics", 109.00),
    (12, "Gaming Monitor 34 inch", "electronics", 599.00),
    (13, "Wireless Earbuds", "electronics", 79.00),
    (14, "Rain Jacket Women", "women's clothing", 39.99),
    (15, "Snowboard Jacket", "women's clothing", 29.95),
    (16, "Faux Leather Jacket", "women's clothing", 29.95),
    (17, "Lightweight Windbreaker", "women's clothing", 12.99),
    (18, "Short Sleeve Tee", "women's clothing", 7.95),
    (19, "Opna Raglan Tee", "women's clothing", 9.85),
    (20, "Mens Casual Premium Slim Fit", "men's clothing", 22.30),
]
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d %b %Y", "%Y/%m/%d"]
FIRST = [
    "Aarav",
    "Maya",
    "Liam",
    "Sofia",
    "Noah",
    "Zara",
    "Ethan",
    "Priya",
    "Lucas",
    "Emma",
    "Arjun",
    "Olivia",
    "Mateo",
    "Hana",
    "Oliver",
    "Isha",
    "Leo",
    "Chloe",
    "Kabir",
    "Mia",
]
LAST = [
    "Sharma",
    "Smith",
    "Garcia",
    "Mueller",
    "Tanaka",
    "Patel",
    "Brown",
    "Dubois",
    "Silva",
    "Wilson",
    "Nguyen",
    "Khan",
    "Jones",
    "Rossi",
    "Taylor",
    "Singh",
    "Lee",
    "Martin",
]


def _fmt_date(rng: random.Random, d: date) -> str:
    return d.strftime(rng.choice(DATE_FORMATS))


def _month_add(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    return date(d.year + y, m + 1, 1)


def generate(out_dir: Path, seed: int = 42, n_customers: int = 400) -> dict:
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    first_month, last_month = date(2024, 1, 1), date(2025, 6, 1)
    n_months = (last_month.year - first_month.year) * 12 + last_month.month - first_month.month + 1

    codes = list(COUNTRIES)
    weights = [COUNTRIES[c][4] for c in codes]

    # --- regions (clean reference data) ---
    regions = pd.DataFrame(
        [(c, v[0], v[1], v[2]) for c, v in COUNTRIES.items()],
        columns=["country_code", "country_name", "region", "sub_region"],
    )
    regions.to_csv(out_dir / "regions.csv", index=False)

    # --- customers ---
    customers, truth = [], {}
    for cid in range(1, n_customers + 1):
        code = rng.choices(codes, weights)[0]
        start = rng.randrange(0, n_months - 1)  # first purchase month index
        signup = _month_add(first_month, start) - timedelta(days=rng.randint(0, 40))
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        messy_name = rng.choice([name, name.upper(), f"  {name.lower()} ", name])
        email = f"{name.lower().replace(' ', '.')}{cid}@example.com"
        truth[cid] = (code, start)
        customers.append(
            {
                "customer_id": cid,
                "name": messy_name,
                "email": rng.choice([email, email.upper()]),
                "country": rng.choice(COUNTRY_ALIAS_POOL[code]),
                "signup_date": _fmt_date(rng, signup),
            }
        )
    customers += rng.sample(customers, 8)  # duplicates
    customers.append(
        {
            "customer_id": "",
            "name": "Ghost User",
            "email": "ghost@example.com",
            "country": "US",
            "signup_date": "2024-02-02",
        }
    )
    customers.append(
        {
            "customer_id": 9001,
            "name": "Lost Soul",
            "email": "lost@example.com",
            "country": "Atlantis",
            "signup_date": "2024-03-03",
        }
    )
    pd.DataFrame(customers).to_csv(out_dir / "customers.csv", index=False)

    # --- orders: cohort-like behaviour (retention decays after the first month) ---
    orders, order_id = [], 1000
    for cid, (code, start) in truth.items():
        currency = COUNTRIES[code][3]
        for m in range(start, n_months):
            k = m - start
            p = 1.0 if k == 0 else 0.42 * math.exp(-0.18 * k) + 0.04
            if rng.random() > p:
                continue
            order_id += 1
            day = _month_add(first_month, m) + timedelta(days=rng.randint(0, 27))
            channel = rng.choices(list(CHANNEL_WEIGHTS), list(CHANNEL_WEIGHTS.values()))[0]
            for line in range(1, rng.choices([1, 2, 3], [60, 30, 10])[0] + 1):
                pid, _, _, price_usd = rng.choice(PRODUCTS)
                local = price_usd * (BASE_FX.get(currency, 1.0)) * rng.uniform(0.97, 1.03)
                price = round(local, 2)
                disc = rng.choice(["0", "0", "0", "0.1", "10%", "15", "", "0.05"])
                orders.append(
                    {
                        "order_id": order_id,
                        "line_no": line,
                        "order_date": _fmt_date(rng, day),
                        "customer_id": cid,
                        "product_id": pid,
                        "channel": rng.choice(CHANNEL_POOL[channel]),
                        "quantity": rng.choices([1, 2, 3, 4], [70, 20, 7, 3])[0],
                        "unit_price": rng.choice([f"{price:.2f}", f"${price:,.2f}", f"{price}"]),
                        "discount": disc,
                        "currency": rng.choice([currency, currency, currency.lower()]),
                    }
                )

    # inject bad rows
    n = len(orders)
    orders += rng.sample(orders, max(3, n // 70))  # duplicate lines
    for bad in rng.sample(range(n), 12):
        orders[bad] = {**orders[bad], "order_date": rng.choice(["not a date", "31/31/2024", ""])}
    for bad in rng.sample(range(n), 6):
        orders[bad] = {**orders[bad], "quantity": rng.choice(["-2", "0", "abc"])}
    for bad in rng.sample(range(n), 4):
        orders[bad] = {**orders[bad], "customer_id": 99999}
    for bad in rng.sample(range(n), 3):
        orders[bad] = {**orders[bad], "order_date": "2031-01-01"}
    pd.DataFrame(orders).to_csv(out_dir / "orders.csv", index=False)

    # --- API payloads (same shapes the live APIs return) ---
    products = [
        {"id": i, "title": t, "price": p, "category": c, "description": "", "image": ""}
        for i, t, c, p in PRODUCTS
    ]
    (out_dir / "products.json").write_text(json.dumps(products, indent=2), encoding="utf-8")

    fx_rows, cur = [], dict(BASE_FX)
    day, end = datetime(2023, 12, 25), datetime(2025, 7, 1)
    while day <= end:
        for c in cur:
            cur[c] *= 1 + rng.uniform(-0.004, 0.004)
        if day.weekday() < 5:  # business days only, like the real API
            fx_rows += [
                {"rate_date": day.date().isoformat(), "currency": c, "rate": round(r, 4)}
                for c, r in cur.items()
            ]
        day += timedelta(days=1)
    (out_dir / "fx_rates.json").write_text(json.dumps(fx_rows), encoding="utf-8")

    return {
        "customers": len(customers),
        "orders": len(orders),
        "products": len(products),
        "fx_rows": len(fx_rows),
    }
