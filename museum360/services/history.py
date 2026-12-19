"""Activity History: a stack of Actions, used for the history table and Undo."""

from ..data_structures import LinkedStack
from ..models import Action


class HistoryManager:
    def __init__(self):
        self._stack = LinkedStack()
        self.on_change = None   # set by MuseumSystem -> autosave

    def record(self, module, kind, description, data):
        self._stack.push(Action(module, kind, description, data))
        self._changed()

    def pop(self):
        return self._stack.pop()

    def peek(self):
        return self._stack.peek()

    def is_empty(self):
        return self._stack.is_empty()

    def size(self):
        return self._stack.size()

    def clear(self):
        self._stack = LinkedStack()

    def _changed(self):
        if self.on_change is not None:
            self.on_change()

    def __iter__(self):
        """Newest first."""
        return iter(self._stack)

    # ---- persistence ----------------------------------------------------
    def to_list(self):
        """Oldest first, so pushing in this order rebuilds the same stack."""
        items = [action.to_dict() for action in self._stack]
        items.reverse()
        return items

    def load_list(self, items):
        self.clear()
        for item in items:
            self._stack.push(Action.from_dict(item))


class IdGenerator:
    """Sequential readable ids: ART-0001, VIS-0001, ..."""

    def __init__(self):
        self.counters = {}

    def next(self, prefix):
        value = self.counters.get(prefix, 0) + 1
        self.counters[prefix] = value
        return f"{prefix}-{value:04d}"
