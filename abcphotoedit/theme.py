"""Visual theme — amber-accent dark "glass" look, with adjustable text size.

Mirrors the attached mockup: near-black background, amber accent gradient
(#FF8A1E → #FFB445), rounded card panels with hairline borders, uppercase
letter-spaced section headers, pill tabs, gradient-fill sliders, and
monospace numeric readouts.

Text size is global and adjustable for accessibility (the app targets senior
users). ``set_scale()`` changes a multiplier applied to the app font, the
stylesheet sizes, and registered section-header fonts.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette

# --- Palette ---------------------------------------------------------------
ACCENT = "#FF8A1E"
ACCENT2 = "#FFB445"
ACCENT_TEXT = "#1c1206"
ACCENT_SOFT = "rgba(255,157,46,0.16)"
RING = "rgba(255,157,46,0.45)"

BG = "#0b0c10"
SURFACE = "#15161b"
CARD = "rgba(255,255,255,0.035)"
CARD_BORDER = "rgba(255,255,255,0.09)"
HAIRLINE = "rgba(255,255,255,0.07)"

TEXT = "#e7e9ec"
TEXT_DIM = "rgba(255,255,255,0.55)"
TEXT_MUTED = "rgba(255,255,255,0.32)"

MONO_FAMILY = "Consolas, 'Cascadia Mono', 'Courier New', monospace"
UI_FAMILY = "'Segoe UI', 'Microsoft JhengHei UI', 'PingFang TC', sans-serif"

# --- Font size levels (label key, scale multiplier) -----------------------
# "Small" is the original/baseline size; "Medium" is larger for readability.
SIZE_LEVELS = [
    ("Small", 1.0),
    ("Medium", 1.25),
]
DEFAULT_SCALE = 1.0

_scale = DEFAULT_SCALE


def set_scale(scale: float) -> None:
    global _scale
    _scale = scale


def get_scale() -> float:
    return _scale


def px(base: float) -> int:
    """Scale a base pixel size by the current text scale."""
    return max(1, round(base * _scale))


def base_point_size() -> float:
    return 9.0 * _scale


def app_font() -> QFont:
    f = QFont()
    f.setFamily("Segoe UI")
    f.setPointSizeF(base_point_size())
    return f


def apply_palette(app) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(BG))
    pal.setColor(QPalette.WindowText, QColor(TEXT))
    pal.setColor(QPalette.Base, QColor("#101116"))
    pal.setColor(QPalette.AlternateBase, QColor("#15161b"))
    pal.setColor(QPalette.Text, QColor(TEXT))
    pal.setColor(QPalette.Button, QColor("#16171d"))
    pal.setColor(QPalette.ButtonText, QColor(TEXT))
    pal.setColor(QPalette.Highlight, QColor(ACCENT))
    pal.setColor(QPalette.HighlightedText, QColor(ACCENT_TEXT))
    pal.setColor(QPalette.ToolTipBase, QColor("#1b1d24"))
    pal.setColor(QPalette.ToolTipText, QColor(TEXT))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor(120, 120, 124))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(110, 110, 114))
    pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(110, 110, 114))
    app.setPalette(pal)


def build_stylesheet() -> str:
    """Build the QSS, scaling font sizes and paddings to the current text scale."""
    # Sliders / handles grow with the text scale so they stay easy to grab.
    handle = px(15)
    half = handle // 2
    groove = px(5)

    return f"""
* {{
    font-family: {UI_FAMILY};
    outline: none;
}}

QMainWindow, QWidget {{
    background-color: {BG};
    color: {TEXT};
}}

/* ---- Toolbar ---- */
QToolBar {{
    background-color: #0d0e12;
    border: none;
    border-bottom: 1px solid {HAIRLINE};
    padding: {px(7)}px {px(10)}px;
    spacing: {px(4)}px;
}}
QToolBar::separator {{
    background: {HAIRLINE};
    width: 1px;
    margin: {px(4)}px {px(8)}px;
}}
QToolButton {{
    color: {TEXT};
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: {px(7)}px {px(13)}px;
    font-weight: 600;
    font-size: {px(12)}px;
}}
QToolButton:hover {{
    background: rgba(255,255,255,0.08);
    border: 1px solid {CARD_BORDER};
}}
QToolButton:pressed {{ background: rgba(255,255,255,0.04); }}
QToolButton:disabled {{ color: {TEXT_MUTED}; }}
QToolButton#primary {{
    color: {ACCENT_TEXT};
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {ACCENT2}, stop:1 {ACCENT});
    border: none;
    font-weight: 700;
}}
QToolButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #ffc46a, stop:1 #ff9a36);
}}
QToolButton#primary:disabled {{
    color: {TEXT_MUTED};
    background: rgba(255,255,255,0.06);
}}

/* ---- Tabs (pill switcher) ---- */
QTabWidget::pane {{
    border: none;
    background: {SURFACE};
}}
QTabBar {{ qproperty-drawBase: 0; }}
QTabBar::tab {{
    background: transparent;
    color: {TEXT_DIM};
    padding: {px(8)}px {px(20)}px;
    margin: {px(6)}px 2px {px(4)}px 2px;
    border-radius: 9px;
    font-weight: 600;
    font-size: {px(13)}px;
}}
QTabBar::tab:hover:!selected {{ color: {TEXT}; }}
QTabBar::tab:selected {{
    color: {ACCENT_TEXT};
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {ACCENT2}, stop:1 {ACCENT});
}}

/* ---- Cards (group boxes) ---- */
QGroupBox {{
    background: {CARD};
    border: 1px solid {CARD_BORDER};
    border-radius: 13px;
    margin-top: {px(16)}px;
    padding: {px(14)}px {px(12)}px {px(12)}px {px(12)}px;
    font-size: {px(10)}px;
    font-weight: 700;
    color: {TEXT_DIM};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    top: 2px;
    padding: 0 2px;
    letter-spacing: 2px;
}}

/* ---- Inputs ---- */
QComboBox, QSpinBox, QDoubleSpinBox {{
    background: rgba(255,255,255,0.05);
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    padding: {px(5)}px {px(9)}px;
    color: {TEXT};
    font-size: {px(13)}px;
    selection-background-color: {ACCENT};
    selection-color: {ACCENT_TEXT};
}}
QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    border: 1px solid {RING};
}}
QComboBox::drop-down {{ border: none; width: {px(20)}px; }}
QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {TEXT_DIM};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    selection-background-color: {ACCENT};
    selection-color: {ACCENT_TEXT};
    outline: none;
    padding: 4px;
}}

/* ---- Buttons ---- */
QPushButton {{
    background: rgba(255,255,255,0.06);
    color: {TEXT};
    border: 1px solid {CARD_BORDER};
    border-radius: 9px;
    padding: {px(7)}px {px(14)}px;
    font-weight: 600;
    font-size: {px(13)}px;
}}
QPushButton:hover {{ background: rgba(255,255,255,0.11); border: 1px solid {RING}; }}
QPushButton:pressed {{ background: rgba(255,255,255,0.04); }}
QPushButton:disabled {{ color: {TEXT_MUTED}; background: rgba(255,255,255,0.03); }}
QPushButton#primary {{
    color: {ACCENT_TEXT};
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {ACCENT2}, stop:1 {ACCENT});
    border: none;
    font-weight: 700;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #ffc46a, stop:1 #ff9a36);
}}
QPushButton#primary:disabled {{ color: {TEXT_MUTED}; background: rgba(255,255,255,0.06); }}

/* ---- Sliders ---- */
QSlider::groove:horizontal {{
    height: {groove}px;
    background: rgba(255,255,255,0.10);
    border-radius: {groove // 2}px;
}}
QSlider::sub-page:horizontal {{
    height: {groove}px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 {ACCENT}, stop:1 {ACCENT2});
    border-radius: {groove // 2}px;
}}
QSlider::add-page:horizontal {{
    height: {groove}px;
    background: rgba(255,255,255,0.08);
    border-radius: {groove // 2}px;
}}
QSlider::handle:horizontal {{
    width: {handle}px;
    height: {handle}px;
    margin: -{half}px 0;
    border-radius: {half}px;
    background: #ffffff;
    border: 1px solid rgba(0,0,0,0.35);
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT2};
    border: 1px solid {ACCENT};
}}

/* ---- Radios ---- */
QRadioButton {{ color: {TEXT}; spacing: {px(8)}px; padding: {px(3)}px; font-size: {px(13)}px; }}
QRadioButton::indicator {{
    width: {px(16)}px; height: {px(16)}px; border-radius: {px(9)}px;
    border: 1px solid {CARD_BORDER};
    background: rgba(255,255,255,0.05);
}}
QRadioButton::indicator:checked {{
    border: {px(5)}px solid {ACCENT};
    background: {ACCENT_TEXT};
}}

/* ---- Scrollbars ---- */
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 2px; }}
QScrollBar::handle:vertical {{
    background: rgba(255,255,255,0.14);
    border-radius: 5px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: rgba(255,255,255,0.24); }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollArea {{ border: none; background: transparent; }}

/* ---- Status bar / tooltip / menus ---- */
QStatusBar {{
    background: #0d0e12;
    color: {TEXT_DIM};
    border-top: 1px solid {HAIRLINE};
    font-size: {px(12)}px;
}}
QStatusBar::item {{ border: none; }}
QToolTip {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {CARD_BORDER};
    border-radius: 6px;
    padding: {px(5)}px {px(8)}px;
    font-size: {px(12)}px;
}}

/* ---- Labels ---- */
/* Explicit size so labels never inherit a card's small title font. */
QLabel {{ background: transparent; color: {TEXT}; font-size: {px(13)}px; }}
QLabel#sectionHeader {{
    color: {TEXT_DIM};
    font-size: {px(10)}px;
    font-weight: 700;
    letter-spacing: 2px;
}}
QLabel#hint {{ color: {TEXT_DIM}; font-size: {px(12)}px; }}
QLabel#hintGood {{ color: #7fdca0; font-size: {px(12)}px; }}
QLabel#hintWarn {{ color: {ACCENT2}; font-size: {px(12)}px; }}
QLabel#mono {{ color: {TEXT_DIM}; font-family: {MONO_FAMILY}; font-size: {px(12)}px; }}
QLabel#valueGood {{ color: #7fdca0; font-weight: 700; font-size: {px(13)}px; }}
QLabel#valueWarn {{ color: {ACCENT2}; font-weight: 700; font-size: {px(13)}px; }}

/* Monospace amber readout chips on each slider. */
QDoubleSpinBox#valueChip {{
    font-family: {MONO_FAMILY};
    color: {ACCENT2};
    font-size: {px(12)}px;
    background: rgba(255,255,255,0.05);
    border: 1px solid {CARD_BORDER};
    border-radius: 7px;
    padding: {px(3)}px {px(7)}px;
}}
QLabel#qualityValue {{ color: {ACCENT2}; font-family: {MONO_FAMILY}; font-weight: 600; font-size: {px(13)}px; }}
"""
