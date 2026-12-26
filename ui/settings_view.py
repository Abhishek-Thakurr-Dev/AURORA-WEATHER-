from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLineEdit,
                               QVBoxLayout, QWidget)

from config import settings
from ui.components.widgets import Button, Card, label
from utils.validators import clean_city


class SettingsView(QWidget):
    def __init__(self, storage, on_change, on_clear_history, on_clear_chat, notify):
        super().__init__()
        self.storage, self.on_change, self.notify = storage, on_change, notify
        box = QVBoxLayout(self)
        box.addWidget(label("Settings", "title"))
        card = Card()
        form = QFormLayout()
        form.setVerticalSpacing(14)
        self.theme = self._combo([("Dark mode", "dark"), ("Light mode", "light")], "theme")
        self.unit = self._combo([("Celsius (°C)", "C"), ("Fahrenheit (°F)", "F")], "unit")
        self.wind = self._combo([(u, u) for u in ("m/s", "km/h", "mph")], "wind_unit")
        self.animations = self._check("Animations", "animations")
        self.ai = self._check("AI assistant enabled", "ai_enabled")
        self.city = QLineEdit()
        self.city.setObjectName("plain")
        self.city.returnPressed.connect(self._save_city)
        city_row = QHBoxLayout()
        city_row.addWidget(self.city, 1)
        city_row.addWidget(Button("Save", True, self._save_city))
        form.addRow(label("Theme"), self.theme)
        form.addRow(label("Temperature"), self.unit)
        form.addRow(label("Wind speed"), self.wind)
        form.addRow(label("Default city"), city_row)
        form.addRow(self.animations)
        form.addRow(self.ai)
        card.box.addLayout(form)
        box.addWidget(card)
        row = QHBoxLayout()
        row.addWidget(Button("Clear search history", on_click=on_clear_history))
        row.addWidget(Button("Clear conversation history", on_click=on_clear_chat))
        row.addStretch()
        box.addLayout(row)
        info = Card()
        info.box.addWidget(label("Application information", "section"))
        self.info = label("", "muted", True)
        info.box.addWidget(self.info)
        box.addWidget(info)
        box.addStretch()
        self.sync()

    def _combo(self, options, key):
        combo = QComboBox()
        for text, value in options:
            combo.addItem(text, value)
        combo.activated.connect(lambda _: self._set(key, combo.currentData()))
        return combo

    def _check(self, text, key):
        check = QCheckBox(text)
        check.clicked.connect(lambda on: self._set(key, "1" if on else "0"))
        return check

    def _set(self, key, value):
        self.storage.set(key, value)
        self.on_change(key)

    def _save_city(self):
        try:
            city = clean_city(self.city.text())
        except ValueError as exc:
            self.notify(str(exc), True)
            return
        self._set("default_city", city)
        self.notify("Default city saved.", False)

    def sync(self):
        for combo, key in ((self.theme, "theme"), (self.unit, "unit"), (self.wind, "wind_unit")):
            combo.setCurrentIndex(combo.findData(self.storage.get(key)))
        self.animations.setChecked(self.storage.get("animations") == "1")
        self.ai.setChecked(self.storage.get("ai_enabled") == "1")
        self.city.setText(self.storage.get("default_city"))
        state = lambda key: "configured" if key else "not configured"
        self.info.setText(
            f"{settings.APP_NAME} {settings.VERSION}\n"
            f"OpenWeather key: {state(settings.openweather_key())}\n"
            f"NVIDIA key: {state(settings.nvidia_key())}\n"
            f"Preferred AI model: {settings.nvidia_models()[0]}\n"
            "Keys are read from .env and are never shown or saved by the app.")
