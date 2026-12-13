"""The ETL stages. Each stage reads/writes files so they can be run one at a time."""

from __future__ import annotations

from datetime import timedelta

import pandas as pd

from glowup.config import Settings
from glowup.extract import api_client
from glowup.extract.csv_loader import find_file, read_csv
from glowup.load.staging import get_engine, init_db, load_staging
from glowup.load.warehouse import load_warehouse
from glowup.transform import clean, enrich
from glowup.utils.logging import get_logger
from glowup.validate import schemas

log = get_logger(__name__)

PROCESSED_DTYPES = {
    "orders": {
        "order_id": "Int64",
        "line_no": "Int64",
        "customer_id": "Int64",
        "product_id": "Int64",
        "quantity": "Int64",
    },
    "customers": {"customer_id": "Int64"},
    "products": {"product_id": "Int64"},
    "regions": {},
}
PROCESSED_DATES = {"orders": ["order_date"], "customers": ["signup_date"]}


def extract(settings: Settings, offline: bool = False) -> None:
    """Pull API data into data/raw (or copy the committed sample when offline)."""
    raw = settings.raw_data_dir
    if offline:
        for name in ("products.json", "fx_rates.json"):
            api_client.save_json(api_client.load_json(settings.sample_dir / name), raw / name)
        log.info("Offline mode: copied API payloads from %s", settings.sample_dir)
        return

    orders = clean_dates_for_range(read_csv(find_file("orders.csv", raw, settings.sample_dir)))
    start, end = orders.min() - timedelta(days=7), orders.max()
    api_client.save_json(
        api_client.fetch_products(settings.products_api_url), raw / "products.json"
    )
    api_client.save_json(
        api_client.fetch_fx_rates(settings.fx_api_url, start.date(), end.date()),
        raw / "fx_rates.json",
    )


def clean_dates_for_range(orders: pd.DataFrame) -> pd.Series:
    dates = clean.parse_dates(orders["order_date"]).dropna()
    return dates[dates <= pd.Timestamp.today()]


def transform(settings: Settings) -> dict[str, int]:
    raw, sample, out = settings.raw_data_dir, settings.sample_dir, settings.processed_dir
    out.mkdir(parents=True, exist_ok=True)

    customers, rej_c = clean.clean_customers(read_csv(find_file("customers.csv", raw, sample)))
    orders, rej_o = clean.clean_orders(read_csv(find_file("orders.csv", raw, sample)))
    regions = clean.clean_regions(read_csv(find_file("regions.csv", raw, sample)))
    products = clean.clean_products(api_client.load_json(find_file("products.json", raw, sample)))
    fx = api_client.fx_to_frame(api_client.load_json(find_file("fx_rates.json", raw, sample)))

    orders, rej_e = enrich.enrich_orders(orders, customers, products, fx)

    # Fail loudly if the cleaned data breaks its contract.
    schemas.validate(customers, schemas.customers_schema)
    schemas.validate(products, schemas.products_schema)
    schemas.validate(orders, schemas.orders_schema)

    frames = {"orders": orders, "customers": customers, "products": products, "regions": regions}
    for name, df in frames.items():
        df.to_csv(out / f"{name}.csv", index=False)
    rejects = pd.concat(
        [
            rej_c.assign(source="customers"),
            rej_o.assign(source="orders"),
            rej_e.assign(source="orders"),
        ],
        ignore_index=True,
    )
    rejects.to_csv(out / "rejects.csv", index=False)

    summary = {**{k: len(v) for k, v in frames.items()}, "rejected": len(rejects)}
    if len(rejects):
        log.warning(
            "Quarantined %d rows -> %s\n%s",
            len(rejects),
            out / "rejects.csv",
            rejects["reject_reason"].value_counts().to_string(),
        )
    log.info("Transform summary: %s", summary)
    return summary


def read_processed(settings: Settings) -> dict[str, pd.DataFrame]:
    frames = {}
    for name in ("orders", "customers", "products", "regions"):
        frames[f"stg_{name}"] = pd.read_csv(
            settings.processed_dir / f"{name}.csv",
            dtype=PROCESSED_DTYPES[name],
            parse_dates=PROCESSED_DATES.get(name, []),
        )
    return frames


def load(settings: Settings) -> dict[str, int]:
    engine = get_engine(settings)
    init_db(engine)  # safe to repeat: everything is IF NOT EXISTS / OR REPLACE
    load_staging(engine, read_processed(settings))
    return load_warehouse(engine)


def run_all(settings: Settings, offline: bool = False) -> dict[str, int]:
    extract(settings, offline=offline)
    transform(settings)
    return load(settings)
