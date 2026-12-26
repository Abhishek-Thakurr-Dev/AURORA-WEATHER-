from PySide6.QtWidgets import QVBoxLayout, QWidget

from config import settings
from ui.components.weather_icon import WeatherIcon
from ui.components.widgets import Button, Card, label


class AboutView(QWidget):
    def __init__(self):
        super().__init__()
        box = QVBoxLayout(self)
        card = Card(spacing=12, margins=30)
        icon = WeatherIcon(96)
        icon.set_condition(801, "02d")
        card.box.addWidget(icon)
        card.box.addWidget(label(settings.APP_NAME, "title"))
        card.box.addWidget(label(settings.TAGLINE, "section", True))
        card.box.addWidget(label(
            "Weather data: OpenWeather (openweathermap.org).\n"
            "AI explanations: NVIDIA NIM. AI text is a recommendation, not an official alert.\n"
            "Built with Python, PySide6, requests and SQLite.\n"
            "InternCircle Project 05 capstone.", "muted", True))
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        for text, url in (("OpenWeather website", "https://openweathermap.org/"),
                          ("NVIDIA Build", "https://build.nvidia.com/")):
            card.box.addWidget(Button(text, on_click=lambda u=url:
                                      QDesktopServices.openUrl(QUrl(u))))
        box.addWidget(card)
        box.addStretch()
