"""Storage page: the shelves are a fixed-size Array, drawn as a grid."""

from PySide6.QtWidgets import (QHBoxLayout, QGridLayout, QWidget, QComboBox, QDialog,
                               QMessageBox)

from .. import theme as T
from ..common import FormDialog, button, muted, SlotTile
from ..widgets import Card
from .base import ModulePage

COLUMNS = 8


class StoragePage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self.summary = muted("", 14)
        self.root.addWidget(self.summary)
        card = Card("Storage Shelves", T.ICON["storage"])
        host = QWidget()
        self.grid = QGridLayout(host)
        self.grid.setSpacing(8)
        self.grid.setContentsMargins(0, 0, 0, 0)
        card.body.addWidget(host, 1)
        self.root.addWidget(card, 1)
        self.root.addWidget(muted(
            "Array: shelves[i] holds the id of the artifact on shelf i, or None. Shelf number = "
            "index, so reading a shelf is O(1); finding the first free shelf scans the array, O(n). "
            "Click a free shelf to bring an artifact from a hall, or an occupied one to exhibit it.",
            12))
        self.tiles = []
        st = self.system.storage
        for i in range(st.capacity()):
            tile = SlotTile(i, st.slot_code(i))
            tile.setMinimumSize(96, 104)
            tile.clicked.connect(self.tile_clicked)
            self.grid.addWidget(tile, i // COLUMNS, i % COLUMNS)
            self.tiles.append(tile)

    def refresh(self):
        st = self.system.storage
        arts = self.system.artifacts
        for i, aid in st.cells():
            self.tiles[i].set_artifact(arts.get(aid) if aid else None)
        self.summary.setText(f"{st.used()} of {st.capacity()} shelves occupied · "
                             f"{st.free()} free")

    def tile_clicked(self, tile):
        slot = tile.key
        arts = self.system.artifacts
        if tile.artifact:
            a = tile.artifact
            box = QMessageBox(self)
            box.setWindowTitle(tile.code)
            box.setText(f"{a.name} ({a.id}) is on shelf {tile.code}.\n"
                        f"Condition: {a.condition}")
            exhibit = box.addButton("Exhibit in a hall…", QMessageBox.AcceptRole)
            box.addButton("Close", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is exhibit:
                self.exhibit(a)
            return
        dlg = FormDialog(self, f"Store on shelf {tile.code}", "Choose an artifact to move here.")
        choice = dlg.add_row("Artifact", QComboBox())
        for a in arts.all():
            choice.addItem(f"{a.name}  ·  {arts.location_label(a)}", a.id)
        dlg.on_submit = lambda: arts.move_to_storage(choice.currentData(), slot)
        if dlg.exec() == QDialog.Accepted:
            self.done()

    def exhibit(self, a):
        g = self.system.galleries
        dlg = FormDialog(self, "Exhibit in a hall", f"{a.name} goes to the first free showcase.")
        hall = dlg.add_row("Hall", QComboBox())
        for i, gallery in g.all():
            hall.addItem(f"{gallery.name} ({g.free_places(i)} free)", i)
        dlg.on_submit = lambda: self.system.artifacts.move_to_gallery(a.id, hall.currentData())
        if dlg.exec() == QDialog.Accepted:
            self.done()
