"""Main window: sidebar on the left, banner header on top, one page per module."""

from datetime import datetime

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPen, QKeySequence, QShortcut
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QScrollArea, QButtonGroup,
                               QSizePolicy)

from . import theme as T
from .assets import pixmap, draw_cover, draw_contain
from .widgets import SidebarButton, Toast
from .pages.dashboard import DashboardPage
from .pages.artifacts import ArtifactsPage
from .pages.galleries import GalleriesPage
from .pages.visitors import VisitorsPage
from .pages.restoration import RestorationPage
from .pages.storage import StoragePage
from .pages.time_capsule import TimeCapsulePage
from .pages.history import HistoryPage

# key, sidebar label, glyph, banner image, banner title, banner subtitle
PAGES = [
    ("dashboard", "Dashboard", "dashboard", "header_banner.jpg", "MUSEUM 360",
     "Preserving our history… for future generations"),
    ("artifacts", "Artifacts", "artifacts", "header_artifacts.jpg", "Artifacts",
     "The whole collection · Linked List"),
    ("galleries", "Galleries & Exhibitions", "galleries", "header_galleries.jpg",
     "Galleries & Exhibitions", "Halls in an Array · showcases in a 2D Array"),
    ("visitors", "Visitors", "visitors", "header_visitors.jpg", "Visitors",
     "Entry line · Queue (first come, first served)"),
    ("restoration", "Restoration", "restoration", "header_restoration.jpg", "Restoration",
     "Requests handled in order · Queue"),
    ("storage", "Storage", "storage", "header_storage.jpg", "Storage",
     "Shelves · fixed-size Array"),
    ("time_capsule", "Time Capsule", "time_capsule", "header_timecapsule.jpg", "Time Capsule",
     "Stories kept for future generations · Linked List"),
    ("history", "Activity History", "history", "header_history.jpg", "Activity History",
     "Every action on a Stack · Undo the last one"),
]

PAGE_CLASSES = {
    "artifacts": ArtifactsPage,
    "galleries": GalleriesPage,
    "visitors": VisitorsPage,
    "restoration": RestorationPage,
    "storage": StoragePage,
    "time_capsule": TimeCapsulePage,
    "history": HistoryPage,
}


class Sidebar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(260)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 18, 6, 18)
        layout.setSpacing(4)

        brand = QWidget()
        brand.setFixedHeight(96)
        layout.addWidget(brand)
        layout.addSpacing(10)
        self.buttons = QButtonGroup(self)
        self.buttons.setExclusive(True)
        self.items = {}
        for key, label, glyph, *_ in PAGES:
            btn = SidebarButton(label, T.ICON[glyph])
            self.buttons.addButton(btn)
            self.items[key] = btn
            layout.addWidget(btn)
        layout.addStretch(1)
        self.saved = QLabel("●  Saved automatically")
        self.saved.setFont(T.body_font(12))
        self.saved.setStyleSheet(f"color: {T.BEIGE_DIM}; padding-left: 18px;")
        layout.addWidget(self.saved)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        draw_cover(p, r, pixmap("sidebar_bg.jpg"))
        shade = QLinearGradient(r.topLeft(), r.bottomLeft())
        shade.setColorAt(0, QColor(12, 8, 5, 235))
        shade.setColorAt(0.35, QColor(12, 8, 5, 175))
        shade.setColorAt(1, QColor(12, 8, 5, 215))
        p.fillRect(r, shade)
        p.setPen(QPen(QColor(T.BORDER_HI), 1))
        p.drawLine(r.topRight() + QRectF(0, 0, -0.5, 0).topLeft(), r.bottomRight())
        # brand block: Eye of Horus + name
        logo = QRectF(16, 22, 82, 58)
        draw_contain(p, logo, pixmap("logo_eye_of_horus.png"))
        p.setPen(QColor(T.GOLD_BRIGHT))
        p.setFont(T.display_font(23))
        p.drawText(QRectF(104, 26, 150, 30), Qt.AlignLeft | Qt.AlignVCenter, "MUSEUM")
        p.setFont(T.display_font(23))
        p.drawText(QRectF(104, 52, 150, 30), Qt.AlignLeft | Qt.AlignVCenter, "360")
        p.setPen(QColor(T.BEIGE_DIM))
        p.setFont(T.body_font(11))
        p.drawText(QRectF(18, 86, 230, 18), Qt.AlignLeft | Qt.AlignVCenter,
                   "Smart Museum Management System")


class HeaderBanner(QWidget):
    """Page header: module image, dark gradient for the text, title, subtitle,
    and the date + Undo controls on the right."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(168)
        self.image, self.title, self.subtitle, self.big = "", "", "", False
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 18, 24, 0)
        row.addStretch(1)
        right = QVBoxLayout()
        right.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.date_chip = QLabel()
        self.date_chip.setFont(T.body_font(13, 600))
        self.date_chip.setStyleSheet(
            f"background: rgba(14,10,7,190); color: {T.BEIGE}; border: 1px solid {T.BORDER_HI};"
            "border-radius: 16px; padding: 6px 14px;")
        self.undo_btn = QPushButton("↶  Undo")
        self.undo_btn.setProperty("kind", "primary")
        self.undo_btn.setCursor(Qt.PointingHandCursor)
        self.undo_btn.setFont(T.body_font(13, 600))
        top.addWidget(self.date_chip)
        top.addWidget(self.undo_btn)
        right.addLayout(top)
        right.addStretch(1)
        row.addLayout(right)

    def set_page(self, image, title, subtitle, big=False):
        self.image, self.title, self.subtitle, self.big = image, title, subtitle, big
        self.date_chip.setText("◷  " + datetime.now().strftime("%a, %b %d, %Y"))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        draw_cover(p, r, pixmap(self.image), align_y=0.55)
        fade = QLinearGradient(r.topLeft(), r.topRight())
        fade.setColorAt(0, QColor(10, 7, 4, 250))
        fade.setColorAt(0.33, QColor(10, 7, 4, 200))
        fade.setColorAt(0.62, QColor(10, 7, 4, 40))
        fade.setColorAt(1, QColor(10, 7, 4, 0))
        p.fillRect(r, fade)
        bottom = QLinearGradient(r.bottomLeft() - QRectF(0, 50, 0, 0).topLeft(), r.bottomLeft())
        bottom.setColorAt(0, QColor(14, 10, 7, 0))
        bottom.setColorAt(1, QColor(T.BG))
        p.fillRect(QRectF(r.left(), r.bottom() - 50, r.width(), 50), bottom)
        p.setPen(QPen(T.qcolor(T.GOLD, 120), 1))
        p.drawLine(r.bottomLeft() - QRectF(0, 1, 0, 0).topLeft(), r.bottomRight())

        x = 34
        p.setPen(QColor(T.GOLD_BRIGHT))
        p.setFont(T.display_font(46 if self.big else 36))
        p.drawText(QRectF(x, 26, r.width() * 0.6, 62), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        if self.big:
            p.setPen(QColor(T.BEIGE))
            p.setFont(T.display_font(17, bold=False))
            p.drawText(QRectF(x + 2, 84, r.width() * 0.6, 26), Qt.AlignLeft | Qt.AlignVCenter,
                       "Smart Museum Management System")
        p.setPen(QColor(T.BEIGE_DIM))
        f = T.body_font(15)
        f.setItalic(True)
        p.setFont(f)
        p.drawText(QRectF(x + 2, 112 if self.big else 88, r.width() * 0.6, 26),
                   Qt.AlignLeft | Qt.AlignVCenter, self.subtitle)


class MainWindow(QMainWindow):
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.setWindowTitle("MUSEUM 360 – Smart Museum Management System")
        self.setMinimumSize(1200, 720)

        central = QWidget()
        central.setObjectName("ContentArea")
        self.setCentralWidget(central)
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self.sidebar = Sidebar()
        row.addWidget(self.sidebar)
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        self.header = HeaderBanner()
        right.addWidget(self.header)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        row.addLayout(right, 1)

        self.toast = None
        self.pages = {}
        for key, label, glyph, *_ in PAGES:
            if key == "dashboard":
                page = DashboardPage(system)
                page.navigate.connect(self.quick_action)
            else:
                page = PAGE_CLASSES[key](self)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages[key] = (page, scroll)
            self.sidebar.items[key].clicked.connect(lambda _=False, k=key: self.show_page(k))

        self.toast = Toast(central)
        self.header.undo_btn.clicked.connect(self.undo)
        QShortcut(QKeySequence.Undo, self, activated=self.undo)     # Ctrl+Z
        self.current = None
        self.show_page("dashboard")

    # ---------------------------------------------------------------------
    def show_page(self, key):
        page, scroll = self.pages[key]
        info = next(p for p in PAGES if p[0] == key)
        self.header.set_page(info[3], info[4], info[5], big=(key == "dashboard"))
        self.sidebar.items[key].setChecked(True)
        page.refresh()
        self.stack.setCurrentWidget(scroll)
        self.current = key
        self.update_undo()

    def quick_action(self, key):
        self.show_page(key)
        self.pages[key][0].primary_action()

    def refresh_current(self):
        self.pages[self.current][0].refresh()
        self.update_undo()

    def update_undo(self):
        can = self.system.can_undo()
        self.header.undo_btn.setEnabled(can)
        self.header.undo_btn.setToolTip(
            f"Undo: {self.system.history.peek().description}" if can else "Nothing to undo")

    def undo(self):
        try:
            action = self.system.undo()
        except ValueError as e:
            self.toast.show_message(str(e), error=True)
            return
        self.refresh_current()
        self.toast.show_message(f"Undone: {action.description}")

    def notify(self, text, error=False):
        """Pages call this after an operation (success or validation error)."""
        self.toast.show_message(text, error)
        self.update_undo()
