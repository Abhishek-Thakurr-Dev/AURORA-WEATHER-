from ui.components.widgets import Card, label


class StatCard(Card):
    def __init__(self, icon, title, detail):
        super().__init__(spacing=4, margins=16)
        self.box.addWidget(label(f"{icon}  {title}", "muted"))
        self.value = label("—", "value")
        self.box.addWidget(self.value)
        self.box.addWidget(label(detail, "muted", True))
