"""Headless UI tests with mocked APIs."""
import time

import pytest
from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QApplication

from conftest import CITIES, FakeResponse, current_payload, forecast_payload
from database.storage import Storage
from services import nvidia_service, weather_service
from ui.main_window import MainWindow

app = QApplication.instance() or QApplication([])


def wait(seconds=0.6):
    QThreadPool.globalInstance().waitForDone(3000)
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def fake_get(url, params, timeout):
    _ = timeout
    if url.endswith("forecast"):
        return FakeResponse(payload=forecast_payload())
    city = params.get("q", "Delhi").split(",")[0]
    if city not in CITIES:
        return FakeResponse(404)
    country, offset = CITIES[city]
    payload = (onecall_payload(offset) if url.endswith("onecall")
               else current_payload(city, country, offset))
    return FakeResponse(payload=payload)


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.setattr(weather_service.requests, "get", fake_get)
    monkeypatch.setattr(nvidia_service.requests, "post", lambda *_args, **_kwargs: FakeResponse(
        payload={"choices": [{"message": {"content": "Carry an umbrella."}}]}))
    w = MainWindow(Storage(tmp_path / "t.db"))
    w.show()
    yield w
    wait(0.1)
    w.close()


def search(w, city):
    w.search.setText(city)
    w.do_search()
    wait()


def test_search_five_cities_and_invalid(window):
    for city in CITIES:
        search(window, city)
        assert window.weather.city == city and len(window.forecast) == 5
    search(window, "Atlantis")
    assert window.weather.city == "New York" and not window.stale
    assert "not found" in window.dashboard.status.text()


def test_failed_refresh_pauses_ai(window, monkeypatch):
    search(window, "Delhi")
    monkeypatch.setattr(weather_service.requests, "get", lambda *_args, **_kwargs: FakeResponse(429))
    window.refresh()
    wait()
    assert window.stale and window.ai_blocker()


def test_old_reading_blocks_ai(window):
    search(window, "Mumbai")
    window.fetched_at -= 3600
    assert "30 minutes" in window.ai_blocker()


def test_forecast_view_can_render_repeatedly(window):
    search(window, "Delhi")
    window.render()
    window.render()
    assert window.forecast_view.slot_row.count() > 1


def test_forecast_error_is_shown_on_forecast_page(window):
    message = "OpenWeather forecast unavailable."
    window.forecast_view.show_data("", None, "C", "m/s", message)
    assert window.forecast_view.error.text() == message
    assert not window.forecast_view.error.isHidden()


def test_navigation_units_theme_favorites(window):
    search(window, "London")
    for i in range(6):
        window.sidebar.items[i].click()
        wait(0.45)
        assert window.stack.currentIndex() == i
    window.unit_button.click()
    wait(0.8)
    assert window.dashboard.hero.temp.text() == "68°F"
    before = window.storage.get("theme")
    window.theme_button.click()
    wait()
    assert window.storage.get("theme") != before
    window.dashboard.hero.favorite.click()
    assert window.storage.favorites() == ["London,GB"]
    window.dashboard.hero.favorite.click()
    assert window.storage.favorites() == []
    window.sidebar.toggle.click()
    wait(0.4)
    assert window.sidebar.width() == window.sidebar.NARROW


def test_ai_chat_insights_and_disable(window):
    search(window, "Tokyo")
    window.assistant.chips[2].click()
    wait()
    assert window.storage.messages()[-1] == ("assistant", "[Tokyo,JP] Carry an umbrella.")
    window.dashboard.insight_button.click()
    wait()
    assert window.dashboard.insights.text() == "Carry an umbrella."
    window.clear_chat()
    assert window.storage.messages() == []
    window.storage.set("ai_enabled", "0")
    window.apply_setting("ai_enabled")
    assert not window.assistant.send.isEnabled()


def test_persistence(tmp_path):
    a = Storage(tmp_path / "p.db")
    a.set("unit", "F")
    a.add_recent("Delhi,IN")
    a.add_recent("Pune,IN")
    a.add_recent("Delhi,IN")
    b = Storage(tmp_path / "p.db")
    assert b.get("unit") == "F" and b.recent() == ["Delhi,IN", "Pune,IN"]
    assert b"Delhi,IN" not in (tmp_path / "p.db").read_bytes()
