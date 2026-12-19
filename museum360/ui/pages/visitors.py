"""Visitors page: entry line (Queue), admitted log (Linked List) and the
guided-tour schedule (Circular Queue, drawn as its real array)."""

from datetime import datetime

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QFontMetrics
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QFormLayout, QLineEdit, QComboBox,
                               QLabel, QWidget, QDialog)

from .. import theme as T
from ..common import FormDialog, make_table, set_rows, button, muted
from ..widgets import Card
from .base import ModulePage
from ...models import TICKET_TYPES


class CircularQueueView(QWidget):
    """Draws the circular queue's fixed array: every cell, the front (F) and
    rear (R) indexes, and the wrap-around arrow from the last cell to the first."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cells, self.front, self.rear, self.count = [], 0, -1, 0
        self.setMinimumHeight(146)

    def set_state(self, cells, front, rear, count):
        self.cells, self.front, self.rear, self.count = cells, front, rear, count
        self.update()

    def paintEvent(self, _):
        if not self.cells:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = len(self.cells)
        gap = 6
        w = (self.width() - gap * (n - 1) - 4) / n
        top, h = 22, 62
        for i, tour in enumerate(self.cells):
            r = QRectF(2 + i * (w + gap), top, w, h)
            is_front = self.count and i == self.front
            p.setPen(QPen(QColor(T.GOLD_BRIGHT if is_front else
                                 (T.BORDER_HI if tour else T.BORDER)),
                          2 if is_front else 1, Qt.SolidLine if tour else Qt.DashLine))
            p.setBrush(T.qcolor(T.GOLD, 45 if is_front else (18 if tour else 0)))
            p.drawRoundedRect(r, 8, 8)
            p.setPen(QColor(T.MUTED))
            p.setFont(T.body_font(10))
            p.drawText(QRectF(r.left(), 2, r.width(), 18), Qt.AlignCenter, f"[{i}]")
            if tour:
                p.setPen(QColor(T.GOLD_BRIGHT if is_front else T.BEIGE))
                p.setFont(T.body_font(11, 700))
                p.drawText(r.adjusted(4, 4, -4, -h / 2), Qt.AlignCenter, tour.time)
                p.setFont(T.body_font(10))
                fm = QFontMetrics(p.font())
                p.drawText(r.adjusted(4, h / 2 - 2, -4, -4), Qt.AlignCenter,
                           fm.elidedText(tour.name, Qt.ElideRight, int(r.width() - 8)))
            # F / R markers
            marks = []
            if self.count and i == self.front:
                marks.append("F")
            if self.count and i == self.rear:
                marks.append("R")
            if marks:
                p.setPen(QColor(T.GOLD))
                p.setFont(T.body_font(12, 700))
                p.drawText(QRectF(r.left(), r.bottom() + 4, r.width(), 18), Qt.AlignCenter,
                           " · ".join(marks))
        # wrap-around arrow
        y = top + h + 30
        p.setPen(QPen(T.qcolor(T.GOLD, 150), 1.2, Qt.DashLine))
        x1, x2 = self.width() - 12, 12
        p.drawLine(int(x1), int(y), int(x2), int(y))
        p.setPen(QColor(T.BEIGE_DIM))
        p.setFont(T.body_font(11))
        p.drawText(QRectF(0, y + 2, self.width(), 18), Qt.AlignCenter,
                   "index = (index + 1) % capacity  →  after the last cell comes cell [0]")


class VisitorsPage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        top = QHBoxLayout()
        top.setSpacing(16)

        reg = Card("Register Visitor", T.ICON["visitors"])
        form = QFormLayout()
        form.setSpacing(10)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Full name")
        self.ticket = QComboBox()
        self.ticket.addItems(TICKET_TYPES)
        self.phone = QLineEdit()
        self.phone.setPlaceholderText("Optional, digits only")
        self.name.returnPressed.connect(self.register)
        for label, w in (("Name *", self.name), ("Ticket", self.ticket), ("Phone", self.phone)):
            lab = QLabel(label)
            lab.setStyleSheet(f"color: {T.GOLD}; font-weight: 600;")
            form.addRow(lab, w)
        reg.body.addLayout(form)
        reg.body.addWidget(button("Join the entry line  →", "primary", self.register))
        reg.body.addWidget(muted("enqueue(): the visitor is added at the REAR of the queue. O(1)", 12))
        reg.body.addStretch(1)
        top.addWidget(reg, 34)

        line = Card("Entry Line (Queue)", T.ICON["visitors"],
                    right=button("Admit next visitor", "primary", self.admit))
        self.next_label = muted("")
        line.body.addWidget(self.next_label)
        self.line_table = make_table(["Pos.", "ID", "Name", "Ticket", "Arrived"], stretch=2)
        line.body.addWidget(self.line_table, 1)
        line.body.addWidget(muted("dequeue(): the visitor at the FRONT (position 1) is admitted "
                                  "first — first come, first served. O(1)", 12))
        top.addWidget(line, 66)
        self.root.addLayout(top, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        admitted = Card("Admitted Today", T.ICON["dashboard"])
        self.admitted_label = muted("")
        admitted.body.addWidget(self.admitted_label)
        self.admitted_table = make_table(["ID", "Name", "Ticket", "Admitted"], stretch=1)
        admitted.body.addWidget(self.admitted_table, 1)
        bottom.addWidget(admitted, 42)

        tours = Card("Guided Tours (Circular Queue)", T.ICON["eye"],
                     right=button("＋ Add Tour", slot=self.add_tour))
        self.tour_now = QLabel()
        self.tour_now.setTextFormat(Qt.RichText)
        tours.body.addWidget(self.tour_now)
        self.cq_view = CircularQueueView()
        tours.body.addWidget(self.cq_view)
        tours.body.addWidget(button("▶  Run next tour (rotate)", "primary", self.run_tour))
        bottom.addWidget(tours, 58)
        self.root.addLayout(bottom, 1)

    # ---------------------------------------------------------------------
    def refresh(self):
        v = self.system.visitors
        waiting = list(v.waiting())
        set_rows(self.line_table,
                 [[str(i + 1), x.id, x.name, x.ticket_type, x.arrived_at[11:]]
                  for i, x in enumerate(waiting)], ids=[x.id for x in waiting])
        nxt = v.next_in_line()
        self.next_label.setText(
            f"{len(waiting)} waiting · next: <b style='color:{T.GOLD_BRIGHT}'>{nxt.name}</b>"
            if nxt else "The line is empty.")
        if waiting:
            self.line_table.selectRow(0)
        today = datetime.now().strftime("%Y-%m-%d")
        todays = [x for x in v.admitted() if x.admitted_at.startswith(today)]
        todays.reverse()                              # newest first for reading
        set_rows(self.admitted_table,
                 [[x.id, x.name, x.ticket_type, x.admitted_at[11:]] for x in todays],
                 ids=[x.id for x in todays])
        self.admitted_label.setText(f"{len(todays)} admitted today · {v.admitted_count()} in total")

        t = self.system.tours
        cells, front, rear = t.slots()
        self.cq_view.set_state(cells, front, rear, t.size())
        cur = t.current()
        self.tour_now.setText(
            f"Next tour: <b style='color:{T.GOLD_BRIGHT}'>{cur.name}</b> at {cur.time} "
            f"with {cur.guide} · {t.size()}/{t.capacity()} slots used" if cur
            else "No tours scheduled.")

    def register(self):
        def op():
            self.system.visitors.register(self.name.text(), self.ticket.currentText(),
                                          self.phone.text())
            self.name.clear()
            self.phone.clear()
        self.run(op)

    def admit(self):
        self.run(self.system.visitors.admit_next)

    def run_tour(self):
        self.run(self.system.tours.run_next)

    def add_tour(self):
        dlg = FormDialog(self, "Add Guided Tour", "enqueue() at the rear of the circular queue.")
        name = dlg.add_row("Tour name *", QLineEdit())
        time = dlg.add_row("Time *", QLineEdit())
        time.setPlaceholderText("e.g. 04:00 PM")
        guide = dlg.add_row("Guide *", QLineEdit())
        dlg.on_submit = lambda: self.system.tours.add(name.text(), time.text(), guide.text())
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def primary_action(self):
        self.name.setFocus()
