"""Activity History page: the undo Stack, newest action on top."""

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout

from .. import theme as T
from ..common import make_table, set_rows, button, muted
from ..widgets import Card
from .base import ModulePage


class HistoryPage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        bar = QHBoxLayout()
        self.summary = muted("", 14)
        bar.addWidget(self.summary, 1)
        self.undo_btn = button("↶  Undo last action (pop)", "primary", self.ctx.undo)
        bar.addWidget(self.undo_btn)
        self.root.addLayout(bar)
        card = Card("Activity Stack", T.ICON["history"])
        self.table = make_table(["Stack", "Time", "Module", "Action"], stretch=3)
        card.body.addWidget(self.table, 1)
        self.root.addWidget(card, 1)
        self.root.addWidget(muted(
            "Stack (LIFO): every operation is pushed on top with the data needed to reverse it. "
            "Undo pops the TOP action and reverses it, so actions are undone newest-first. "
            "push and pop are O(1). The stack is saved with the data, so Undo still works after "
            "restarting the app.", 12))

    def refresh(self):
        actions = list(self.system.history)          # newest first (top of stack)
        rows = [["TOP ▸" if i == 0 else str(len(actions) - i), a.timestamp, a.module,
                 a.description] for i, a in enumerate(actions)]
        set_rows(self.table, rows, ids=list(range(len(actions))),
                 colors={0: lambda t: T.GOLD_BRIGHT if t.startswith("TOP") else T.MUTED})
        self.summary.setText(f"{len(actions)} actions on the stack" +
                             (f" · next undo: <b style='color:{T.GOLD_BRIGHT}'>"
                              f"{actions[0].description}</b>" if actions else
                              " · nothing to undo (demo data is not undoable)"))
        self.undo_btn.setEnabled(bool(actions))
