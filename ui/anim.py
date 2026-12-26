"""Animation helpers. Everything collapses to instant when animations are off."""
from PySide6.QtCore import QEasingCurve, QTimer, QVariantAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect, QScrollArea

enabled = True


def animate(owner, start, end, ms, on_value, on_done=None, curve=QEasingCurve.OutCubic):
    if not enabled or start == end:  # Qt emits nothing when start == end
        on_value(end)
        if on_done:
            on_done()
        return None
    a = QVariantAnimation(owner)
    a.setStartValue(start)
    a.setEndValue(end)
    a.setDuration(ms)
    a.setEasingCurve(curve)
    a.valueChanged.connect(on_value)
    if on_done:
        a.finished.connect(on_done)
    a.start(QVariantAnimation.DeleteWhenStopped)
    return a


def fade_in(widget, ms=320, delay=0):
    if not enabled:
        widget.setGraphicsEffect(None)
        return
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)

    def start():
        if widget.graphicsEffect() is effect:
            animate(effect, 0.0, 1.0, ms, effect.setOpacity,
                    lambda: widget.setGraphicsEffect(None))
    QTimer.singleShot(delay, widget, start)


class SmoothScrollArea(QScrollArea):
    def __init__(self, content):
        super().__init__()
        self.setWidgetResizable(True)
        self.setWidget(content)
        self.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)
        self._target, self._anim = 0, None

    def wheelEvent(self, event):
        if not enabled or event.angleDelta().y() == 0:
            return super().wheelEvent(event)
        bar = self.verticalScrollBar()
        running = self._anim is not None
        base = self._target if running else bar.value()
        self._target = max(0, min(bar.maximum(), base - event.angleDelta().y()))
        if running:
            self._anim.stop()
        self._anim = animate(self, bar.value(), self._target, 260,
                             lambda v: bar.setValue(int(v)), self._finished)
        event.accept()

    def _finished(self):
        self._anim = None
