"""Time Capsule page: archived stories (Linked List) and a reader panel."""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QLineEdit, QComboBox, QTextEdit,
                               QDialog, QFrame, QLabel)

from .. import theme as T
from ..assets import pixmap, draw_cover
from ..common import (FormDialog, make_table, set_rows, selected_id, select_id, confirm,
                      button, search_box, muted)
from ..widgets import ImagePanel
from .base import ModulePage


class StoryReader(QFrame):
    """Story shown on the hieroglyph-framed papyrus panel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(70, 56, 70, 56)
        lay.setSpacing(10)
        self.title = QLabel()
        self.title.setFont(T.display_font(22))
        self.title.setStyleSheet(f"color: {T.GOLD_BRIGHT};")
        self.title.setWordWrap(True)
        self.meta = muted("", 12)
        self.photo = ImagePanel("", radius=10)
        self.photo.setFixedHeight(150)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setFont(T.body_font(15))
        self.text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.text.setStyleSheet(f"color: {T.BEIGE};")
        for w in (self.title, self.meta, self.photo, self.text):
            lay.addWidget(w)
        lay.addStretch(1)

    def show_entry(self, entry, artifact):
        if entry is None:
            self.title.setText("Time Capsule")
            self.meta.setText("Select a story to read it.")
            self.photo.hide()
            self.text.setText("")
            return
        self.title.setText(entry.title)
        linked = f" · about {artifact.name}" if artifact else ""
        self.meta.setText(f"{entry.id} · by {entry.author} · {entry.created_at}{linked}")
        self.photo.setVisible(bool(artifact and artifact.image))
        self.photo.set_image(artifact.image if artifact else "")
        self.text.setText(entry.story)

    def paintEvent(self, _):
        p = QPainter(self)
        r = QRectF(self.rect())
        draw_cover(p, r, pixmap("panel_frame.jpg"), radius=14)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 8, 5, 120))
        p.drawRoundedRect(r.adjusted(48, 40, -48, -40), 12, 12)


class TimeCapsulePage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        bar = QHBoxLayout()
        self.search = search_box("Search stories by title, text or author…", self.refresh)
        bar.addWidget(self.search, 1)
        bar.addWidget(button("＋ Archive a Story", "primary", self.add))
        bar.addWidget(button("Delete", "danger", self.delete))
        self.root.addLayout(bar)

        body = QHBoxLayout()
        body.setSpacing(16)
        left = QVBoxLayout()
        self.count = muted("")
        left.addWidget(self.count)
        self.table = make_table(["ID", "Title", "Author", "Artifact"], stretch=1,
                                fixed={2: 130, 3: 150})
        self.table.itemSelectionChanged.connect(self.show_story)
        left.addWidget(self.table, 1)
        left.addWidget(muted("Linked List: stories are appended at the tail (O(1)); search and "
                             "delete walk the nodes (O(n)).", 12))
        body.addLayout(left, 48)
        self.reader = StoryReader()
        self.reader.setMinimumWidth(420)
        body.addWidget(self.reader, 52)
        self.root.addLayout(body, 1)

    def refresh(self, *_):
        tc, arts = self.system.time_capsule, self.system.artifacts
        entries = list(tc.search(self.search.text()))
        rows = []
        for e in entries:
            a = arts.get(e.artifact_id) if e.artifact_id else None
            rows.append([e.id, e.title, e.author, a.name if a else "—"])
        set_rows(self.table, rows, ids=[e.id for e in entries])
        self.count.setText(f"{len(entries)} of {tc.size()} stories")
        if selected_id(self.table) is None and entries:
            self.table.selectRow(0)
        self.show_story()

    def show_story(self):
        eid = selected_id(self.table)
        entry = self.system.time_capsule.get(eid) if eid else None
        artifact = (self.system.artifacts.get(entry.artifact_id)
                    if entry and entry.artifact_id else None)
        self.reader.show_entry(entry, artifact)

    def add(self):
        dlg = FormDialog(self, "Archive a Story", "Preserve a story for future generations.",
                         width=560)
        title = dlg.add_row("Title *", QLineEdit())
        author = dlg.add_row("Author *", QLineEdit())
        artifact = dlg.add_row("About artifact", QComboBox())
        artifact.addItem("(none)", None)
        for a in self.system.artifacts.all():
            artifact.addItem(f"{a.name}  ({a.id})", a.id)
        story = dlg.add_row("Story *", QTextEdit())
        story.setFixedHeight(150)
        created = {}

        def submit():
            created["e"] = self.system.time_capsule.add(title.text(), story.toPlainText(),
                                                        author.text(), artifact.currentData())
        dlg.on_submit = submit
        if dlg.exec() == QDialog.Accepted:
            self.search.clear()
            self.done()
            select_id(self.table, created["e"].id)

    def delete(self):
        eid = selected_id(self.table)
        if eid is None:
            self.ctx.notify("Select a story first", error=True)
            return
        entry = self.system.time_capsule.get(eid)
        if confirm(self, "Delete story", f"Delete '{entry.title}'?\nUndo can restore it."):
            self.run(lambda: self.system.time_capsule.delete(eid))
