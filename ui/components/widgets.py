"""Glass card, animated button, favorite star and toast."""
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QAbstractButton, QFrame, QLabel, QVBoxLayout

from ui import anim, theme


def label(text="", name="", wrap=False) -> QLabel:
    lb = QLabel(text)
    lb.setTextFormat(Qt.PlainText)  # API and AI text is never treated as HTML
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


class Card(QFrame):
    def __init__(self, spacing=6, margins=18):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(margins, margins, margins, margins)
        self.box.setSpacing(spacing)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(4, 3, -4, -6)
        p.setPen(Qt.NoPen)
        for i in range(5, 0, -1):  # soft, elevated painted shadow
            p.setBrush(QColor(0, 0, 0, 9 if theme.is_dark() else 5))
            p.drawRoundedRect(rect.adjusted(-i, -i + 2, i, i + 2), 18 + i, 18 + i)
        p.setBrush(theme.color("card", 228 if theme.is_dark() else 252))
        border = theme.color("line", 170 if theme.is_dark() else 120)
        p.setPen(QPen(border, 1))
        p.drawRoundedRect(rect, 18, 18)


class Button(QAbstractButton):
    """Painted button with hover glow and press shrink."""

    def __init__(self, text, primary=False, on_click=None):
        super().__init__()
        self.setText(text)
        self.primary, self._hover, self._press = primary, 0.0, 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(38)
        if on_click:
            self.clicked.connect(lambda _=False: on_click())
        self.pressed.connect(lambda: self._to("_press", 1.0, 90))
        self.released.connect(lambda: self._to("_press", 0.0, 180))

    def sizeHint(self):
        s = super().sizeHint()
        s.setWidth(self.fontMetrics().horizontalAdvance(self.text()) + 32)
        s.setHeight(38)
        return s

    minimumSizeHint = sizeHint

    def _to(self, attr, end, ms):
        def step(v):
            setattr(self, attr, v)
            self.update()
        anim.animate(self, getattr(self, attr), end, ms, step)

    def enterEvent(self, _event):
        self._to("_hover", 1.0, 160)

    def leaveEvent(self, _event):
        self._to("_hover", 0.0, 220)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        inset = 1 + 2 * self._press
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        if self.primary:
            fill = theme.color("accent")
            fill = fill.lighter(int(100 + 15 * self._hover))
            fg = QColor("#07111F") if theme.is_dark() else QColor("#FFFFFF")
        else:
            fill = theme.color("accent", int(18 + 45 * self._hover))
            fg = theme.color("text")
        if not self.isEnabled():
            fill.setAlpha(30)
            fg = theme.color("muted", 140)
        p.setBrush(fill)
        p.setPen(QPen(theme.color("accent"), 2) if self.hasFocus() else
                 QPen(theme.color("line", 160), 1))
        p.drawRoundedRect(rect, 11, 11)
        p.setPen(fg)
        p.drawText(rect, Qt.AlignCenter, self.text())


class FavoriteButton(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setFixedSize(44, 44)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Add to or remove from favorites")
        self._scale = 1.0

    def bounce(self):
        def step(v):
            self._scale = v
            self.update()
        anim.animate(self, 0.55, 1.0, 450, step, curve=QEasingCurve.OutBack)

    def paintEvent(self, _):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c, r = QPointF(22, 22), 14 * self._scale
        pts = [c + QPointF(math.cos(a) * d, math.sin(a) * d)
               for i in range(10)
               for a, d in [(-math.pi / 2 + i * math.pi / 5, r if i % 2 == 0 else r * .45)]]
        path = QPainterPath()
        path.addPolygon(QPolygonF(pts))
        path.closeSubpath()
        gold = QColor("#FFC857")
        p.setPen(QPen(gold, 2))
        p.setBrush(gold if self.isChecked() else Qt.NoBrush)
        p.drawPath(path)


class Toast(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setTextFormat(Qt.PlainText)
        self.setWordWrap(True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()
        self._timer = QTimer(self, singleShot=True, timeout=self.hide)

    def show_message(self, text, error=False):
        colour = "#C2415B" if error else "#2F7D6D"
        self.setStyleSheet(f"background:{colour};color:white;border-radius:14px;padding:12px 18px;")
        self.setText(("⚠  " if error else "✓  ") + text)
        self.setFixedWidth(380)
        self.adjustSize()
        self.move(self.parent().width() - self.width() - 24,
                  self.parent().height() - self.height() - 24)
        self.show()
        self.raise_()
        anim.fade_in(self, 250)
        self._timer.start(5500 if error else 3000)
