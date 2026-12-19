"""Visitor Management.

- Entry line  -> Queue (first to arrive is the first admitted).
- Admitted log -> Linked List (grows all day, used for statistics).
- Weekly trend -> fixed Array of 7 counters, one per day.
"""

from datetime import datetime, timedelta
import re

from ..data_structures import LinkedList, LinkedQueue, StaticArray
from ..models import Visitor, TICKET_TYPES, DATE_FMT, now_str

MODULE = "Visitors"


class VisitorManager:
    def __init__(self, history, ids):
        self._history = history
        self._ids = ids
        self._line = LinkedQueue()
        self._admitted = LinkedList()

    # ---- queries --------------------------------------------------------
    def waiting(self):
        return iter(self._line)

    def waiting_count(self):
        return self._line.size()

    def next_in_line(self):
        return None if self._line.is_empty() else self._line.peek()

    def admitted(self):
        return iter(self._admitted)

    def admitted_count(self):
        return self._admitted.size()

    def admitted_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        count = 0
        for v in self._admitted:
            if v.admitted_at.startswith(today):
                count += 1
        return count

    def weekly_trend(self, today=None):
        """Admitted visitors for each of the last 7 days (oldest first).

        Returns (labels, counts) where counts is a StaticArray(7):
        counts[6] is today, counts[0] is six days ago.
        """
        today = (today or datetime.now()).date()
        counts = StaticArray(7)
        for i in range(7):
            counts.set(i, 0)
        for v in self._admitted:
            day = datetime.strptime(v.admitted_at, DATE_FMT).date()
            offset = (today - day).days
            if 0 <= offset < 7:
                counts.set(6 - offset, counts.get(6 - offset) + 1)
        labels = [(today - timedelta(days=6 - i)).strftime("%a") for i in range(7)]
        return labels, counts

    # ---- operations -----------------------------------------------------
    def register(self, name, ticket_type, phone=""):
        if not name.strip():
            raise ValueError("Visitor name is required")
        if ticket_type not in TICKET_TYPES:
            raise ValueError("Choose a valid ticket type")
        phone = phone.strip()
        if phone and not re.fullmatch(r"\+?\d+", phone):
            raise ValueError("Phone must contain digits with an optional leading +")
        visitor = Visitor(self._ids.next("VIS"), name.strip(), ticket_type, phone)
        self._line.enqueue(visitor)                                 # O(1)
        self._history.record(MODULE, "REGISTER",
                             f"Visitor '{visitor.name}' joined the entry line",
                             {"id": visitor.id})
        return visitor

    def admit_next(self):
        if self._line.is_empty():
            raise ValueError("The entry line is empty")
        visitor = self._line.dequeue()                              # O(1)
        visitor.admitted_at = now_str()
        self._admitted.add_last(visitor)
        self._history.record(MODULE, "ADMIT",
                             f"Admitted visitor '{visitor.name}'",
                             {"id": visitor.id})
        return visitor

    # ---- undo -----------------------------------------------------------
    def undo(self, action):
        if action.kind == "REGISTER":
            self._line.remove_last()            # newest person leaves the line
        elif action.kind == "ADMIT":
            _, visitor = self._admitted.remove(lambda v: v.id == action.data["id"])
            visitor.admitted_at = None
            self._line.enqueue_front(visitor)   # back to the head of the line

    # ---- persistence ----------------------------------------------------
    def to_dict(self):
        return {"line": [v.to_dict() for v in self._line],
                "admitted": [v.to_dict() for v in self._admitted]}

    def load_dict(self, data):
        self._line = LinkedQueue()
        for v in data["line"]:
            self._line.enqueue(Visitor.from_dict(v))
        self._admitted = LinkedList()
        for v in data["admitted"]:
            self._admitted.add_last(Visitor.from_dict(v))
