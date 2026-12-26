import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from services import forecast_service, weather_service  # noqa: E402


class FakeResponse:
    def __init__(self, status=200, payload=None, bad_json=False):
        self.status_code, self.payload, self.bad_json = status, payload, bad_json

    def json(self):
        if self.bad_json:
            raise ValueError("bad")
        return self.payload


CITIES = {"Delhi": ("IN", 19800), "Mumbai": ("IN", 19800), "London": ("GB", 0),
          "Tokyo": ("JP", 32400), "New York": ("US", -18000)}
START = 1_798_243_200  # 2026-12-26 00:00 UTC (test fixture, not real weather)


def current_payload(city="Delhi", country="IN", offset=19800, cid=800):
    return {"name": city, "timezone": offset, "dt": START,
            "coord": {"lat": 28.6139, "lon": 77.2090},
            "sys": {"country": country, "sunrise": START + 3600, "sunset": START + 40000},
            "main": {"temp": 20.0, "feels_like": 19.0, "temp_min": 18.0, "temp_max": 22.0,
                     "humidity": 55, "pressure": 1014},
            "weather": [{"id": cid, "description": "clear sky", "icon": "01d"}],
            "wind": {"speed": 3.0}, "clouds": {"all": 5}, "visibility": 8000}


def forecast_payload(offset=19800):
    return {"city": {"timezone": offset}, "list": [
        {"dt": START + i * 10800, "pop": 0.2, "wind": {"speed": 2 + i % 3},
         "main": {"temp": 10 + i % 8, "temp_min": 9 + i % 8, "temp_max": 11 + i % 8,
                  "humidity": 50},
         "weather": [{"id": 500, "description": "light rain", "icon": "10n"}]}
        for i in range(40)]}


@pytest.fixture(autouse=True)
def fake_keys(monkeypatch):
    monkeypatch.setenv("OPENWEATHER_KEY", "test-weather-secret")
    monkeypatch.setenv("NVIDIA_API_KEY", "test-nvidia-secret")
    monkeypatch.delenv("NVIDIA_MODEL", raising=False)
    weather_service._cache.clear()
    forecast_service._cache.clear()
