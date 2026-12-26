import pytest
import requests

from conftest import CITIES, FakeResponse, current_payload
from services import weather_service as ws
from utils.helpers import fmt_local_time, fmt_temp, fmt_wind
from utils.validators import clean_city


@pytest.mark.parametrize("city", CITIES)
def test_parses_five_cities(monkeypatch, city):
    country, offset = CITIES[city]
    seen = {}

    def fake_get(_url, params, timeout):
        seen.update(params=params, timeout=timeout)
        return FakeResponse(payload=current_payload(city, country, offset))
    monkeypatch.setattr(ws.requests, "get", fake_get)
    w = ws.get_current(city)
    assert (w.city, w.temp, w.humidity, w.wind_speed, w.description) == (
        city, 20.0, 55, 3.0, "Clear sky")
    assert seen["timeout"] == 10 and seen["params"]["units"] == "metric"


@pytest.mark.parametrize("status,text", [(401, "API key"), (404, "not found"),
                                         (429, "rate limit"), (500, "HTTP 500")])
def test_http_errors(monkeypatch, status, text):
    monkeypatch.setattr(ws.requests, "get", lambda *_args, **_kwargs: FakeResponse(status))
    with pytest.raises(ws.WeatherError, match=text):
        ws.get_current("Nowhere")


@pytest.mark.parametrize("exc", [requests.Timeout, requests.ConnectionError])
def test_network_errors_never_leak_key(monkeypatch, exc):
    def fail(*_args, **_kwargs):
        raise exc("https://x?appid=test-weather-secret")
    monkeypatch.setattr(ws.requests, "get", fail)
    with pytest.raises(ws.WeatherError) as info:
        ws.get_current("Delhi")
    assert "secret" not in str(info.value)


@pytest.mark.parametrize("response", [FakeResponse(bad_json=True), FakeResponse(payload={}),
                                      FakeResponse(payload=[])])
def test_bad_payloads(monkeypatch, response):
    monkeypatch.setattr(ws.requests, "get", lambda *_args, **_kwargs: response)
    with pytest.raises(ws.WeatherError):
        ws.get_current("Delhi")


def test_missing_key_makes_no_request(monkeypatch):
    monkeypatch.setenv("OPENWEATHER_KEY", "")
    monkeypatch.setattr(ws.requests, "get", lambda *_args, **_kwargs: pytest.fail("requested"))
    with pytest.raises(ws.WeatherError, match="missing"):
        ws.get_current("Delhi")


def test_cache_and_force(monkeypatch):
    calls = []
    monkeypatch.setattr(ws.requests, "get",
                        lambda *_args, **_kwargs: calls.append(1) or FakeResponse(payload=current_payload()))
    ws.get_current("Delhi")
    ws.get_current("delhi")
    assert len(calls) == 1
    ws.get_current("Delhi", force=True)
    assert len(calls) == 2


def test_current_weather_uses_resolved_coordinates(monkeypatch):
    seen = {}

    def fake_get(url, params, timeout):
        seen.update(params=params, timeout=timeout)
        return FakeResponse(payload=current_payload())

    monkeypatch.setattr(ws.requests, "get", fake_get)
    ws._cache.clear()
    ws.get_current("110070", coordinates=(28.5207, 77.1588))
    assert seen["params"]["lat"] == 28.5207
    assert seen["params"]["lon"] == 77.1588
    assert "q" not in seen["params"]


def test_units_and_validation():
    assert fmt_temp(0, "F") == "32°F" and fmt_temp(None, "C") == "—"
    assert fmt_wind(10, "km/h") == "36.0 km/h"
    from datetime import datetime
    assert fmt_local_time(datetime(2026, 12, 26, 13, 5)) == "1:05 PM"
    assert clean_city("  New   York ") == "New York"
    assert clean_city("110070") == "110070"
    for bad in ("", "123", "a&appid=1"):
        with pytest.raises(ValueError):
            clean_city(bad)


@pytest.mark.parametrize("bad", ["Delhi🌧", "Delhi\u202e", "🌦️"])
def test_place_search_rejects_emoji_and_invisible_controls(bad):
    with pytest.raises(ValueError):
        clean_city(bad)
