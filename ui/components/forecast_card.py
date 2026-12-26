from PySide6.QtCore import Qt

from ui.components.weather_icon import WeatherIcon
from ui.components.widgets import Card, label
from utils.helpers import fmt_temp


class ForecastCard(Card):
    def __init__(self):
        super().__init__(spacing=3, margins=12)
        self.setMinimumWidth(130)
        self.day, self.date = label("—", "section"), label("", "muted")
        self.icon = WeatherIcon(56)
        self.desc = label("", "muted", True)
        self.desc.setMinimumHeight(40)
        self.high, self.low = label("—", "value"), label("", "muted")
        self.note = label("", "badge")
        for w in (self.day, self.date, self.icon, self.desc, self.high, self.low, self.note):
            if w is not self.icon:
                w.setAlignment(Qt.AlignCenter)
            self.box.addWidget(w, 0, Qt.AlignHCenter if w is self.icon else Qt.Alignment())

    def set_day(self, d, unit):
        self.day.setText(d.date.strftime("%A"))
        self.date.setText(d.date.strftime("%d %b"))
        self.icon.set_condition(d.condition_id, d.icon)
        self.desc.setText(d.description)
        self.high.setText(fmt_temp(d.temp_max, unit))
        self.low.setText(f"Low {fmt_temp(d.temp_min, unit)}")
        self.note.setText("PARTIAL DAY" if d.partial else "")
        self.setToolTip(f"Based on {d.slots} three-hour forecast entries")
