from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from ui import anim, theme
from ui.components.loading_widget import Loader
from ui.components.widgets import Button, label

SUGGESTIONS = ["Explain today's weather.", "What should I wear?",
               "Should I carry an umbrella?", "Is it good for outdoor activities?",
               "Summarize the five-day forecast."]


class Bubble(QWidget):
    def __init__(self, role, text, reveal=False):
        super().__init__()
        self.role, self.full = role, text
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        frame = QWidget()
        frame.setObjectName("bubble")
        frame.setAttribute(Qt.WA_StyledBackground)
        frame.setMaximumWidth(620)
        self.frame = frame
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 10)
        if role == "assistant":
            box.addWidget(label("✦ AI-GENERATED RECOMMENDATION", "badge"))
        elif role == "error":
            box.addWidget(label("⚠ ASSISTANT UNAVAILABLE", "badge"))
        self.text = label("", "", wrap=True)
        self.text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.text.setMinimumWidth(min(560, max(120, len(text) * 8)))
        box.addWidget(self.text)
        if role == "user":
            row.addStretch()
        row.addWidget(frame)
        if role != "user":
            row.addStretch()
        self.restyle()
        if reveal and anim.enabled:
            self._pos = 0
            self._timer = QTimer(self, interval=16, timeout=self._type)
            self._timer.start()
        else:
            self.text.setText(text)

    def _type(self):
        self._pos += max(2, len(self.full) // 150)
        self.text.setText(self.full[:self._pos])
        if self._pos >= len(self.full):
            self._timer.stop()

    def restyle(self):
        key, alpha = {"user": ("accent", 80), "error": ("accent2", 70)}.get(
            self.role, ("card", 230))
        self.frame.setStyleSheet(
            f"#bubble{{background:{theme.color(key, alpha).name(theme.QColor.HexArgb)};"
            "border-radius:16px;}")


class AIAssistant(QWidget):
    def __init__(self, on_send, on_clear):
        super().__init__()
        self.on_send = on_send
        box = QVBoxLayout(self)
        head = QHBoxLayout()
        head.addWidget(label("AI Weather Assistant", "title"))
        head.addStretch()
        head.addWidget(Button("Clear conversation", on_click=on_clear))
        box.addLayout(head)
        self.context = label("", "muted", True)
        box.addWidget(self.context)

        holder = QWidget()
        self.messages = QVBoxLayout(holder)
        self.messages.addStretch()
        self.scroll = anim.SmoothScrollArea(holder)
        self.scroll.verticalScrollBar().rangeChanged.connect(
            lambda low, hi: (low, self.scroll.verticalScrollBar().setValue(hi))[1])
        box.addWidget(self.scroll, 1)
        self.typing = Loader(dots=True)
        box.addWidget(self.typing)

        grid = QGridLayout()
        self.chips = []
        for i, q in enumerate(SUGGESTIONS):
            chip = Button(q, on_click=lambda q=q: self._submit(q))
            self.chips.append(chip)
            grid.addWidget(chip, i // 3, i % 3)
        box.addLayout(grid)

        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setObjectName("plain")
        self.input.setMaxLength(500)
        self.input.setPlaceholderText("Ask about the weather…")
        self.input.returnPressed.connect(lambda: self._submit(self.input.text()))
        self.send = Button("Send ➤", primary=True,
                           on_click=lambda: self._submit(self.input.text()))
        row.addWidget(self.input, 1)
        row.addWidget(self.send)
        box.addLayout(row)

    def _submit(self, text):
        text = text.strip()
        if text and self.send.isEnabled():
            self.input.clear()
            self.on_send(text)

    def add(self, role, text, reveal=False):
        bubble = Bubble(role, text, reveal)
        self.messages.addWidget(bubble)
        anim.fade_in(bubble, 280)

    def clear(self):
        while self.messages.count() > 1:
            widget = self.messages.takeAt(1).widget()
            widget.hide()
            widget.deleteLater()

    def restyle(self):
        for bubble in self.findChildren(Bubble):
            bubble.restyle()

    def set_state(self, busy, enabled):
        self.typing.setVisible(busy)
        for w in (self.send, self.input, *self.chips):
            w.setEnabled(enabled and not busy)
