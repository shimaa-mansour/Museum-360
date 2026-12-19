"""Dashboard: headline numbers, collection split, visitor trend, events,
quote banner and quick actions. Every number is computed from the data
structures through MuseumSystem.stats()."""

from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QLinearGradient
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                               QLabel, QFrame)

from .. import theme as T
from ..assets import pixmap, draw_cover
from ..widgets import (Card, StatCard, DonutChart, LineChart, ImagePanel,
                       EventItem, QuickAction, paint_card)


class QuoteBanner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(150)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        draw_cover(p, r, pixmap("quote_banner.jpg"), radius=14, align_y=0.62)
        shade = QLinearGradient(r.topLeft(), r.topRight())
        shade.setColorAt(0, QColor(10, 6, 3, 215))
        shade.setColorAt(0.65, QColor(10, 6, 3, 120))
        shade.setColorAt(1, QColor(10, 6, 3, 10))
        p.setBrush(shade)
        p.setPen(QColor(T.BORDER_HI))
        p.drawRoundedRect(r, 14, 14)
        p.setPen(QColor(T.BEIGE))
        p.setFont(T.display_font(19, bold=False))
        text_rect = r.adjusted(26, 14, -r.width() * 0.22, -14)
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap,
                   "“History is not just about the past,\nbut a bridge to the future.”")


class DashboardPage(QWidget):
    navigate = Signal(str)

    def __init__(self, system, parent=None):
        super().__init__(parent)
        self.system = system
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 20)
        root.setSpacing(16)

        # ---- row 1: headline numbers ------------------------------------
        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.card_total = StatCard("Total Artifacts", T.ICON["artifacts"])
        self.card_exhibited = StatCard("Exhibited", T.ICON["galleries"])
        self.card_storage = StatCard("In Storage", T.ICON["storage"])
        self.card_restoration = StatCard("In Restoration", T.ICON["restoration"])
        self.card_visitors = StatCard("Total Visitors", T.ICON["visitors"])
        for c in (self.card_total, self.card_exhibited, self.card_storage,
                  self.card_restoration, self.card_visitors):
            cards.addWidget(c)
        root.addLayout(cards)

        # ---- row 2: overview + events ------------------------------------
        middle = QHBoxLayout()
        middle.setSpacing(18)

        overview = Card("Museum Overview", T.ICON["eye"])
        ov = QHBoxLayout()
        ov.setSpacing(18)
        medallion = ImagePanel("dashboard_medallion.png", mode="contain")
        medallion.setFixedSize(196, 196)
        ov.addWidget(medallion, 0, Qt.AlignVCenter)
        charts = QVBoxLayout()
        charts.setSpacing(8)
        self.donut = DonutChart()
        self.donut.setFixedHeight(116)
        self.trend = LineChart("Visitors · last 7 days (today so far)")
        self.trend.setMinimumHeight(150)
        charts.addWidget(self.donut)
        charts.addWidget(self.trend, 1)
        ov.addLayout(charts, 1)
        overview.body.addLayout(ov)
        middle.addWidget(overview, 58)

        events = Card("Upcoming Events", T.ICON["time_capsule"])
        self.events_box = QVBoxLayout()
        self.events_box.setSpacing(6)
        events.body.addLayout(self.events_box)
        events.body.addStretch(1)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {T.BORDER};")
        events.body.addWidget(line)
        self.tour_label = QLabel()
        self.tour_label.setFont(T.body_font(13))
        self.tour_label.setStyleSheet(f"color: {T.BEIGE_DIM};")
        self.tour_label.setWordWrap(True)
        events.body.addWidget(self.tour_label)
        middle.addWidget(events, 42)
        root.addLayout(middle, 1)

        # ---- row 3: quote + quick actions --------------------------------
        bottom = QHBoxLayout()
        bottom.setSpacing(18)
        bottom.addWidget(QuoteBanner(), 50)

        actions = Card("Quick Actions", "\U000132BD")
        grid = QHBoxLayout()
        grid.setSpacing(12)
        for text, glyph, target in (
                ("Add Artifact", T.ICON["artifacts"], "artifacts"),
                ("New Visitor", T.ICON["visitors"], "visitors"),
                ("Create Exhibition", T.ICON["galleries"], "galleries"),
                ("Submit Restoration", T.ICON["restoration"], "restoration")):
            btn = QuickAction(text, glyph)
            btn.clicked.connect(lambda _=False, t=target: self.navigate.emit(t))
            grid.addWidget(btn)
        cat = ImagePanel("bastet_statue.png", mode="contain")
        cat.setFixedWidth(64)
        grid.addWidget(cat)
        actions.body.addLayout(grid)
        bottom.addWidget(actions, 50)
        root.addLayout(bottom)

    # ---------------------------------------------------------------------
    def refresh(self):
        s = self.system.stats()
        self.card_total.set(s["total_artifacts"], f"{s['galleries']} galleries")
        self.card_exhibited.set(s["exhibited"], f"{s['exhibited_pct']}% of collection")
        self.card_storage.set(s["in_storage"],
                              f"{s['storage_used']} / {s['storage_capacity']} shelves used")
        self.card_restoration.set(s["pending_restoration"] + s["under_restoration"],
                                  f"{s['pending_restoration']} waiting · "
                                  f"{s['under_restoration']} active")
        self.card_visitors.set(s["total_visitors"],
                               f"{s['visitors_today']} today · {s['waiting_visitors']} in line")

        self.donut.set_data([("Exhibited", s["exhibited"], T.CHART_GOLD),
                             ("In Storage", s["in_storage"], T.CHART_LAPIS)],
                            str(s["total_artifacts"]), "artifacts")
        labels, counts = self.system.visitors.weekly_trend()
        self.trend.set_data(labels, [counts.get(i) for i in range(counts.capacity())])

        while self.events_box.count():
            item = self.events_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for event in self.system.events.all():
            self.events_box.addWidget(EventItem(event))

        current = self.system.tours.current()
        if current is None:
            self.tour_label.setText("No guided tours scheduled.")
        else:
            order = " → ".join(t.name for t in self.system.tours.all())
            self.tour_label.setText(f"<b style='color:{T.GOLD}'>Tour cycle:</b> {order}")
