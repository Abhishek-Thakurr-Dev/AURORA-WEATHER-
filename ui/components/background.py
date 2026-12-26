"""Weather-dependent animated background with cross-fade between conditions."""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from ui import anim, theme

TINTS = {  # (dark top, dark bottom, light top, light bottom)
    "sunny": ("#4A3520", "#101522", "#FFE3A8", "#EFF5FC"),
    "cloudy": ("#2E3B52", "#101522", "#C9D6E8", "#EFF5FC"),
    "rain": ("#173455", "#101522", "#AFCBEA", "#EFF5FC"),
    "thunder": ("#241C42", "#0B0E19", "#BDB7DD", "#EFF5FC"),
    "snow": ("#3A506E", "#101522", "#E6F2FF", "#FFFFFF"),
    "night": ("#0A1130", "#101522", "#C3CCF0", "#EFF5FC"),
}


class Background(QWidget):
    def __init__(self):
        super().__init__()
        self.group, self.previous, self.mix, self.t = "cloudy", "cloudy", 1.0, 0.0
        rnd = random.Random(7)
        self.particles = [(rnd.random(), rnd.random(), rnd.random()) for _ in range(90)]
        self._timer = QTimer(self, interval=40, timeout=self._tick)
        self._timer.start()

    def set_group(self, group):
        if group == self.group:
            return
        self.previous, self.group = self.group, group

        def step(v):
            self.mix = v
            self.update()
        anim.animate(self, 0.0, 1.0, 900, step)

    def _tick(self):
        if anim.enabled and not self.window().isMinimized():
            self.t += 0.04
            self.update()

    def _gradient(self, p, group, opacity):
        dark_top, dark_bottom, light_top, light_bottom = TINTS[group]
        top, bottom = (dark_top, dark_bottom) if theme.is_dark() else (light_top, light_bottom)
        g = QLinearGradient(0, 0, self.width() * .4, self.height())
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(bottom))
        p.setOpacity(opacity)
        p.fillRect(self.rect(), g)
        p.setOpacity(1)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._gradient(p, self.previous, 1.0)
        self._gradient(p, self.group, self.mix)
        w, h, t, g = self.width(), self.height(), self.t, self.group
        p.setOpacity(self.mix)
        p.setPen(Qt.NoPen)
        dark = theme.is_dark()
        if g == "sunny":
            sun = QPointF(w * .85, h * .08)
            glow = QRadialGradient(sun, h * (.55 + .03 * math.sin(t)))
            glow.setColorAt(0, QColor(255, 200, 80, 130))
            glow.setColorAt(1, QColor(255, 200, 80, 0))
            p.fillRect(self.rect(), glow)
        elif g == "cloudy":
            p.setBrush(QColor(255, 255, 255, 14 if dark else 110))
            for x, y, z in self.particles[:6]:
                cx = (x * w + t * (8 + z * 14)) % (w + 400) - 200
                cy = y * h * .6
                for dx, dy, r in ((0, 0, 50), (55, -20, 65), (115, 0, 45)):
                    p.drawEllipse(QPointF(cx + dx, cy + dy), r + z * 20, (r + z * 20) * .65)
        elif g in ("rain", "thunder"):
            p.setPen(QPen(QColor(120, 180, 255, 90) if dark else QColor(50, 100, 180, 90), 1.4))
            for x, y, z in self.particles:
                py = (y * h + t * (350 + z * 250)) % h
                px = (x * w - py * .12) % w
                p.drawLine(QPointF(px, py), QPointF(px - 2, py + 12 + z * 10))
            if g == "thunder" and (t % 7) < .12:
                p.fillRect(self.rect(), QColor(220, 210, 255, 45))
        elif g == "snow":
            p.setBrush(QColor(255, 255, 255, 190))
            for x, y, z in self.particles:
                py = (y * h + t * (22 + z * 35)) % h
                px = (x * w + math.sin(t + z * 9) * 18) % w
                p.drawEllipse(QPointF(px, py), 1.5 + z * 2.5, 1.5 + z * 2.5)
        elif g == "night":
            for x, y, z in self.particles:
                alpha = int(90 + 90 * math.sin(t * 1.5 + z * 20))
                p.setBrush(QColor(255, 255, 255, alpha) if dark else QColor(70, 80, 160, alpha))
                p.drawEllipse(QPointF(x * w, y * h * .7), 1 + z, 1 + z)
            p.setBrush(QColor(244, 231, 161, 170))
            p.drawEllipse(QRectF(w - 130, 90, 54, 54))
        p.setOpacity(1)
