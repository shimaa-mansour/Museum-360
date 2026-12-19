"""Restoration page: pending requests (Queue) -> in progress -> completed."""

from PySide6.QtWidgets import QHBoxLayout, QComboBox, QPlainTextEdit, QLabel

from .. import theme as T
from ..common import make_table, set_rows, selected_id, button, muted
from ..widgets import Card
from .base import ModulePage
from ...models import COND_GOOD


class RestorationPage(ModulePage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        top = QHBoxLayout()
        top.setSpacing(16)

        submit = Card("Submit Request", T.ICON["restoration"])
        lab = QLabel("Artifact (only artifacts in good condition)")
        lab.setStyleSheet(f"color: {T.GOLD}; font-weight: 600;")
        submit.body.addWidget(lab)
        self.artifact = QComboBox()
        submit.body.addWidget(self.artifact)
        lab2 = QLabel("Damage / issue *")
        lab2.setStyleSheet(f"color: {T.GOLD}; font-weight: 600;")
        submit.body.addWidget(lab2)
        self.issue = QPlainTextEdit()
        self.issue.setPlaceholderText("e.g. cracks along the base, faded paint")
        self.issue.setFixedHeight(84)
        submit.body.addWidget(self.issue)
        submit.body.addWidget(button("Submit to the queue  →", "primary", self.submit))
        submit.body.addWidget(muted("enqueue(): the request waits at the REAR. O(1)", 12))
        submit.body.addStretch(1)
        top.addWidget(submit, 34)

        pending = Card("Pending Requests (Queue)", T.ICON["restoration"],
                       right=button("Start next request", "primary", self.start_next))
        self.pending_label = muted("")
        pending.body.addWidget(self.pending_label)
        self.pending = make_table(["Pos.", "Request", "Artifact", "Issue", "Requested"], stretch=3)
        pending.body.addWidget(self.pending, 1)
        pending.body.addWidget(muted("dequeue(): the lab always takes the OLDEST request "
                                     "(the front) — fair, first come first served. O(1)", 12))
        top.addWidget(pending, 66)
        self.root.addLayout(top, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        active = Card("In Progress", T.ICON["restoration"],
                      right=button("✓ Mark completed", "primary", self.complete))
        self.active = make_table(["Request", "Artifact", "Issue", "Started"], stretch=2)
        active.body.addWidget(self.active, 1)
        active.body.addWidget(muted("Linked List: several can be in progress and any of them can "
                                    "finish first, so it is removed by id (O(n)).", 12))
        bottom.addWidget(active, 50)
        done = Card("Completed", T.ICON["time_capsule"])
        self.completed = make_table(["Request", "Artifact", "Issue", "Completed"], stretch=2)
        self.completed.setColumnHidden(0, False)
        done.body.addWidget(self.completed, 1)
        bottom.addWidget(done, 50)
        self.root.addLayout(bottom, 1)

    # ---------------------------------------------------------------------
    def refresh(self):
        r = self.system.restoration
        pending = list(r.pending())
        set_rows(self.pending, [[str(i + 1), x.id, x.artifact_name, x.issue, x.requested_at]
                                for i, x in enumerate(pending)], ids=[x.id for x in pending])
        self.pending_label.setText(
            f"{len(pending)} waiting" + (f" · next: <b style='color:{T.GOLD_BRIGHT}'>"
                                         f"{pending[0].artifact_name}</b>" if pending else ""))
        active = list(r.active())
        set_rows(self.active, [[x.id, x.artifact_name, x.issue, x.started_at] for x in active],
                 ids=[x.id for x in active])
        if active and selected_id(self.active) is None:
            self.active.selectRow(0)
        done = list(r.completed())
        done.reverse()
        set_rows(self.completed, [[x.id, x.artifact_name, x.issue, x.completed_at] for x in done],
                 ids=[x.id for x in done])
        keep = self.artifact.currentData()
        self.artifact.clear()
        for a in self.system.artifacts.all():
            if a.condition == COND_GOOD:
                self.artifact.addItem(f"{a.name}  ({a.id})", a.id)
        if keep:
            self.artifact.setCurrentIndex(max(0, self.artifact.findData(keep)))

    def submit(self):
        def op():
            if self.artifact.currentData() is None:
                raise ValueError("No artifact available for restoration")
            self.system.restoration.submit(self.artifact.currentData(), self.issue.toPlainText())
            self.issue.clear()
        self.run(op)

    def start_next(self):
        self.run(self.system.restoration.start_next)

    def complete(self):
        rid = selected_id(self.active)
        if rid is None:
            self.ctx.notify("Select a request that is in progress", error=True)
            return
        self.run(lambda: self.system.restoration.complete(rid))

    def primary_action(self):
        self.issue.setFocus()
