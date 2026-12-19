"""Colors, fonts and the Qt stylesheet for the pharaonic theme."""

import os

from PySide6.QtGui import QFontDatabase, QFont, QColor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, "assets")

# ---- palette --------------------------------------------------------------
BG = "#0E0A07"            # window background (near black)
BG_2 = "#16100B"          # content background
CARD = "#1A130D"          # panels / cards
CARD_2 = "#221910"        # raised elements inside cards
BORDER = "#5A4222"        # thin bronze border
BORDER_HI = "#8C6A32"
GOLD = "#D9AE45"          # accents, titles, icons
GOLD_BRIGHT = "#F2CF6B"
GOLD_DIM = "#A57F2C"
BEIGE = "#EADCC0"         # main text
BEIGE_DIM = "#B5A586"     # secondary text
MUTED = "#7E7059"

# chart colors validated against CARD (dataviz validator, dark mode)
CHART_GOLD = "#C4952F"
CHART_LAPIS = "#5B8BD6"

# status pills
PILL_EXHIBITION = "#D9AE45"
PILL_WORKSHOP = "#8E6CC9"
PILL_TOUR = "#4FA36B"
DANGER = "#C9553F"
SUCCESS = "#5FAE6E"

# ---- hieroglyph icons (Noto Sans Egyptian Hieroglyphs) ------------------------
ICON = {
    "dashboard": "\U00013250",    # house
    "artifacts": "\U000131A3",    # scarab
    "galleries": "\U00013257",    # temple enclosure
    "visitors": "\U000130BB",     # walking legs
    "restoration": "\U00013338",  # hoe (tool)
    "storage": "\U0001326F",      # shrine / chest
    "time_capsule": "\U000132F9", # ankh (eternal life)
    "history": "\U000133DE",      # scribe's palette (records)
    "eye": "\U00013080",          # eye of Horus
}

FAMILY_DISPLAY = "Cinzel"
FAMILY_GLYPH = "Noto Sans Egyptian Hieroglyphs"
FAMILY_BODY = "Segoe UI"


def load_fonts():
    """Register the bundled fonts (OFL licensed, in assets/fonts)."""
    global FAMILY_DISPLAY, FAMILY_GLYPH, FAMILY_BODY
    folder = os.path.join(ASSETS, "fonts")
    for name in ("Cinzel-Regular.ttf", "Cinzel-Bold.ttf",
                 "NotoSansEgyptianHieroglyphs.ttf"):
        QFontDatabase.addApplicationFont(os.path.join(folder, name))
    families = set(QFontDatabase.families())
    if "Segoe UI" not in families:                 # Linux / macOS fallback
        for candidate in ("Inter", "Helvetica Neue", "DejaVu Sans", "Arial"):
            if candidate in families:
                FAMILY_BODY = candidate
                break


def display_font(size, bold=True):
    f = QFont(FAMILY_DISPLAY)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def body_font(size, weight=QFont.Normal):
    f = QFont(FAMILY_BODY)
    f.setPixelSize(size)
    f.setWeight(QFont.Weight(weight))
    return f


def glyph_font(size):
    f = QFont(FAMILY_GLYPH)
    f.setPixelSize(size)
    return f


def qcolor(hex_color, alpha=255):
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def stylesheet():
    return f"""
    QWidget {{ color: {BEIGE}; }}
    QMainWindow, #ContentArea {{ background: {BG}; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QToolTip {{
        background: {CARD_2}; color: {BEIGE};
        border: 1px solid {GOLD_DIM}; padding: 6px 8px; border-radius: 6px;
    }}
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px; }}
    QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {GOLD_DIM}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 4px; }}
    QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 3px; min-width: 30px; }}

    QPushButton {{
        background: {CARD_2}; color: {BEIGE};
        border: 1px solid {BORDER}; border-radius: 8px; padding: 8px 16px;
    }}
    QPushButton:hover {{ border-color: {GOLD}; color: {GOLD_BRIGHT}; }}
    QPushButton:pressed {{ background: {BG}; }}
    QPushButton:disabled {{ color: {MUTED}; border-color: #3a2c19; }}
    QPushButton[kind="primary"] {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {GOLD_BRIGHT}, stop:1 {GOLD_DIM});
        color: #1A1006; border: 1px solid {GOLD_BRIGHT}; font-weight: 600;
    }}
    QPushButton[kind="primary"]:hover {{ background: {GOLD_BRIGHT}; color: #1A1006; }}
    QPushButton[kind="primary"]:disabled {{
        background: {CARD_2}; color: {MUTED}; border: 1px solid #3a2c19;
    }}
    QPushButton[kind="danger"] {{ border-color: {DANGER}; color: #F0B5A8; }}
    QPushButton[kind="danger"]:hover {{ background: {DANGER}; color: white; }}

    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox {{
        background: {BG}; color: {BEIGE};
        border: 1px solid {BORDER}; border-radius: 8px; padding: 7px 10px;
        selection-background-color: {GOLD_DIM};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus {{
        border-color: {GOLD};
    }}
    QComboBox::drop-down {{ border: none; width: 24px; }}
    QComboBox QAbstractItemView {{
        background: {CARD_2}; border: 1px solid {BORDER}; selection-background-color: {GOLD_DIM};
    }}

    QTableWidget, QTableView, QListWidget {{
        background: {CARD}; alternate-background-color: #1E160F;
        border: 1px solid {BORDER}; border-radius: 10px; gridline-color: transparent;
        selection-background-color: rgba(217, 174, 69, 60); selection-color: {GOLD_BRIGHT};
    }}
    QTableView::item {{ padding: 6px; border-bottom: 1px solid #2A1F14; }}
    QHeaderView::section {{
        background: {CARD_2}; color: {GOLD}; border: none;
        border-bottom: 1px solid {BORDER}; padding: 8px; font-weight: 600;
    }}
    QTableCornerButton::section {{ background: {CARD_2}; border: none; }}

    QMessageBox, QDialog {{ background: {CARD}; }}
    QLabel#muted {{ color: {BEIGE_DIM}; }}
    """
