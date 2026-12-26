from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ui import anim
from ui.components.forecast_card import ForecastCard
from ui.components.loading_widget import Loader
from ui.components.statistics_card import StatCard
from ui.components.weather_card import WeatherCard
from ui.components.widgets import Button, Card, label
from utils.helpers import fmt_clock, fmt_value, fmt_wind


class Dashboard(QWidget):
    def __init__(self, on_city, on_insights):
        super().__init__()
        self.on_city = on_city
        box = QVBoxLayout(self)
        box.setContentsMargins(8, 8, 8, 12)
        box.setSpacing(12)
        self.chips = QHBoxLayout()
        box.addLayout(self.chips)
        self.status = label("", "muted", True)
        box.addWidget(self.status)
        self.hero = WeatherCard()
        box.addWidget(self.hero)
        grid = QGridLayout()
        specs = [
            ("humidity", "💧", "Humidity", "Relative humidity"),
            ("wind", "🌬", "Wind speed", "Current wind speed"),
            ("pressure", "⏲", "Pressure", "Atmospheric pressure"),
            ("visibility", "👁", "Visibility", "Viewing distance"),
            ("clouds", "☁", "Cloud cover", "Sky covered by clouds"),
            ("sunrise", "🌅", "Sunrise", "Local time"),
            ("sunset", "🌇", "Sunset", "Local time"),
        ]
        self.stats = {}
        for i, (key, icon, title, detail) in enumerate(specs):
            self.stats[key] = StatCard(icon, title, detail)
            grid.addWidget(self.stats[key], i // 4, i % 4)
        box.addLayout(grid)
        box.addWidget(label("Five-day forecast", "section"))
        self.forecast_note = label("", "muted", True)
        box.addWidget(self.forecast_note)
        row = QHBoxLayout()
        self.cards = [ForecastCard() for _ in range(5)]
        for c in self.cards:
            row.addWidget(c)
        box.addLayout(row)

        ai = Card()
        head = QHBoxLayout()
        head.addWidget(label("✦ AI Weather Insights", "section"))
        head.addStretch()
        self.loader = Loader(dots=True, size=24)
        head.addWidget(self.loader)
        self.insight_button = Button("Generate insights", primary=True, on_click=on_insights)
        head.addWidget(self.insight_button)
        ai.box.addLayout(head)
        ai.box.addWidget(label("AI-GENERATED RECOMMENDATION · NOT AN OFFICIAL WEATHER ALERT",
                               "badge", True))
        self.insights = label("", "", wrap=True)
        self.insights.setTextInteractionFlags(Qt.TextSelectableByMouse)
        ai.box.addWidget(self.insights)
        box.addWidget(ai)
        box.addStretch()
        self.clear_insights()

    def clear_insights(self):
        self.insights.setText("Generate clothing, outdoor, rain and travel advice from the "
                              "measured data above.")

    def set_chips(self, cities):
        while self.chips.count():
            item = self.chips.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for city in cities[:6]:
            self.chips.addWidget(Button(f"★ {city}", on_click=lambda c=city: self.on_city(c)))
        self.chips.addStretch()

    def show_data(self, w, forecast, unit, wind_unit, animate_cards=True):
        self.hero.set_weather(w, unit)
        values = {
            "humidity": fmt_value(w.humidity, "%"), "wind": fmt_wind(w.wind_speed, wind_unit),
            "pressure": fmt_value(w.pressure, " hPa"),
            "visibility": "—" if w.visibility is None else f"{w.visibility / 1000:.1f} km",
            "clouds": fmt_value(w.clouds, "%"), "sunrise": fmt_clock(w.sunrise, w.offset),
            "sunset": fmt_clock(w.sunset, w.offset),
        }
        for key, value in values.items():
            self.stats[key].value.setText(value)
        days = forecast or []
        for i, card in enumerate(self.cards):
            card.setVisible(i < len(days))
            if i < len(days):
                card.set_day(days[i], unit)
        if animate_cards:
            for i, card in enumerate([self.hero, *self.stats.values(), *self.cards]):
                anim.fade_in(card, 350, i * 40)
