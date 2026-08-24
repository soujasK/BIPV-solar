"""
Tests for GET /api/city/live. The outbound Open-Meteo call is monkeypatched
so the suite stays deterministic and network-free -- these tests exercise
the endpoint wiring (city lookup, caching, error handling), not Open-Meteo
itself.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import live_weather
from app.services.live_weather import LiveConditions


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_cache():
    live_weather._cache.clear()
    yield
    live_weather._cache.clear()


def _fake_conditions(**overrides) -> LiveConditions:
    base = dict(
        observed_at="2026-08-21T10:00",
        ghi_w_m2=612.0,
        temperature_c=29.0,
        wind_speed_kmh=7.6,
        is_day=True,
        weather_code=1,
        weather_description="Mainly clear",
    )
    base.update(overrides)
    return LiveConditions(**base)


def test_live_conditions_for_known_city(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(live_weather, "_fetch", lambda lat, lon, tz: _fake_conditions())

    r = client.get("/api/city/live", params={"city": "BLR"})
    assert r.status_code == 200
    body = r.json()
    assert body["city_code"] == "BLR"
    assert body["city_name"] == "Bengaluru"
    assert body["state"] == "Karnataka"
    assert body["ghi_w_m2"] == 612.0
    assert body["weather_description"] == "Mainly clear"
    assert "source" in body


def test_live_conditions_requires_city_param(client: TestClient):
    r = client.get("/api/city/live")
    assert r.status_code == 422


def test_live_conditions_unknown_city_404s(client: TestClient):
    r = client.get("/api/city/live", params={"city": "ZZZ"})
    assert r.status_code == 404


def test_live_conditions_are_cached_between_requests(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    calls = {"n": 0}

    def fake_fetch(lat, lon, tz):
        calls["n"] += 1
        return _fake_conditions(ghi_w_m2=100.0 * calls["n"])

    monkeypatch.setattr(live_weather, "_fetch", fake_fetch)

    first = client.get("/api/city/live", params={"city": "JAI"}).json()
    second = client.get("/api/city/live", params={"city": "JAI"}).json()

    assert calls["n"] == 1
    assert first["ghi_w_m2"] == second["ghi_w_m2"] == 100.0


def test_live_conditions_upstream_failure_without_cache_returns_502(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    import httpx

    def failing_fetch(lat, lon, tz):
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(live_weather, "_fetch", failing_fetch)

    r = client.get("/api/city/live", params={"city": "PUN"})
    assert r.status_code == 502
