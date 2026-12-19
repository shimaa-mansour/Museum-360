"""Artifacts page: the collection (Linked List) with search, add, edit,
delete and moves between halls and storage."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QLabel, QLineEdit, QTextEdit,
                               QComboBox, QDialog)

from .. import theme as T
from ..common import (FormDialog, make_table, set_rows, selected_id, select_id, confirm,
                      button, search_box, muted, artifact_images)
from ..widgets import Card, ImagePanel
from .base import ModulePage
from ...models import LOC_GALLERY, LOC_STORAGE, COND_GOOD

CATEGORIES = ["Statue", "Funerary", "Jewelry", "Manuscript", "Stela", "Pottery", "Tool", "Mask"]


def condition_color(text):
    return {COND_GOOD: T.SUCCESS}.get(text, T.GOLD)


class ArtifactsPage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        bar = QHBoxLayout()
        self.search = search_box("Search by name, era, category, material or ID…", self.refresh)
        bar.addWidget(self.search, 1)
        bar.addWidget(button("＋ Add Artifact", "primary", self.add))
        bar.addWidget(button("Edit", slot=self.edit))
        bar.addWidget(button("Move to Hall", slot=self.move_to_hall))
        bar.addWidget(button("Move to Storage", slot=self.move_to_storage))
        bar.addWidget(button("Delete", "danger", self.delete))
        self.root.addLayout(bar)

        body = QHBoxLayout()
        body.setSpacing(16)
        left = QVBoxLayout()
        self.count = muted("")
        left.addWidget(self.count)
        self.table = make_table(["ID", "Name", "Category", "Location", "Condition"],
                                stretch=1, icon_size=40)
        self.table.itemSelectionChanged.connect(self.show_details)
        self.table.doubleClicked.connect(lambda _: self.edit())
        left.addWidget(self.table, 1)
        body.addLayout(left, 64)

        self.detail = Card("Details", T.ICON["artifacts"])
        self.detail.setMinimumWidth(300)
        self.photo = ImagePanel("", mode="cover", radius=12)
        self.photo.setMinimumHeight(220)
        self.detail.body.addWidget(self.photo, 3)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.RichText)
        self.info.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.detail.body.addWidget(self.info, 2)
        body.addWidget(self.detail, 36)
        self.root.addLayout(body, 1)
        self.root.addWidget(muted("Linked List: new artifacts are appended at the tail in O(1); "
                                  "search, edit and delete walk the list node by node (O(n)). "
                                  "Undo of a delete re-inserts the node at its old position.", 12))

    # ---------------------------------------------------------------------
    def refresh(self, *_):
        arts = self.system.artifacts
        results = list(arts.search(self.search.text()))
        self.count.setText(f"Showing {len(results)} of {arts.size()} artifacts")
        set_rows(self.table,
                 [[a.id, a.name, a.category, arts.location_label(a), a.condition]
                  for a in results],
                 ids=[a.id for a in results], icons=[a.image for a in results],
                 colors={4: condition_color})
        if selected_id(self.table) is None and results:
            self.table.selectRow(0)
        self.show_details()

    def current(self):
        aid = selected_id(self.table)
        return self.system.artifacts.get(aid) if aid else None

    def show_details(self):
        a = self.current()
        if a is None:
            self.photo.set_image("")
            self.info.setText(f"<span style='color:{T.BEIGE_DIM}'>Select an artifact.</span>")
            return
        self.photo.set_image(a.image)
        stories = self.system.time_capsule.for_artifact(a.id).size()
        self.info.setText(
            f"<div style='font-size:18px; color:{T.GOLD_BRIGHT}'><b>{a.name}</b></div>"
            f"<div style='color:{T.BEIGE_DIM}'>{a.id} · {a.era} · {a.category} · {a.material}</div>"
            f"<p>{a.description or '<i>No description</i>'}</p>"
            f"<div><b style='color:{T.GOLD}'>Location:</b> "
            f"{self.system.artifacts.location_label(a)}</div>"
            f"<div><b style='color:{T.GOLD}'>Condition:</b> {a.condition}</div>"
            f"<div><b style='color:{T.GOLD}'>Time Capsule stories:</b> {stories}</div>")

    def need_selection(self):
        a = self.current()
        if a is None:
            self.ctx.notify("Select an artifact first", error=True)
        return a

    # ---- dialogs ---------------------------------------------------------
    def _form(self, title, artifact=None):
        dlg = FormDialog(self, title, "Fields marked * are required.")
        name = dlg.add_row("Name *", QLineEdit(artifact.name if artifact else ""))
        era = dlg.add_row("Era *", QLineEdit(artifact.era if artifact else ""))
        era.setPlaceholderText("e.g. New Kingdom")
        category = dlg.add_row("Category *", QComboBox())
        category.setEditable(True)
        category.addItems(CATEGORIES)
        category.setCurrentText(artifact.category if artifact else CATEGORIES[0])
        material = dlg.add_row("Material *", QLineEdit(artifact.material if artifact else ""))
        image = dlg.add_row("Photo", QComboBox())
        image.addItem("(no photo)", "")
        for name_ in artifact_images():
            image.addItem(name_, name_)
        if artifact and artifact.image:
            image.setCurrentIndex(max(0, image.findData(artifact.image)))
        desc = dlg.add_row("Description", QTextEdit(artifact.description if artifact else ""))
        desc.setFixedHeight(80)
        fields = lambda: dict(name=name.text(), era=era.text(), category=category.currentText(),
                              material=material.text(), description=desc.toPlainText(),
                              image=image.currentData())
        return dlg, fields

    def add(self):
        dlg, fields = self._form("Add Artifact")
        where = dlg.add_row("Place in", QComboBox())
        where.addItem("Storage (first free shelf)", None)
        for i, g in self.system.galleries.all():
            free = self.system.galleries.free_places(i)
            where.addItem(f"{g.name} ({free} free showcases)", i)
        created = {}

        def submit():
            hall = where.currentData()
            loc = LOC_STORAGE if hall is None else LOC_GALLERY
            created["a"] = self.system.artifacts.add(**fields(), location=loc, gallery_index=hall)
        dlg.on_submit = submit
        if dlg.exec() == QDialog.Accepted:
            self.search.clear()
            self.done()
            select_id(self.table, created["a"].id)

    def edit(self):
        a = self.need_selection()
        if not a:
            return
        dlg, fields = self._form(f"Edit {a.id}", a)
        dlg.on_submit = lambda: self.system.artifacts.update(a.id, **fields())
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def delete(self):
        a = self.need_selection()
        if a and confirm(self, "Delete artifact",
                         f"Delete '{a.name}' ({a.id})?\nYou can bring it back with Undo."):
            self.run(lambda: self.system.artifacts.delete(a.id))

    def move_to_hall(self):
        a = self.need_selection()
        if not a:
            return
        dlg = FormDialog(self, "Move to Hall", f"{a.name} · now at "
                         f"{self.system.artifacts.location_label(a)}")
        hall = dlg.add_row("Hall", QComboBox())
        cell = dlg.add_row("Showcase", QComboBox())
        g = self.system.galleries
        for i, gallery in g.all():
            hall.addItem(gallery.name, i)

        def fill_cells():
            cell.clear()
            i = hall.currentData()
            if i is None:
                return
            for r, c, value in g.grid(i):
                if value is None:
                    cell.addItem(g.position_label(r, c), (r, c))
            if cell.count() == 0:
                cell.addItem("Hall is full", None)
        hall.currentIndexChanged.connect(fill_cells)
        fill_cells()

        def submit():
            pos = cell.currentData()
            if pos is None:
                raise ValueError("This hall has no free showcase")
            self.system.artifacts.move_to_gallery(a.id, hall.currentData(), *pos)
        dlg.on_submit = submit
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def move_to_storage(self):
        a = self.need_selection()
        if not a:
            return
        dlg = FormDialog(self, "Move to Storage", f"{a.name} · now at "
                         f"{self.system.artifacts.location_label(a)}")
        shelf = dlg.add_row("Shelf", QComboBox())
        st = self.system.storage
        for i, aid in st.cells():
            if aid is None:
                shelf.addItem(st.slot_code(i), i)
        dlg.on_submit = lambda: self.system.artifacts.move_to_storage(a.id, shelf.currentData())
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def primary_action(self):
        self.add()
