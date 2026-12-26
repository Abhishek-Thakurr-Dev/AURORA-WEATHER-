"""Original animated weather icons drawn with QPainter."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ui import anim
from utils.helpers import condition_group


class WeatherIcon(QWidget):
    def __init__(self, size=64):
        super().__init__()
        self.setFixedSize(size, size)
        self.group, self.cid, self.t = "cloudy", 803, 0.0
        self._timer = QTimer(self, interval=50, timeout=self._tick)

    def set_condition(self, condition_id, icon):
        self.cid = condition_id or 803
        self.group = condition_group(condition_id, icon or "")
        self.update()

    def showEvent(self, _event):
        self._timer.start()

    def hideEvent(self, _event):
        self._timer.stop()

    def _tick(self):
        if anim.enabled:
            self.t += 0.05
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.width() / 100, self.height() / 100)
        g, t = self.group, self.t
        few = g == "cloudy" and self.cid in (801, 802)
        if g == "sunny" or few:
            self._sun(p, QPointF(50, 50) if g == "sunny" else QPointF(66, 34),
                      22 if g == "sunny" else 16, t)
        if g == "night":
            moon = QPainterPath()
            moon.addEllipse(QPointF(48, 50), 27, 27)
            bite = QPainterPath()
            bite.addEllipse(QPointF(62, 40), 24, 24)
            p.fillPath(moon.subtracted(bite), QColor("#F4E7A1"))
            p.setPen(QPen(QColor("#F4E7A1"), 3, Qt.SolidLine, Qt.RoundCap))
            for x, y, ph in ((78, 62, 0), (70, 20, 2), (18, 24, 4)):
                r = 2 + math.sin(t * 2 + ph)
                p.drawLine(QPointF(x - r, y), QPointF(x + r, y))
                p.drawLine(QPointF(x, y - r), QPointF(x, y + r))
        if g in ("cloudy", "rain", "snow", "thunder"):
            dx = math.sin(t) * 3
            shade = {"thunder": "#8490AE", "rain": "#A9BBD6"}.get(g, "#D3DEEF")
            cloud = QPainterPath()
            cloud.setFillRule(Qt.WindingFill)
            cloud.addEllipse(QRectF(18 + dx, 36, 34, 30))
            cloud.addEllipse(QRectF(34 + dx, 22, 40, 40))
            cloud.addEllipse(QRectF(56 + dx, 40, 28, 26))
            cloud.addRoundedRect(QRectF(20 + dx, 48, 62, 18), 9, 9)
            p.fillPath(cloud.simplified(), QColor(shade))
        if g == "rain":
            p.setPen(QPen(QColor("#5AA9FF"), 4, Qt.SolidLine, Qt.RoundCap))
            for i, x in enumerate((32, 50, 68)):
                y = 70 + (t * 30 + i * 7) % 18
                p.drawLine(QPointF(x, y), QPointF(x - 3, y + 7))
        elif g == "snow":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFFFFF"))
            for i, x in enumerate((32, 50, 68)):
                y = 72 + (t * 12 + i * 8) % 22
                p.drawEllipse(QPointF(x + math.sin(t * 2 + i) * 3, y), 3.5, 3.5)
        elif g == "thunder":
            bolt = QPainterPath(QPointF(52, 60))
            for x, y in ((40, 80), (50, 80), (44, 96), (64, 72), (53, 72), (60, 60)):
                bolt.lineTo(x, y)
            p.fillPath(bolt, QColor("#FFD24A" if math.sin(t * 5) > -0.6 else "#FFF3B0"))

    @staticmethod
    def _sun(p, c, r, t):
        p.setPen(QPen(QColor("#FFC043"), 4, Qt.SolidLine, Qt.RoundCap))
        for i in range(8):
            a = t * .5 + i * math.pi / 4
            d = QPointF(math.cos(a), math.sin(a))
            p.drawLine(c + d * (r + 6), c + d * (r + 14 + math.sin(t * 2)))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFD15C"))
        p.drawEllipse(c, r, r)
