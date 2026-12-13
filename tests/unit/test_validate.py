import pandas as pd
import pytest

from glowup import sample_data
from glowup.extract import api_client
from glowup.transform import clean, enrich
from glowup.validate import schemas

try:
    from pandera.errors import SchemaErrors
except ImportError:  # pragma: no cover
    from pandera import errors as _e

    SchemaErrors = _e.SchemaErrors


def _good_orders(tmp_path):
    sample_data.generate(tmp_path)
    cust, _ = clean.clean_customers(
        pd.read_csv(tmp_path / "customers.csv", dtype=str, na_values=[""], keep_default_na=False)
    )
    orders, _ = clean.clean_orders(
        pd.read_csv(tmp_path / "orders.csv", dtype=str, na_values=[""], keep_default_na=False)
    )
    prods = clean.clean_products(api_client.load_json(tmp_path / "products.json"))
    fx = api_client.fx_to_frame(api_client.load_json(tmp_path / "fx_rates.json"))
    out, _ = enrich.enrich_orders(orders, cust, prods, fx)
    return out


def test_sample_pipeline_output_passes_schema(tmp_path):
    out = _good_orders(tmp_path)
    assert len(out) > 1000
    schemas.validate(out, schemas.orders_schema)


def test_lazy_validation_reports_every_failure(tmp_path):
    out = _good_orders(tmp_path).head(5).copy()
    out.loc[out.index[0], "quantity"] = -1
    out.loc[out.index[1], "discount"] = 5.0
    with pytest.raises(SchemaErrors) as exc:
        schemas.validate(out, schemas.orders_schema)
    assert len(exc.value.failure_cases) >= 2
