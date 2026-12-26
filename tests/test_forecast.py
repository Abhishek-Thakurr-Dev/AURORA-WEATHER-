from datetime import date

import pytest

from config import settings
from conftest import forecast_payload
from services import forecast_service as fs
from services.weather_service import WeatherError


def test_groups_by_local_date():
    days = fs.parse_forecast(forecast_payload(offset=19800))
    assert len(days) == 5
    assert days[0].date == date(2026, 12, 26)
    assert days[1].slots == 8 and not days[1].partial
    assert days[1].temp_max > days[1].temp_min
    assert days[0].rain_chance == 20 and days[0].icon == "10d"
    assert len(days[0].entries) == 7
    assert days[0].entries[0].time.hour == 5
    assert (days[0].entries[1].time - days[0].entries[0].time).total_seconds() == 10800


def test_timezone_changes_first_day():
    assert fs.parse_forecast(forecast_payload(offset=-18000))[0].date == date(2026, 12, 25)


def test_empty_forecast():
    with pytest.raises(WeatherError):
        fs.parse_forecast({"list": []})


def test_get_forecast_uses_standard_forecast_endpoint(monkeypatch):
    seen = []

    def fake_request(url, city, coordinates):
        seen.append((url, city, coordinates))
        return forecast_payload()

    monkeypatch.setattr(fs, "request_json", fake_request)
    fs._cache.clear()
    days = fs.get_forecast("Vasant Kunj", coordinates=(28.52, 77.15))
    assert days
    assert seen == [(settings.FORECAST_URL, "Vasant Kunj", (28.52, 77.15))]
