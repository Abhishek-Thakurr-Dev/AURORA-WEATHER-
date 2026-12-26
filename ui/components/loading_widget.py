import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QWidget

from ui import theme


class Loader(QWidget):
    """Spinner, or three bouncing dots for the AI typing indicator."""

    def __init__(self, dots=False, size=28):
        super().__init__()
        self.dots, self.t = dots, 0.0
        self.setFixedSize(size * 2 if dots else size, size)
        self._timer = QTimer(self, interval=33, timeout=self._tick)
        self.hide()

    def _tick(self):
        self.t += 0.15
        self.update()

    def showEvent(self, _event):
        self._timer.start()

    def hideEvent(self, _event):
        self._timer.stop()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.dots:
            p.setPen(Qt.NoPen)
            p.setBrush(theme.color("accent2"))
            for i in range(3):
                y = self.height() / 2 - max(0, math.sin(self.t * 2 - i * .8)) * 7
                p.drawEllipse(QPointF(10 + i * 16, y + 3), 4.5, 4.5)
        else:
            p.setPen(QPen(theme.color("accent"), 3.5, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(4, 4, self.width() - 8, self.height() - 8),
                      int(-self.t * 16 * 60), 270 * 16)
