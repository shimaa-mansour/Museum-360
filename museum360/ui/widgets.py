"""Reusable themed widgets: cards, stat tiles, charts, banner, buttons."""

from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QTimer, QSize
from PySide6.QtGui import (QPainter, QPainterPath, QColor, QPen, QBrush,
                           QLinearGradient, QRadialGradient, QFontMetrics)
from PySide6.QtWidgets import (QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                               QPushButton, QToolTip, QSizePolicy, QGraphicsOpacityEffect)

from . import theme as T
from .assets import pixmap, draw_cover, draw_contain


# ---------------------------------------------------------------------------
# Hieroglyph icon
# ---------------------------------------------------------------------------
def paint_glyph(painter, rect, glyph, size, color, stroke=0.9):
    """Hieroglyph outlines are very thin; drawing the glyph as a path with an
    extra stroke makes it readable at icon sizes."""
    font = T.glyph_font(size)
    fm = QFontMetrics(font)
    path = QPainterPath()
    w = fm.horizontalAdvance(glyph)
    x = rect.center().x() - w / 2
    y = rect.center().y() + (fm.ascent() - fm.descent()) / 2
    path.addText(QPointF(x, y), font, glyph)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), stroke, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(QColor(color))
    painter.drawPath(path)
    painter.restore()


class GlyphIcon(QWidget):
    """A hieroglyph inside an optional gold ring."""

    def __init__(self, glyph, size=48, ring=True, parent=None):
        super().__init__(parent)
        self.glyph, self.ring = glyph, ring
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        if self.ring:
            g = QRadialGradient(r.center(), r.width() / 2)
            g.setColorAt(0, T.qcolor(T.GOLD, 40))
            g.setColorAt(1, T.qcolor(T.GOLD, 8))
            p.setBrush(g)
            p.setPen(QPen(T.qcolor(T.GOLD, 150), 1.2))
            p.drawEllipse(r)
        paint_glyph(p, r, self.glyph, int(r.height() * 0.58), T.GOLD_BRIGHT)


# ---------------------------------------------------------------------------
# Card
# ---------------------------------------------------------------------------
def paint_card(painter, rect, radius=14, highlight=True):
    rect = QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)
    g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    g.setColorAt(0, QColor("#21180F"))
    g.setColorAt(1, QColor("#15100A"))
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(g)
    painter.setPen(QPen(QColor(T.BORDER), 1))
    painter.drawRoundedRect(rect, radius, radius)
    if highlight:                      # thin gold sheen along the top edge
        sheen = QLinearGradient(rect.topLeft(), rect.topRight())
        sheen.setColorAt(0, T.qcolor(T.GOLD, 0))
        sheen.setColorAt(0.5, T.qcolor(T.GOLD, 150))
        sheen.setColorAt(1, T.qcolor(T.GOLD, 0))
        painter.setPen(QPen(QBrush(sheen), 1))
        painter.drawLine(QPointF(rect.left() + radius, rect.top() + 0.5),
                         QPointF(rect.right() - radius, rect.top() + 0.5))


class Card(QFrame):
    """Rounded panel with an optional title row (glyph + title + right widget)."""

    def __init__(self, title=None, glyph=None, right=None, margins=18, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(margins, margins - 4, margins, margins)
        outer.setSpacing(12)
        if title:
            row = QHBoxLayout()
            row.setSpacing(10)
            if glyph:
                row.addWidget(GlyphIcon(glyph, 30, ring=False))
            label = QLabel(title)
            label.setFont(T.display_font(17))
            label.setStyleSheet(f"color: {T.GOLD};")
            row.addWidget(label)
            row.addStretch(1)
            if right is not None:
                row.addWidget(right)
            outer.addLayout(row)
        self.body = QVBoxLayout()
        self.body.setSpacing(10)
        outer.addLayout(self.body, 1)

    def paintEvent(self, _):
        p = QPainter(self)
        paint_card(p, self.rect())


# ---------------------------------------------------------------------------
# Stat card
# ---------------------------------------------------------------------------
class StatCard(QFrame):
    def __init__(self, title, glyph, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(98)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 12, 10)
        row.setSpacing(12)
        row.addWidget(GlyphIcon(glyph, 48))
        col = QVBoxLayout()
        col.setSpacing(0)
        self.title = QLabel(title)
        self.title.setFont(T.body_font(13))
        self.title.setStyleSheet(f"color: {T.BEIGE};")
        self.value = QLabel("0")
        self.value.setFont(T.display_font(30))
        self.value.setStyleSheet(f"color: {T.GOLD_BRIGHT};")
        self.caption = QLabel("")
        self.caption.setFont(T.body_font(11))
        self.caption.setStyleSheet(f"color: {T.BEIGE_DIM};")
        for label in (self.title, self.value, self.caption):
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            label.setMinimumWidth(0)
            col.addWidget(label)
        row.addLayout(col, 1)

    def set(self, value, caption=""):
        self.value.setText(f"{value:,}")
        self.caption.setText(caption)
        self.caption.setVisible(bool(caption))

    def paintEvent(self, _):
        paint_card(QPainter(self), self.rect(), radius=12)


# ---------------------------------------------------------------------------
# Donut chart
# ---------------------------------------------------------------------------
class DonutChart(QWidget):
    """Two-or-more segment donut with a 2px gap between segments, a legend
    with values (identity never by color alone) and hover tooltips."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.segments = []            # (label, value, color)
        self.center_text = ("", "")
        self.setMouseTracking(True)
        self.setMinimumSize(300, 160)

    def set_data(self, segments, center_value, center_label):
        self.segments = segments
        self.center_text = (center_value, center_label)
        self.update()

    def _ring_rect(self):
        side = min(self.height() - 8, self.width() * 0.45)
        return QRectF(4, (self.height() - side) / 2, side, side)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ring = self._ring_rect()
        total = sum(v for _, v, _ in self.segments) or 1
        thickness = ring.width() * 0.16
        inner = ring.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2)
        start = 90 * 16
        gap = 2 * 16 if len([s for s in self.segments if s[1]]) > 1 else 0
        for _, value, color in self.segments:
            if value <= 0:
                continue
            span = -int(360 * 16 * value / total)
            p.setPen(QPen(QColor(color), thickness, Qt.SolidLine, Qt.FlatCap))
            p.drawArc(inner, start - gap // 2, span + gap)
            start += span
        # center label
        p.setPen(QColor(T.BEIGE))
        p.setFont(T.display_font(int(ring.height() * 0.2)))
        top = QRectF(ring.left(), ring.center().y() - ring.height() * 0.2, ring.width(), ring.height() * 0.24)
        p.drawText(top, Qt.AlignCenter, self.center_text[0])
        p.setPen(QColor(T.BEIGE_DIM))
        p.setFont(T.body_font(11))
        p.drawText(QRectF(ring.left(), top.bottom(), ring.width(), 18), Qt.AlignCenter,
                   self.center_text[1])
        # legend: swatch, label, value, percent (text in text colors)
        x = ring.right() + 22
        y = ring.center().y() - len(self.segments) * 17
        for label, value, color in self.segments:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x, y + 6, 12, 12), 3, 3)
            p.setPen(QColor(T.BEIGE))
            p.setFont(T.body_font(14))
            p.drawText(QRectF(x + 22, y, 130, 24), Qt.AlignVCenter | Qt.AlignLeft, label)
            p.setFont(T.body_font(14, 600))
            pct = round(100 * value / total)
            p.drawText(QRectF(x + 22, y, self.width() - x - 26, 24),
                       Qt.AlignVCenter | Qt.AlignRight, f"{value}  ·  {pct}%")
            y += 34

    def mouseMoveEvent(self, e):
        ring = self._ring_rect()
        c = ring.center()
        dx, dy = e.position().x() - c.x(), e.position().y() - c.y()
        dist = (dx * dx + dy * dy) ** 0.5
        if not (ring.width() * 0.3 < dist < ring.width() / 2 + 4):
            QToolTip.hideText()
            return
        import math
        angle = (90 - math.degrees(math.atan2(-dy, dx))) % 360   # clockwise from top
        total = sum(v for _, v, _ in self.segments) or 1
        acc = 0
        for label, value, _ in self.segments:
            acc += 360 * value / total
            if angle <= acc:
                QToolTip.showText(e.globalPosition().toPoint(),
                                  f"{label}: {value} ({round(100 * value / total)}%)", self)
                return


# ---------------------------------------------------------------------------
# Line chart
# ---------------------------------------------------------------------------
class LineChart(QWidget):
    """Single-series line with markers, a soft area fill, recessive grid,
    and a crosshair + tooltip on hover."""

    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.title = title
        self.labels, self.values = [], []
        self.hover = -1
        self.setMouseTracking(True)
        self.setMinimumHeight(150)

    def set_data(self, labels, values):
        self.labels, self.values = list(labels), list(values)
        self.update()

    def _plot_rect(self):
        return QRectF(40, 30, self.width() - 52, self.height() - 56)

    def _nice_max(self):
        top = max(self.values or [1])
        step = 10 ** max(0, len(str(int(top))) - 1)
        return max(step, ((int(top) // step) + 1) * step)

    def _points(self):
        r = self._plot_rect()
        n = len(self.values)
        vmax = self._nice_max()
        pts = []
        for i, v in enumerate(self.values):
            x = r.left() + (r.width() * i / (n - 1) if n > 1 else r.width() / 2)
            y = r.bottom() - r.height() * v / vmax
            pts.append(QPointF(x, y))
        return pts

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self._plot_rect()
        p.setFont(T.display_font(14))
        p.setPen(QColor(T.BEIGE))
        p.drawText(QRectF(0, 0, self.width(), 22), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        if not self.values:
            return
        vmax = self._nice_max()
        p.setFont(T.body_font(11))
        for k in range(3):                               # 0, half, max
            v = vmax * k / 2
            y = r.bottom() - r.height() * k / 2
            p.setPen(QPen(T.qcolor(T.BEIGE, 28), 1))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(QColor(T.MUTED))
            p.drawText(QRectF(0, y - 8, 34, 16), Qt.AlignRight | Qt.AlignVCenter, f"{int(v)}")
        pts = self._points()
        for i, (pt, label) in enumerate(zip(pts, self.labels)):
            p.setPen(QColor(T.GOLD_BRIGHT if i == self.hover else T.BEIGE_DIM))
            p.drawText(QRectF(pt.x() - 24, r.bottom() + 6, 48, 16), Qt.AlignCenter, label)
        # area
        area = QPainterPath(QPointF(pts[0].x(), r.bottom()))
        for pt in pts:
            area.lineTo(pt)
        area.lineTo(QPointF(pts[-1].x(), r.bottom()))
        fill = QLinearGradient(r.topLeft(), r.bottomLeft())
        fill.setColorAt(0, T.qcolor(T.CHART_GOLD, 80))
        fill.setColorAt(1, T.qcolor(T.CHART_GOLD, 0))
        p.fillPath(area, fill)
        # line
        line = QPainterPath(pts[0])
        for pt in pts[1:]:
            line.lineTo(pt)
        p.setPen(QPen(QColor(T.CHART_GOLD), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(line)
        # crosshair
        if 0 <= self.hover < len(pts):
            x = pts[self.hover].x()
            p.setPen(QPen(T.qcolor(T.BEIGE, 70), 1, Qt.DashLine))
            p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
        # markers with a surface ring
        for i, pt in enumerate(pts):
            rad = 5.5 if i == self.hover else 4
            p.setPen(QPen(QColor(T.CARD), 2))
            p.setBrush(QColor(T.GOLD_BRIGHT if i == self.hover else T.CHART_GOLD))
            p.drawEllipse(pt, rad, rad)
        # label the latest point only (selective direct label)
        last = pts[-1]
        p.setPen(QColor(T.BEIGE))
        p.setFont(T.body_font(12, 600))
        p.drawText(QRectF(last.x() - 40, last.y() - 26, 48, 16), Qt.AlignRight | Qt.AlignVCenter,
                   str(self.values[-1]))

    def mouseMoveEvent(self, e):
        pts = self._points()
        if not pts:
            return
        x = e.position().x()
        nearest = min(range(len(pts)), key=lambda i: abs(pts[i].x() - x))
        if nearest != self.hover:
            self.hover = nearest
            self.update()
        QToolTip.showText(e.globalPosition().toPoint(),
                          f"{self.labels[nearest]}: {self.values[nearest]} visitors", self)

    def leaveEvent(self, _):
        self.hover = -1
        self.update()


# ---------------------------------------------------------------------------
# Image widgets
# ---------------------------------------------------------------------------
class ImagePanel(QWidget):
    """Paints an image (cover or contain) with optional rounded corners."""

    def __init__(self, image, mode="cover", radius=0, align_y=0.5, parent=None):
        super().__init__(parent)
        self.image, self.mode, self.radius, self.align_y = image, mode, radius, align_y

    def set_image(self, image):
        self.image = image
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        pix = pixmap(self.image)
        if self.mode == "cover":
            draw_cover(p, self.rect(), pix, self.radius, align_y=self.align_y)
        else:
            draw_contain(p, self.rect(), pix)


class Pill(QLabel):
    def __init__(self, text, color, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setFont(T.body_font(12, 600))
        dark_text = color in (T.PILL_EXHIBITION,)
        self.setStyleSheet(
            f"background: {color}; color: {'#1A1006' if dark_text else 'white'};"
            "border-radius: 12px; padding: 4px 14px;")


class EventItem(QWidget):
    def __init__(self, event, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 4, 0, 4)
        row.setSpacing(14)
        thumb = ImagePanel(event.image, radius=8)
        thumb.setFixedSize(96, 60)
        row.addWidget(thumb)
        col = QVBoxLayout()
        col.setSpacing(4)
        title = QLabel(event.title)
        title.setFont(T.body_font(15, 600))
        when = QLabel(f"◷  {format_date(event.date)}")
        when.setFont(T.body_font(12))
        when.setStyleSheet(f"color: {T.BEIGE_DIM};")
        for label in (title, when):
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            col.addWidget(label)
        row.addLayout(col, 1)
        color = {"Exhibition": T.PILL_EXHIBITION, "Workshop": T.PILL_WORKSHOP,
                 "Tour": T.PILL_TOUR}.get(event.kind, T.GOLD_DIM)
        pill = Pill(event.kind, color)
        pill.setFixedSize(100, 28)
        row.addWidget(pill, 0, Qt.AlignVCenter)


def format_date(text):
    """'2026-12-09 10:00' -> 'Wed, Dec 9 · 10:00 AM'."""
    from datetime import datetime
    try:
        d = datetime.strptime(text, "%Y-%m-%d %H:%M")
        return d.strftime("%a, %b ") + str(d.day) + d.strftime(" · %I:%M %p")
    except (ValueError, TypeError):
        return text or ""


# ---------------------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------------------
class SidebarButton(QPushButton):
    def __init__(self, text, glyph, parent=None):
        super().__init__(text, parent)
        self.glyph = glyph
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(52)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(10, 3, -10, -3)
        active, hover = self.isChecked(), self.underMouse()
        if active:
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0, QColor("#E9C463"))
            g.setColorAt(1, QColor("#A8812F"))
            p.setBrush(g)
            p.setPen(QPen(QColor(T.GOLD_BRIGHT), 1))
        else:
            p.setBrush(T.qcolor("#2A1E12", 235 if hover else 200))
            p.setPen(QPen(QColor(T.GOLD_DIM if hover else T.BORDER), 1))
        p.drawRoundedRect(r, 10, 10)
        icon_rect = QRectF(r.left() + 8, r.top(), 40, r.height())
        color = "#1A1006" if active else T.GOLD
        paint_glyph(p, icon_rect, self.glyph, 26, color, stroke=0.7 if active else 0.9)
        p.setPen(QColor("#1A1006" if active else (T.GOLD_BRIGHT if hover else T.BEIGE)))
        p.setFont(T.body_font(15, 600 if active else 500))
        p.drawText(r.adjusted(58, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text())


class QuickAction(QPushButton):
    def __init__(self, text, glyph, parent=None):
        super().__init__(text, parent)
        self.glyph = glyph
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(96, 104)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        hover = self.underMouse()
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0, QColor("#2B1F12" if hover else "#24190F"))
        g.setColorAt(1, QColor("#17110A"))
        p.setBrush(g)
        p.setPen(QPen(QColor(T.GOLD if hover else T.BORDER_HI), 1))
        p.drawRoundedRect(r, 12, 12)
        paint_glyph(p, QRectF(r.left(), r.top() + 6, r.width(), r.height() * 0.48),
                    self.glyph, 32, T.GOLD_BRIGHT if hover else T.GOLD)
        p.setPen(QColor(T.BEIGE))
        p.setFont(T.body_font(13, 600))
        p.drawText(QRectF(r.left() + 4, r.top() + r.height() * 0.56, r.width() - 8,
                          r.height() * 0.42), Qt.AlignCenter | Qt.TextWordWrap,
                   self.text())


# ---------------------------------------------------------------------------
# Toast (short confirmation message over the window)
# ---------------------------------------------------------------------------
class Toast(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setFont(T.body_font(14, 600))
        self.setAlignment(Qt.AlignCenter)
        self.hide()
        self._timer = QTimer(self, singleShot=True, timeout=self.hide)

    def show_message(self, text, error=False):
        border = T.DANGER if error else T.GOLD
        self.setStyleSheet(f"background: #1E150D; color: {T.BEIGE}; border: 1px solid {border};"
                           "border-radius: 10px; padding: 10px 18px;")
        self.setText(("⚠  " if error else "✓  ") + text)
        self.adjustSize()
        parent = self.parentWidget()
        self.move((parent.width() - self.width()) // 2, parent.height() - self.height() - 28)
        self.raise_()
        self.show()
        self._timer.start(3200)
