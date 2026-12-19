"""Shared building blocks for the module pages: form dialog, tables,
confirmation box, grid tiles, small helpers."""

import os

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QLinearGradient, QPixmap, QIcon, QPainterPath
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
                               QAbstractItemView, QMessageBox, QWidget, QSizePolicy,
                               QLineEdit)

from . import theme as T
from .assets import pixmap, draw_cover, image_path


# ---------------------------------------------------------------------------
# Form dialog
# ---------------------------------------------------------------------------
class FormDialog(QDialog):
    """Themed form. `on_submit` is called on Save; if it raises ValueError the
    message is shown inside the dialog and the dialog stays open, so the user
    can fix the input (validation lives in the services, not here)."""

    def __init__(self, parent, title, subtitle="", width=480):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(width)
        self.on_submit = None
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 24)
        root.setSpacing(14)
        head = QLabel(title)
        head.setFont(T.display_font(22))
        head.setStyleSheet(f"color: {T.GOLD_BRIGHT};")
        root.addWidget(head)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setWordWrap(True)
            sub.setStyleSheet(f"color: {T.BEIGE_DIM};")
            root.addWidget(sub)
        self.form = QFormLayout()
        self.form.setSpacing(12)
        self.form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        root.addLayout(self.form)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet(f"color: #F0B5A8; background: rgba(201,85,63,40);"
                                 f"border: 1px solid {T.DANGER}; border-radius: 8px; padding: 8px;")
        self.error.hide()
        root.addWidget(self.error)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.save = QPushButton("Save")
        self.save.setProperty("kind", "primary")
        self.save.setDefault(True)
        self.save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.save)
        root.addLayout(buttons)

    def add_row(self, label, widget):
        lab = QLabel(label)
        lab.setStyleSheet(f"color: {T.GOLD};")
        lab.setFont(T.body_font(13, 600))
        self.form.addRow(lab, widget)
        return widget

    def accept(self):
        try:
            if self.on_submit:
                self.on_submit()
        except ValueError as e:
            self.error.setText(str(e))
            self.error.show()
            return
        super().accept()

    def paintEvent(self, _):
        p = QPainter(self)
        r = QRectF(self.rect())
        draw_cover(p, r, pixmap("dialog_bg.jpg"), align_y=0.3)
        p.fillRect(r, QColor(14, 10, 6, 205))


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
ID_ROLE = Qt.UserRole


def make_table(headers, stretch=None, icon_size=0, fixed=None):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setFocusPolicy(Qt.NoFocus)
    t.setWordWrap(False)
    header = t.horizontalHeader()
    header.setHighlightSections(False)
    header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for i in range(len(headers)):
        header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
    header.setSectionResizeMode(stretch if stretch is not None else len(headers) - 1,
                                QHeaderView.Stretch)
    for col, width in (fixed or {}).items():          # long text columns: fixed + elided
        header.setSectionResizeMode(col, QHeaderView.Interactive)
        t.setColumnWidth(col, width)
    t.verticalHeader().setDefaultSectionSize(max(40, icon_size + 10))
    if icon_size:
        t.setIconSize(QSize(icon_size, icon_size))
    return t


def set_rows(table, rows, ids=None, icons=None, colors=None):
    """rows: list of lists of text. ids: one id per row (kept in column 0).
    icons: optional image file per row for column 0. colors: {col: fn(text)->hex}."""
    keep = selected_id(table)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            item = QTableWidgetItem("" if text is None else str(text))
            if c == 0 and ids is not None:
                item.setData(ID_ROLE, ids[r])
            if c == 0 and icons is not None and icons[r]:
                item.setIcon(thumb_icon(icons[r], table.iconSize().width()))
            if colors and c in colors:
                color = colors[c](text)
                if color:
                    item.setForeground(QColor(color))
            table.setItem(r, c, item)
    if keep is not None:
        select_id(table, keep)


def selected_id(table):
    rows = table.selectionModel().selectedRows() if table.selectionModel() else []
    if not rows:
        return None
    item = table.item(rows[0].row(), 0)
    return item.data(ID_ROLE) if item else None


def select_id(table, value):
    for r in range(table.rowCount()):
        item = table.item(r, 0)
        if item and item.data(ID_ROLE) == value:
            table.selectRow(r)
            return True
    return False


_icons = {}


def thumb_icon(image, size):
    key = (image, size)
    if key not in _icons:
        src = pixmap(image)
        out = QPixmap(size * 2, size * 2)          # 2x for sharp rendering
        out.fill(Qt.transparent)
        p = QPainter(out)
        draw_cover(p, QRectF(0, 0, size * 2, size * 2), src, radius=10)
        p.end()
        out.setDevicePixelRatio(2)
        _icons[key] = QIcon(out)
    return _icons[key]


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------
def confirm(parent, title, text):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Question)
    yes = box.addButton("Yes", QMessageBox.AcceptRole)
    yes.setProperty("kind", "danger")
    box.addButton("Cancel", QMessageBox.RejectRole)
    box.exec()
    return box.clickedButton() is yes


def button(text, kind=None, slot=None):
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if kind:
        b.setProperty("kind", kind)
    if slot:
        b.clicked.connect(slot)
    return b


def search_box(placeholder, slot):
    box = QLineEdit()
    box.setPlaceholderText("🔍  " + placeholder)
    box.setClearButtonEnabled(True)
    box.setMinimumWidth(260)
    box.textChanged.connect(slot)
    return box


def muted(text, size=13):
    lab = QLabel(text)
    lab.setFont(T.body_font(size))
    lab.setStyleSheet(f"color: {T.BEIGE_DIM};")
    lab.setWordWrap(True)
    return lab


def artifact_images():
    """Image files offered when adding an artifact."""
    folder = os.path.dirname(image_path("x"))
    names = sorted(n for n in os.listdir(folder) if n.startswith("art_"))
    return names + ["bastet_statue.png"]


# ---------------------------------------------------------------------------
# Grid tile (hall showcase / storage shelf)
# ---------------------------------------------------------------------------
class SlotTile(QWidget):
    """One cell of a 2D floor plan or a storage shelf. Occupied: artifact
    image with its name; empty: dashed outline with the cell code."""

    clicked = Signal(object)

    def __init__(self, key, code, parent=None):
        super().__init__(parent)
        self.key, self.code = key, code
        self.artifact = None
        self.selected = False
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(96, 92)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_artifact(self, artifact):
        self.artifact = artifact
        self.setToolTip(f"{self.code}: {artifact.name} ({artifact.id})" if artifact
                        else f"{self.code}: free – click to place an artifact")
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self)

    def enterEvent(self, _):
        self.update()

    def leaveEvent(self, _):
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        hover = self.underMouse()
        if self.artifact:
            draw_cover(p, r, pixmap(self.artifact.image), radius=10)
            shade = QLinearGradient(r.topLeft(), r.bottomLeft())
            shade.setColorAt(0.45, QColor(0, 0, 0, 0))
            shade.setColorAt(1, QColor(8, 5, 2, 235))
            path = QPainterPath()
            path.addRoundedRect(r, 10, 10)
            p.fillPath(path, shade)
            p.setPen(QColor(T.BEIGE))
            p.setFont(T.body_font(12, 600))
            p.drawText(r.adjusted(8, 0, -8, -6), Qt.AlignBottom | Qt.AlignLeft | Qt.TextWordWrap,
                       self.artifact.name)
            border = T.GOLD_BRIGHT if (self.selected or hover) else T.BORDER_HI
            p.setPen(QPen(QColor(border), 2 if self.selected else 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r, 10, 10)
        else:
            p.setBrush(T.qcolor(T.GOLD, 22 if hover else 8))
            pen = QPen(QColor(T.GOLD if hover or self.selected else T.BORDER), 1.2, Qt.DashLine)
            p.setPen(pen)
            p.drawRoundedRect(r, 10, 10)
            p.setPen(QColor(T.MUTED if not hover else T.GOLD))
            p.setFont(T.body_font(12))
            p.drawText(r, Qt.AlignCenter, "Free\n+ place")
        # code badge
        badge = QRectF(r.left() + 6, r.top() + 6, 34, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 7, 4, 200))
        p.drawRoundedRect(badge, 6, 6)
        p.setPen(QColor(T.GOLD))
        p.setFont(T.body_font(11, 700))
        p.drawText(badge, Qt.AlignCenter, self.code)
