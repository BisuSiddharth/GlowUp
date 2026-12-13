"""REST API clients with retries + exponential backoff.

Stuck -> Solved: a bare try/except hid the real failure. tenacity retries transient errors
and the final exception still names the URL that failed.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from glowup.utils.logging import get_logger

log = get_logger(__name__)

CURRENCIES = ("EUR", "GBP", "INR")
TIMEOUT = 15


class ApiError(RuntimeError):
    pass


@retry(
    retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout, ApiError)),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    stop=stop_after_attempt(4),
    reraise=True,
)
def _get_json(url: str, params: dict | None = None):
    log.info("GET %s", url)
    resp = requests.get(url, params=params, timeout=TIMEOUT)
    if resp.status_code == 429 or resp.status_code >= 500:
        raise ApiError(f"{resp.status_code} from {resp.url}")
    resp.raise_for_status()
    return resp.json()


def fetch_products(base_url: str) -> list[dict]:
    """Product catalog (fakestoreapi.com shape)."""
    return _get_json(f"{base_url.rstrip('/')}/products")


def fetch_fx_rates(base_url: str, start: date, end: date) -> list[dict]:
    """Daily rates, USD base (Frankfurter). Business days only."""
    url = f"{base_url.rstrip('/')}/{start.isoformat()}..{end.isoformat()}"
    payload = _get_json(url, params={"from": "USD", "to": ",".join(CURRENCIES)})
    rows = []
    for day, rates in payload["rates"].items():
        for currency, rate in rates.items():
            rows.append({"rate_date": day, "currency": currency, "rate": rate})
    return rows


def fx_to_frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["rate_date", "currency", "rate"])
    df["rate_date"] = pd.to_datetime(df["rate_date"])
    return df


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
