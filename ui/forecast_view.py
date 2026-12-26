"""Forecast detail: temperature range chart and one row per local day."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from ui import anim, theme
from ui.components.weather_icon import WeatherIcon
from ui.components.widgets import Card, label
from utils.helpers import convert_temp, fmt_local_time, fmt_temp, fmt_value, fmt_wind


class TempChart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(240)
        self.days, self.unit, self.progress = [], "C", 1.0

    def set_days(self, days, unit):
        self.days, self.unit = days, unit

        def step(v):
            self.progress = v
            self.update()
        anim.animate(self, 0.0, 1.0, 700, step)

    def paintEvent(self, _):
        if not self.days:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        highs = [convert_temp(d.temp_max, self.unit) for d in self.days]
        lows = [convert_temp(d.temp_min, self.unit) for d in self.days]
        top, bottom = max(highs), min(lows)
        span = (top - bottom) or 1
        step = self.width() / len(self.days)
        p.setClipRect(QRectF(0, 0, self.width() * self.progress, self.height()))

        def point(i, v):
            return QPointF(step * (i + .5), 30 + (top - v) / span * (self.height() - 80))
        for values, key, above in ((highs, "accent", True), (lows, "accent2", False)):
            path = QPainterPath(point(0, values[0]))
            for i in range(1, len(values)):
                path.lineTo(point(i, values[i]))
            p.setPen(QPen(theme.color(key), 3))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            for i, v in enumerate(values):
                pt = point(i, v)
                p.setBrush(theme.color(key))
                p.drawEllipse(pt, 4, 4)
                p.setPen(theme.color("text"))
                p.drawText(QRectF(pt.x() - 30, pt.y() + (-26 if above else 8), 60, 18),
                           Qt.AlignCenter, f"{round(v)}°")
                p.setPen(QPen(theme.color(key), 3))
        p.setPen(theme.color("muted"))
        for i, d in enumerate(self.days):
            p.drawText(QRectF(step * i, self.height() - 22, step, 20), Qt.AlignCenter,
                       d.date.strftime("%a %d"))


class ForecastView(QWidget):
    def __init__(self):
        super().__init__()
        box = QVBoxLayout(self)
        self.title = label("Forecast", "title")
        box.addWidget(self.title)
        self.error = label("", "muted", True)
        box.addWidget(self.error)
        box.addWidget(label("Daily summaries plus local forecast conditions at 3-hour intervals.",
                            "muted", True))
        chart_card = Card()
        self.chart = TempChart()
        chart_card.box.addWidget(self.chart)
        box.addWidget(chart_card)
        box.addWidget(label("3-hour forecast · local time", "section"))
        self.slot_row = QHBoxLayout()
        self.slot_row.setSpacing(8)
        slot_host = QWidget()
        slot_host.setLayout(self.slot_row)
        self.slot_scroll = QScrollArea()
        self.slot_scroll.setWidgetResizable(True)
        self.slot_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.slot_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.slot_scroll.setFixedHeight(188)
        self.slot_scroll.setWidget(slot_host)
        box.addWidget(self.slot_scroll)
        self.slot_empty = label("3-hour forecast entries appear after a location search.",
                                  "muted")
        box.addWidget(self.slot_empty)
        self.rows = QVBoxLayout()
        box.addLayout(self.rows)
        self.empty = label("No forecast yet. Search for a city to see it.", "muted")
        self.empty.setAlignment(Qt.AlignCenter)
        box.addWidget(self.empty)
        box.addStretch()

    def show_data(self, place, days, unit, wind_unit, error=""):
        self.title.setText(f"Forecast · {place}" if place else "Forecast")
        self.error.setText(error)
        self.error.setVisible(bool(error))
        self.chart.set_days(days or [], unit)
        self.chart.parentWidget().setVisible(bool(days))
        self.empty.setVisible(not days and not error)
        while self.slot_row.count():
            item = self.slot_row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        entries = [entry for day in (days or []) for entry in day.entries]
        self.slot_empty.setVisible(not entries and not error)
        for entry in entries:
            card = Card(margins=8)
            card.setMinimumWidth(112)
            card.box.setSpacing(2)
            card.box.addWidget(label(
                f"{entry.time.strftime('%a')} {fmt_local_time(entry.time)}", "muted", True),
                               0, Qt.AlignHCenter)
            icon = WeatherIcon(44)
            icon.set_condition(entry.condition_id, entry.icon)
            card.box.addWidget(icon, 0, Qt.AlignHCenter)
            card.box.addWidget(label(fmt_temp(entry.temp, unit), "value"),
                               0, Qt.AlignHCenter)
            card.box.addWidget(label(entry.description, "muted", True),
                               0, Qt.AlignHCenter)
            card.box.addWidget(label(
                f"Rain {fmt_value(entry.rain_chance, '%')}", "badge"),
                0, Qt.AlignHCenter)
            self.slot_row.addWidget(card)
        self.slot_row.addStretch()
        while self.rows.count():
            item = self.rows.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        for index, d in enumerate(days or []):
            card = Card(margins=12)
            row = QHBoxLayout()
            icon = WeatherIcon(52)
            icon.set_condition(d.condition_id, d.icon)
            row.addWidget(icon)
            text = QVBoxLayout()
            text.addWidget(label(d.date.strftime("%A, %d %B")
                                 + ("  (partial day)" if d.partial else ""), "section"))
            text.addWidget(label(
                f"{d.description} · Rain chance {fmt_value(d.rain_chance, '%')} · Wind up to "
                f"{fmt_wind(d.wind_max, wind_unit)} · Humidity {fmt_value(d.humidity_avg, '%')}",
                "muted", True))
            row.addLayout(text, 1)
            row.addWidget(label(f"{fmt_temp(d.temp_max, unit)} / {fmt_temp(d.temp_min, unit)}",
                                "value"))
            card.box.addLayout(row)
            self.rows.addWidget(card)
            anim.fade_in(card, 350, index * 70)
