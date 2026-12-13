import pandas as pd
import pytest


@pytest.fixture
def today():
    return pd.Timestamp("2025-12-31")
