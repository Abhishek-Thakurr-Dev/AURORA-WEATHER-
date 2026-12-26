from datetime import datetime, timezone

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from ui import anim
from ui.components.weather_icon import WeatherIcon
from ui.components.widgets import Card, FavoriteButton, label
from utils.helpers import convert_temp, fmt_local_time, fmt_temp, local_dt


class WeatherCard(Card):
    def __init__(self):
        super().__init__(margins=24)
        self.weather, self.unit, self._shown = None, "C", None
        row = QHBoxLayout()
        left = QVBoxLayout()
        head = QHBoxLayout()
        self.city = label("Search for a city", "title", wrap=True)
        self.favorite = FavoriteButton()
        self.favorite.setEnabled(False)
        head.addWidget(self.city, 1)
        head.addWidget(self.favorite)
        left.addLayout(head)
        self.when = label("Live conditions from OpenWeather will appear here.", "muted", True)
        self.temp = label("—")
        self.temp.setStyleSheet("font-size: 82px; font-weight: 300; letter-spacing: -3px;")
        self.condition = label("", "section")
        self.details = label("", "muted", True)
        for w in (self.when, self.temp, self.condition, self.details):
            left.addWidget(w)
        row.addLayout(left, 1)
        self.icon = WeatherIcon(170)
        row.addWidget(self.icon, 0, Qt.AlignCenter)
        self.box.addLayout(row)
        QTimer(self, interval=15000, timeout=self.update_clock).start()

    def update_clock(self):
        w = self.weather
        if not w:
            return
        now = local_dt(datetime.now(timezone.utc).timestamp(), w.offset)
        seen = local_dt(w.observed, w.offset)
        text = now.strftime("%A, %d %B %Y · ") + fmt_local_time(now) + " local time"
        if seen:
            text += f"\nObserved {fmt_local_time(seen)} · OpenWeather"
        self.when.setText(text)

    def set_weather(self, w, unit):
        self.weather, self.unit = w, unit
        self.city.setText(w.location_detail or (f"{w.city}, {w.country}" if w.country else w.city))
        self.condition.setText(w.description)
        self.details.setText(
            f"Feels like {fmt_temp(w.feels_like, unit)}   ·   Min {fmt_temp(w.temp_min, unit)}"
            f"   ·   Max {fmt_temp(w.temp_max, unit)}\nCurrent min/max is the spread across the "
            "city right now.")
        self.icon.set_condition(w.condition_id, w.icon)
        self.favorite.setEnabled(True)
        self.update_clock()
        target = convert_temp(w.temp, unit)
        start = self._shown if self._shown is not None else target

        def step(v):
            self._shown = v
            self.temp.setText(f"{round(v)}°{unit}")
        anim.animate(self, float(start), float(target), 600, step)
