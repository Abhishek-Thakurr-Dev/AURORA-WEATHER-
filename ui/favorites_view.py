from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ui.components.widgets import Button, Card, label


class FavoritesView(QWidget):
    def __init__(self, storage, on_city, on_changed):
        super().__init__()
        self.storage, self.on_city, self.on_changed = storage, on_city, on_changed
        self.box = QVBoxLayout(self)

    def refresh(self):
        while self.box.count():
            item = self.box.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        db = self.storage
        default = db.get("default_city")
        self.box.addWidget(label("Favorites", "title"))
        favorites = db.favorites()
        if not favorites:
            self.box.addWidget(label("☆  No favorites yet. Search a city and tap the star on "
                                     "the dashboard.", "muted", True))
        for city in favorites:
            card = Card(margins=10)
            row = QHBoxLayout()
            row.addWidget(label(city + ("   · default" if city == default else ""), "section"), 1)
            row.addWidget(Button("Open", True, lambda c=city: self.on_city(c)))
            row.addWidget(Button("Set default", on_click=lambda c=city: self._default(c)))
            row.addWidget(Button("Remove", on_click=lambda c=city: self._remove(c)))
            card.box.addLayout(row)
            self.box.addWidget(card)
        self.box.addWidget(label("Recently viewed", "section"))
        recent = Card(margins=10)
        for city in db.recent():
            recent.box.addWidget(Button(city, on_click=lambda c=city: self.on_city(c)))
        if not db.recent():
            recent.box.addWidget(label("Cities you view will appear here.", "muted"))
        self.box.addWidget(recent)
        self.box.addWidget(label("Search history", "section"))
        history = "\n".join(f"{when}   —   {query}" for query, when in db.searches())
        card = Card()
        card.box.addWidget(label(history or "No searches yet.", "muted", True))
        self.box.addWidget(card)
        self.box.addStretch()

    def _default(self, city):
        self.storage.set("default_city", city)
        self.on_changed()

    def _remove(self, city):
        self.storage.toggle_favorite(city)
        self.on_changed()
