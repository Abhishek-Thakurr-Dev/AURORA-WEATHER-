from PySide6.QtGui import QColor

THEMES = {
    "dark": dict(bg="#0A1020", bg2="#111A2D", card="#18243A", accent="#61C8FF",
                 accent2="#A99AFB", text="#F7FAFF", muted="#96A7C2",
                 line="#2A3A55", success="#43D3A3", warning="#FFCA75"),
    "light": dict(bg="#EDF4FB", bg2="#E1EBF7", card="#FFFFFF", accent="#2F7FF7",
                  accent2="#8067DA", text="#17233A", muted="#687891",
                  line="#D3DEEC", success="#16866A", warning="#B56D12"),
}
_name = "dark"


def set_theme(name: str):
    global _name
    _name = name if name in THEMES else "dark"


def is_dark() -> bool:
    return _name == "dark"


def color(key: str, alpha: int = 255) -> QColor:
    c = QColor(THEMES[_name][key])
    c.setAlpha(alpha)
    return c


def stylesheet() -> str:
    t = THEMES[_name]
    return f"""
    * {{ font-family: 'Segoe UI Variable', 'Segoe UI', 'Inter', sans-serif; font-size: 14px; }}
    QLabel, QCheckBox {{ color: {t['text']}; background: transparent; }}
    QLabel#muted {{ color: {t['muted']}; line-height: 150%; }}
    QLabel#title {{ font-size: 26px; font-weight: 700; letter-spacing: -0.3px; }}
    QLabel#section {{ font-size: 17px; font-weight: 700; letter-spacing: -0.1px; }}
    QLabel#value {{ font-size: 24px; font-weight: 700; letter-spacing: -0.4px; }}
    QLabel#badge {{ color: {t['accent2']}; font-size: 10px; font-weight: 800; letter-spacing: 0.8px; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ background: transparent; width: 9px; margin: 4px 2px 4px 2px; }}
    QScrollBar::handle:vertical {{ background: {t['line']}; border-radius: 3px; min-height: 48px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['accent']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QComboBox, QLineEdit#plain {{ color: {t['text']}; background: {t['card']};
        border: 1px solid {t['line']}; border-radius: 12px; padding: 8px 12px; }}
    QComboBox:hover, QLineEdit#plain:hover {{ border: 1px solid {t['accent']}; }}
    QComboBox QAbstractItemView {{ color: {t['text']}; background: {t['card']};
        border: 1px solid {t['line']}; border-radius: 10px; padding: 6px;
        selection-background-color: {t['accent']}; }}
    QListView {{ color: {t['text']}; background: {t['card']}; border: 1px solid {t['line']}; }}
    QCheckBox {{ spacing: 9px; }}
    QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid {t['line']};
        border-radius: 5px; background: {t['card']}; }}
    QCheckBox::indicator:checked {{ background: {t['accent']}; border: 1px solid {t['accent']}; }}
    QToolTip {{ color: {t['text']}; background: {t['card']}; border: 1px solid {t['line']};
        border-radius: 8px; padding: 8px; }}
    """
