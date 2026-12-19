"""Galleries page: halls (1D Array) and each hall's floor plan (2D Array)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QGridLayout, QLineEdit, QSpinBox,
                               QComboBox, QDialog, QWidget, QMessageBox, QLabel)

from .. import theme as T
from ..common import (FormDialog, make_table, set_rows, selected_id, select_id, confirm,
                      button, muted, SlotTile)
from ..widgets import Card
from .base import ModulePage
from ...services.gallery_manager import MAX_SIDE


class GalleriesPage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        bar = QHBoxLayout()
        self.capacity = muted("")
        bar.addWidget(self.capacity, 1)
        bar.addWidget(button("＋ Create Exhibition Hall", "primary", self.add))
        bar.addWidget(button("Edit Hall", slot=self.edit))
        bar.addWidget(button("Remove Hall", "danger", self.remove))
        self.root.addLayout(bar)

        body = QHBoxLayout()
        body.setSpacing(16)
        self.table = make_table(["#", "Hall", "Theme", "Size", "Occupied"], stretch=2)
        self.table.itemSelectionChanged.connect(self.show_plan)
        self.table.doubleClicked.connect(lambda _: self.edit())
        body.addWidget(self.table, 45)

        self.plan_card = Card("Floor Plan", T.ICON["galleries"])
        self.plan_title = muted("")
        self.plan_card.body.addWidget(self.plan_title)
        self.grid_host = None
        body.addWidget(self.plan_card, 55)
        self.root.addLayout(body, 1)
        self.root.addWidget(muted(
            "1D Array: halls[i] is hall number i (fixed number of hall positions). "
            "2D Array: each hall is a rows × cols grid; cell (row, col) holds one artifact id, "
            "so a showcase can never hold two artifacts. Access by (row, col) is O(1).", 12))
        self.tiles = []

    # ---------------------------------------------------------------------
    def refresh(self):
        g = self.system.galleries
        rows, ids = [], []
        for i, gallery in g.all():
            rows.append([str(i + 1), gallery.name, gallery.theme,
                         f"{gallery.rows} × {gallery.cols}",
                         f"{g.count_artifacts_in(i)} / {gallery.capacity}"])
            ids.append(i)
        set_rows(self.table, rows, ids=ids)
        self.capacity.setText(f"{g.size()} of {g.max_halls()} hall positions used")
        if selected_id(self.table) is None and ids:
            self.table.selectRow(0)
        self.show_plan()

    def current(self):
        return selected_id(self.table)

    def show_plan(self):
        # a fresh grid widget each time, so a smaller hall never keeps old cells
        if self.grid_host is not None:
            self.plan_card.body.removeWidget(self.grid_host)
            self.grid_host.hide()
            self.grid_host.setParent(None)          # detach now, not at the next event loop
            self.grid_host.deleteLater()
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(8)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.plan_card.body.addWidget(self.grid_host, 1)
        self.tiles = []
        index = self.current()
        g = self.system.galleries
        if index is None or not g.exists(index):
            self.plan_title.setText("Create a hall to see its floor plan.")
            return
        gallery = g.get(index)
        self.plan_title.setText(f"<b style='color:{T.GOLD_BRIGHT}'>{gallery.name}</b> — "
                                f"{gallery.theme}. Click a free showcase to place an artifact, "
                                "or an occupied one to send it to storage.")
        arts = self.system.artifacts
        for r, c, aid in g.grid(index):
            tile = SlotTile((index, r, c), g.position_label(r, c))
            tile.set_artifact(arts.get(aid) if aid else None)
            tile.clicked.connect(self.tile_clicked)
            self.grid.addWidget(tile, r, c)
            self.tiles.append(tile)

    def tile_clicked(self, tile):
        index, r, c = tile.key
        if tile.artifact:
            a = tile.artifact
            box = QMessageBox(self)
            box.setWindowTitle(tile.code)
            box.setText(f"{a.name} ({a.id}) is on showcase {tile.code}.")
            send = box.addButton("Send to Storage", QMessageBox.AcceptRole)
            box.addButton("Close", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is send:
                self.run(lambda: self.system.artifacts.move_to_storage(a.id))
            return
        dlg = FormDialog(self, f"Place on showcase {tile.code}",
                         f"{self.system.galleries.get(index).name}")
        choice = dlg.add_row("Artifact", QComboBox())
        arts = self.system.artifacts
        for a in arts.all():
            choice.addItem(f"{a.name}  ·  {arts.location_label(a)}", a.id)
        dlg.on_submit = lambda: arts.move_to_gallery(choice.currentData(), index, r, c)
        if dlg.exec() == QDialog.Accepted:
            self.done()

    # ---- hall dialogs ------------------------------------------------------
    def _form(self, title, gallery=None):
        dlg = FormDialog(self, title, f"A hall is a grid of showcases (max {MAX_SIDE} × {MAX_SIDE}).")
        name = dlg.add_row("Name *", QLineEdit(gallery.name if gallery else ""))
        theme = dlg.add_row("Theme *", QLineEdit(gallery.theme if gallery else ""))
        rows = dlg.add_row("Rows", QSpinBox())
        cols = dlg.add_row("Columns", QSpinBox())
        for box, value in ((rows, gallery.rows if gallery else 2),
                           (cols, gallery.cols if gallery else 3)):
            box.setRange(1, MAX_SIDE)
            box.setValue(value)
        return dlg, lambda: (name.text(), theme.text(), rows.value(), cols.value())

    def add(self):
        dlg, values = self._form("Create Exhibition Hall")
        created = {}

        def submit():
            created["i"] = self.system.galleries.add(*values())
        dlg.on_submit = submit
        if dlg.exec() == QDialog.Accepted:
            self.done()
            select_id(self.table, created["i"])

    def edit(self):
        index = self.current()
        if index is None:
            self.ctx.notify("Select a hall first", error=True)
            return
        dlg, values = self._form("Edit Hall", self.system.galleries.get(index))
        dlg.on_submit = lambda: self.system.galleries.update(index, *values())
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def remove(self):
        index = self.current()
        if index is None:
            self.ctx.notify("Select a hall first", error=True)
            return
        name = self.system.galleries.get(index).name
        if confirm(self, "Remove hall", f"Remove '{name}'? (Only empty halls can be removed.)"):
            self.run(lambda: self.system.galleries.remove(index))

    def primary_action(self):
        self.add()
