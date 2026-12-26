"""Window shell and controller: navigation, weather loading and AI requests."""
import time
from dataclasses import replace
from PySide6.QtCore import QTimer

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout

from config import settings
from database.storage import Storage
from services import ai_context_service, forecast_service, location_service, weather_service
from services.ai_context_service import INSIGHTS_REQUEST, NO_WEATHER
from ui import anim, theme, worker
from ui.about_view import AboutView
from ui.ai_assistant import AIAssistant
from ui.components.background import Background
from ui.components.loading_widget import Loader
from ui.components.navigation import Sidebar
from ui.components.search_bar import SearchBar
from ui.components.widgets import Button, Toast, label
from ui.dashboard import Dashboard
from ui.favorites_view import FavoritesView
from ui.forecast_view import ForecastView
from ui.settings_view import SettingsView
from utils.helpers import condition_group
from utils.validators import clean_city


def load_city(city, force):
    """Worker-thread job. A forecast failure must not hide current conditions."""
    location = None
    pincode = location_service.extract_pincode(city)
    if pincode:
        location = location_service.resolve_pincode(pincode)
    coordinates = ((location.latitude, location.longitude) if location else None)
    weather = weather_service.get_current(city, force, coordinates)
    if coordinates is None and weather.latitude is not None and weather.longitude is not None:
        coordinates = (weather.latitude, weather.longitude)
    if location:
        weather = replace(weather, location_detail=location.label)
    try:
        return weather, forecast_service.get_forecast(city, force, coordinates), None
    except weather_service.WeatherError as exc:
        return weather, None, str(exc)


class MainWindow(Background):
    def __init__(self, storage: Storage | None = None):
        super().__init__()
        self.storage = storage or Storage(settings.DB_PATH)
        anim.enabled = self.storage.get("animations") == "1"
        theme.set_theme(self.storage.get("theme"))
        self.weather, self.forecast, self.stale = None, None, False
        self.forecast_error = ""
        self.request_id, self.pending = 0, None
        self.fetched_at = 0.0
        self.chat_id, self.ai_busy, self.insight_busy = 0, False, False
        self.setWindowTitle(f"{settings.APP_NAME} — {settings.TAGLINE}")
        self.setMinimumSize(1040, 660)
        self.resize(1280, 820)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.sidebar = Sidebar(self.go)
        root.addWidget(self.sidebar)
        column = QVBoxLayout()
        column.setContentsMargins(16, 12, 16, 8)
        root.addLayout(column, 1)

        top = QHBoxLayout()
        top.addWidget(label("◐  AURORA", "title"))
        top.setContentsMargins(4, 4, 4, 8)
        top.setSpacing(10)
        top.addStretch()
        self.search = SearchBar()
        self.search.returnPressed.connect(self.do_search)
        self.suggestion_timer = QTimer(self)
        self.suggestion_timer.setSingleShot(True)
        self.suggestion_timer.timeout.connect(self.load_suggestions)
        self.search.textChanged.connect(lambda: self.suggestion_timer.start(350))
        top.addWidget(self.search)
        top.addWidget(Button("Search", True, self.do_search))
        top.addWidget(Button("⟳ Refresh", on_click=self.refresh))
        self.loader = Loader()
        top.addWidget(self.loader)
        top.addStretch()
        self.unit_button = Button("", on_click=self.toggle_unit)
        self.theme_button = Button("", on_click=self.toggle_theme)
        top.addWidget(self.unit_button)
        top.addWidget(self.theme_button)
        column.addLayout(top)

        self.dashboard = Dashboard(self.load, self.generate_insights)
        self.dashboard.hero.favorite.clicked.connect(self.toggle_favorite)
        self.forecast_view = ForecastView()
        self.assistant = AIAssistant(self.send_chat, self.clear_chat)
        self.favorites = FavoritesView(self.storage, self.open_city, self.favorites_changed)
        self.settings_view = SettingsView(self.storage, self.apply_setting, self.clear_history,
                                          self.clear_chat, self.notify)
        self.stack = QStackedWidget()
        self.stack.setAutoFillBackground(False)
        for page in (self.dashboard, self.forecast_view, self.assistant, self.favorites,
                     self.settings_view, AboutView()):
            scrolls = page is not self.assistant
            self.stack.addWidget(anim.SmoothScrollArea(page) if scrolls else page)
        column.addWidget(self.stack, 1)
        self.toast = Toast(self)

        for role, text in self.storage.messages():
            self.assistant.add(role, text)
        self.apply_theme()
        self.sync_lists()
        self.update_ai_state()

    # ---------- general ----------
    def notify(self, text, error=False):
        self.toast.show_message(text, error)

    def go(self, index):
        self.sidebar.select(index)
        if index == 3:
            self.favorites.refresh()
        if index == 4:
            self.settings_view.sync()
        old = self.stack.currentWidget()
        if index == self.stack.currentIndex():
            return
        from PySide6.QtWidgets import QGraphicsOpacityEffect

        def switch():
            old.setGraphicsEffect(None)
            # A newer click wins over an older transition.
            self.stack.setCurrentIndex(self.sidebar.current)
            anim.fade_in(self.stack.currentWidget(), 240)
        if not anim.enabled:
            switch()
            return
        effect = QGraphicsOpacityEffect(old)
        old.setGraphicsEffect(effect)
        anim.animate(effect, 1.0, 0.0, 100, effect.setOpacity, switch)

    def apply_theme(self):
        snapshot = self.grab() if anim.enabled and self.isVisible() else None
        theme.set_theme(self.storage.get("theme"))
        QApplication.instance().setStyleSheet(theme.stylesheet())
        self.search.restyle()
        self.assistant.restyle()
        self.theme_button.setText("☀ Light" if theme.is_dark() else "☾ Dark")
        self.unit_button.setText("°C ▸ °F" if self.storage.get("unit") == "C" else "°F ▸ °C")
        self.update()
        if snapshot:  # cross-fade from the old look
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            overlay = QLabel(self)
            overlay.setPixmap(snapshot)
            overlay.setGeometry(self.rect())
            overlay.setAttribute(Qt.WA_TransparentForMouseEvents)
            effect = QGraphicsOpacityEffect(overlay)
            overlay.setGraphicsEffect(effect)
            overlay.show()
            anim.animate(overlay, 1.0, 0.0, 380, effect.setOpacity, overlay.deleteLater)

    def apply_setting(self, key):
        if key == "theme":
            self.apply_theme()
        elif key in ("unit", "wind_unit"):
            self.unit_button.setText("°C ▸ °F" if self.storage.get("unit") == "C" else "°F ▸ °C")
            self.render(animate_cards=False)
            self.dashboard.clear_insights()
        elif key == "animations":
            anim.enabled = self.storage.get("animations") == "1"
            self.mix = 1.0
        elif key == "ai_enabled":
            self.update_ai_state()
        elif key == "default_city":
            self.sync_lists()

    def toggle_unit(self):
        self.storage.set("unit", "F" if self.storage.get("unit") == "C" else "C")
        self.apply_setting("unit")

    def toggle_theme(self):
        self.storage.set("theme", "light" if theme.is_dark() else "dark")
        self.apply_theme()

    # ---------- weather ----------
    def load_suggestions(self):
        query = " ".join(self.search.text().split()).strip(" ,")
        if len(query) < 2:
            self.search.set_suggestions([])
            return

        def deliver(suggestions, _error):
            self.search.set_suggestions(suggestions)

        worker.run(lambda: (location_service.search_places(query), None),
                   lambda result, error: deliver(*result) if result else None)

    def start(self):
        if settings.openweather_key():
            self.load(self.storage.get("default_city"))
        else:
            self.dashboard.status.setText(
                "Setup needed: copy .env.example to .env, add OPENWEATHER_KEY, then restart.")

    def do_search(self):
        try:
            city = clean_city(self.search.text())
        except ValueError as exc:
            self.notify(str(exc), True)
            return
        self.storage.add_search(city)
        self.open_city(city)

    def open_city(self, city):
        self.go(0)
        self.load(city)

    def refresh(self):
        city = self.weather.place if self.weather else self.storage.get("default_city")
        self.load(city, force=True)

    def load(self, city, force=False):
        key = (city.casefold(), force)
        if key == self.pending:
            return  # identical request already running
        self.pending = key
        self.request_id += 1
        request_id = self.request_id
        self.loader.show()
        self.dashboard.status.setText(f"Loading {city}…")
        worker.run(lambda: load_city(city, force),
                   lambda result, error: self.loaded(request_id, city, result, error))

    def loaded(self, request_id, city, result, error):
        if request_id != self.request_id:
            return  # a newer search superseded this one
        self.pending = None
        self.loader.hide()
        if error:
            known = isinstance(error, weather_service.WeatherError)
            message = str(error) if known else "Unexpected problem while loading weather."
            self.notify(message, True)
            shown = self.weather
            if shown and city.casefold() in (shown.place.casefold(), shown.city.casefold()):
                self.stale = True
            note = ""
            if shown:
                note = f" Still showing the earlier reading for {shown.place}."
                if self.stale:
                    note += " It may be out of date, so AI advice is paused."
            self.dashboard.status.setText(message + note)
            self.update_ai_state()
            return
        weather, forecast, forecast_error = result
        changed = not self.weather or weather.place != self.weather.place
        self.weather, self.forecast, self.stale = weather, forecast, False
        self.forecast_error = forecast_error or ""
        self.fetched_at = time.monotonic()
        self.storage.add_recent(weather.place)
        self.dashboard.status.setText("")
        self.dashboard.forecast_note.setText(forecast_error or "")
        if changed:
            self.dashboard.clear_insights()
        self.search.clear()
        self.set_group(condition_group(weather.condition_id, weather.icon))
        self.render()
        self.sync_lists()
        self.update_ai_state()

    def render(self, animate_cards=True):
        w = self.weather
        unit, wind = self.storage.get("unit"), self.storage.get("wind_unit")
        if w:
            self.dashboard.show_data(w, self.forecast, unit, wind, animate_cards)
        self.forecast_view.show_data(w.place if w else "", self.forecast, unit, wind,
                                     self.forecast_error)

    # ---------- favorites and history ----------
    def toggle_favorite(self):
        if self.weather:
            added = self.storage.toggle_favorite(self.weather.place)
            self.dashboard.hero.favorite.bounce()
            self.notify("Added to favorites." if added else "Removed from favorites.")
            self.sync_lists()

    def favorites_changed(self):
        self.sync_lists()
        self.favorites.refresh()

    def sync_lists(self):
        favorites = self.storage.favorites()
        self.dashboard.set_chips(favorites)
        self.search.model.setStringList(list(dict.fromkeys(favorites + self.storage.recent(20))))
        self.dashboard.hero.favorite.setChecked(
            bool(self.weather) and self.storage.is_favorite(self.weather.place))
        self.dashboard.hero.favorite.update()

    def clear_history(self):
        self.storage.clear_history()
        self.sync_lists()
        self.notify("Search history cleared.")

    # ---------- AI ----------
    def ai_blocker(self) -> str:
        if self.storage.get("ai_enabled") != "1":
            return "The AI assistant is turned off in Settings."
        if not self.weather or self.stale:
            return NO_WEATHER
        if time.monotonic() - self.fetched_at > 1800:
            return "This reading is over 30 minutes old. Press Refresh before asking the AI."
        return ""

    def update_ai_state(self):
        enabled = self.storage.get("ai_enabled") == "1"
        self.assistant.set_state(self.ai_busy, enabled)
        self.dashboard.insight_button.setEnabled(enabled and not self.insight_busy)
        self.dashboard.loader.setVisible(self.insight_busy)
        self.assistant.context.setText(
            self.ai_blocker() or f"Answers use OpenWeather data for {self.weather.place}.")

    def _ask(self, question, history, callback):
        weather, forecast = self.weather, self.forecast
        unit, wind = self.storage.get("unit"), self.storage.get("wind_unit")
        worker.run(lambda: ai_context_service.ask(
            question, history, weather, forecast, unit, wind), callback)

    def generate_insights(self):
        if blocker := self.ai_blocker():
            self.notify(blocker, True)
            return
        asked_for = self.weather
        self.insight_busy = True
        self.update_ai_state()
        self.dashboard.insights.setText("Thinking…")

        def done(result, error):
            self.insight_busy = False
            self.update_ai_state()
            if self.weather is not asked_for:  # city or reading changed meanwhile
                self.dashboard.clear_insights()
                return
            self.dashboard.insights.setText(str(error) if error else result)
            anim.fade_in(self.dashboard.insights, 500)
        self._ask(INSIGHTS_REQUEST, [], done)

    def send_chat(self, question):
        if blocker := self.ai_blocker():
            self.assistant.add("user", question)
            self.assistant.add("error", blocker)
            return
        history = self.storage.messages(8)
        self.storage.add_message("user", question)
        self.assistant.add("user", question)
        self.ai_busy = True
        self.update_ai_state()
        chat_id, place = self.chat_id, self.weather.place

        def done(result, error):
            if chat_id != self.chat_id:
                return  # conversation was cleared
            self.ai_busy = False
            self.update_ai_state()
            if error:
                self.assistant.add("error", str(error))
            else:
                answer = f"[{place}] {result}"
                self.storage.add_message("assistant", answer)
                self.assistant.add("assistant", answer, reveal=True)
        self._ask(question, history, done)

    def clear_chat(self):
        self.chat_id += 1
        self.ai_busy = False
        self.storage.clear_chat()
        self.assistant.clear()
        self.update_ai_state()
        self.notify("Conversation cleared.")
