"""Collapsible sidebar with a sliding highlight."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ui import anim, theme
from ui.components.widgets import Button

PAGES = [("◉", "Dashboard"), ("▤", "Forecast"), ("✦", "AI Assistant"),
         ("★", "Favorites"), ("⚙", "Settings"), ("ⓘ", "About")]


class NavItem(Button):
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self._hover:
            p.setPen(Qt.NoPen)
            p.setBrush(theme.color("accent", int(30 * self._hover)))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)
        p.setPen(theme.color("text"))
        shift = int(3 * self._hover - 2 * self._press)
        p.drawText(self.rect().adjusted(16 + shift, 0, 0, 0), Qt.AlignVCenter, self.text())


class Sidebar(QWidget):
    WIDE, NARROW = 196, 72

    def __init__(self, on_select):
        super().__init__()
        self.setFixedWidth(self.WIDE)
        self.wide, self._y = True, 0.0
        box = QVBoxLayout(self)
        box.setContentsMargins(10, 12, 10, 12)
        self.toggle = Button("☰", on_click=self.collapse)
        self.toggle.setToolTip("Collapse or expand the sidebar")
        box.addWidget(self.toggle, 0, Qt.AlignLeft)
        box.addSpacing(10)
        self.items = []
        for i, (icon, name) in enumerate(PAGES):
            item = NavItem(f"{icon}   {name}", on_click=lambda i=i: on_select(i))
            item.setMinimumWidth(0)
            item.setToolTip(name)
            item.setFixedHeight(44)
            box.addWidget(item)
            self.items.append(item)
        box.addStretch()
        self.current = 0

    def select(self, index):
        self.current = index
        target = float(self.items[index].y())

        def step(v):
            self._y = v
            self.update()
        anim.animate(self, self._y or target, target, 280, step)

    def collapse(self):
        self.wide = not self.wide

        def step(v):
            self.setFixedWidth(int(v))
        anim.animate(self, self.width(), self.WIDE if self.wide else self.NARROW, 250, step)

    def resizeEvent(self, _event):
        self._y = float(self.items[self.current].y())

    def showEvent(self, _event):
        self.layout().activate()
        self._y = float(self.items[self.current].y())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), theme.color("bg2", 175))
        item = self.items[self.current]
        p.setPen(Qt.NoPen)
        p.setBrush(theme.color("accent", 65))
        p.drawRoundedRect(QRectF(item.x(), self._y, item.width(), item.height()), 12, 12)
        p.setBrush(theme.color("accent"))
        p.drawRoundedRect(QRectF(item.x(), self._y + 11, 4, item.height() - 22), 2, 2)
