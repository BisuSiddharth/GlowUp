"""Runs the whole pipeline against a real PostgreSQL (CI service or local docker)."""

import pytest
from sqlalchemy import text

from glowup import pipeline, sample_data
from glowup.config import Settings
from glowup.load.staging import get_engine

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings(tmp_path_factory):
    root = tmp_path_factory.mktemp("glowup")
    sample = root / "sample"
    sample_data.generate(sample)
    return Settings(raw_data_dir=root / "raw", processed_dir=root / "processed", sample_dir=sample)


@pytest.fixture(scope="module")
def engine(settings):
    eng = get_engine(settings)
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        pytest.skip("PostgreSQL not reachable")
    with eng.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS warehouse CASCADE"))
        conn.execute(text("DROP SCHEMA IF EXISTS staging CASCADE"))
    return eng


def _snapshot(engine):
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT COUNT(*), SUM(revenue_usd) FROM warehouse.fact_sales")
        ).one()


def test_pipeline_is_idempotent(settings, engine):
    pipeline.run_all(settings, offline=True)
    first = _snapshot(engine)
    pipeline.run_all(settings, offline=True)
    assert _snapshot(engine) == first
    assert first[0] > 1000


def test_referential_integrity_and_views(engine):
    with engine.connect() as conn:
        orphans = conn.execute(text("""
            SELECT COUNT(*) FROM warehouse.fact_sales f
            LEFT JOIN warehouse.dim_customer c USING (customer_key) WHERE c.customer_key IS NULL
        """)).scalar_one()
        month0 = conn.execute(
            text("SELECT COUNT(*) FROM warehouse.vw_customer_cohorts WHERE months_since_first = 0")
        ).scalar_one()
        regions = conn.execute(
            text("SELECT COUNT(*) FROM warehouse.vw_regional_summary")
        ).scalar_one()
    assert orphans == 0 and month0 > 0 and regions == 10
