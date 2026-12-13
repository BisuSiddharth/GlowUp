import requests

from glowup.extract import api_client


class FakeResp:
    def __init__(self, status=200, payload=None):
        self.status_code, self._payload, self.url = status, payload or {}, "http://x"

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def test_retries_transient_errors_then_succeeds(monkeypatch):
    calls = {"n": 0}

    def fake_get(url, params=None, timeout=None):
        calls["n"] += 1
        return FakeResp(503) if calls["n"] < 3 else FakeResp(200, [{"id": 1}])

    monkeypatch.setattr(api_client.requests, "get", fake_get)
    monkeypatch.setattr(api_client._get_json.retry, "wait", lambda *a, **k: 0)
    assert api_client.fetch_products("http://x") == [{"id": 1}]
    assert calls["n"] == 3


def test_fx_payload_is_flattened():
    rows = (
        api_client.fetch_fx_rates.__wrapped__
        if hasattr(api_client.fetch_fx_rates, "__wrapped__")
        else None
    )
    df = api_client.fx_to_frame([{"rate_date": "2024-01-02", "currency": "EUR", "rate": 0.9}])
    assert df["rate_date"].dt.year.iloc[0] == 2024 and rows is None
