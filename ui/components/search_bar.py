from PySide6.QtCore import Qt, QStringListModel
from PySide6.QtWidgets import QCompleter, QLineEdit

from ui import anim, theme


class SearchBar(QLineEdit):
    """Search field that widens and glows when focused."""

    def __init__(self):
        super().__init__()
        self.setPlaceholderText("Search any city, e.g. Delhi or Paris,FR")
        self.setClearButtonEnabled(True)
        self.setMaxLength(80)
        self.setFixedHeight(38)
        self.setMinimumWidth(200)
        self.setMaximumWidth(340)
        self.model = QStringListModel()
        completer = QCompleter(self.model, self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.setCompleter(completer)
        self._glow = 0.0
        self.restyle()

    def restyle(self):
        border = theme.color("accent", int(70 + 185 * self._glow)).name()
        self.setStyleSheet(
            f"QLineEdit{{color:{theme.color('text').name()};background:{theme.color('card').name()};"
            f"border:1px solid {border};border-radius:12px;padding:0 16px;"
            f"selection-background-color:{theme.color('accent').name()};}}")

    def set_suggestions(self, suggestions):
        self.model.setStringList(suggestions)

    def _focus(self, end):
        def step(v):
            self._glow = v
            self.setMaximumWidth(int(340 + 120 * v))
            self.setMinimumWidth(int(200 + 80 * v))
            self.restyle()
        anim.animate(self, self._glow, end, 220, step)

    def focusInEvent(self, _event):
        super().focusInEvent(_event)
        self._focus(1.0)

    def focusOutEvent(self, _event):
        super().focusOutEvent(_event)
        self._focus(0.0)
