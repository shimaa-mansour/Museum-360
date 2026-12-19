"""Base class for module pages."""

from PySide6.QtWidgets import QWidget, QVBoxLayout


class ModulePage(QWidget):
    """ctx is the main window: it gives access to the MuseumSystem and to
    notify() for the confirmation / error messages."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.system = ctx.system
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(22, 16, 22, 20)
        self.root.setSpacing(14)

    def refresh(self):
        pass

    def primary_action(self):
        """Called by the dashboard's Quick Actions."""

    def run(self, fn):
        """Run one service operation; show its error, or refresh and confirm."""
        try:
            result = fn()
        except ValueError as e:
            self.ctx.notify(str(e), error=True)
            return None
        self.done()
        return result

    def done(self):
        self.refresh()
        if self.system.can_undo():
            self.ctx.notify(self.system.history.peek().description)
