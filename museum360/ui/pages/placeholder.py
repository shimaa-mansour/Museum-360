"""Temporary page for modules that are built in Step 4."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel

from .. import theme as T
from ..widgets import Card


class PlaceholderPage(QWidget):
    def __init__(self, title, glyph, structures, features, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        card = Card(title, glyph)
        text = QLabel(
            f"<p style='color:{T.BEIGE_DIM}'>This page is built in Step 4.</p>"
            f"<p><b style='color:{T.GOLD}'>Data structures:</b> {structures}</p>"
            f"<p><b style='color:{T.GOLD}'>Features:</b> {features}</p>")
        text.setWordWrap(True)
        text.setTextFormat(Qt.RichText)
        text.setFont(T.body_font(15))
        card.body.addWidget(text)
        root.addWidget(card)
        root.addStretch(1)

    def refresh(self):
        pass
