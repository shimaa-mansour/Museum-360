"""Time Capsule (Linked List), guided tours (Circular Queue) and events (Linked List)."""

from ..data_structures import LinkedList, CircularQueue
from ..models import TimeCapsuleEntry, Tour, Event


class TimeCapsuleManager:
    """Digital archive of stories. Entries are appended over the years and
    can be removed from anywhere, so a Linked List fits."""

    MODULE = "Time Capsule"

    def __init__(self, history, ids, artifacts):
        self._history = history
        self._ids = ids
        self._artifacts = artifacts
        self._entries = LinkedList()

    def all(self):
        return iter(self._entries)

    def size(self):
        return self._entries.size()

    def get(self, entry_id):
        return self._entries.find(lambda e: e.id == entry_id)

    def search(self, text):
        text = text.strip().lower()
        if not text:
            return self._entries
        return self._entries.filter(lambda e: text in e.title.lower()
                                    or text in e.story.lower()
                                    or text in e.author.lower())

    def for_artifact(self, artifact_id):
        return self._entries.filter(lambda e: e.artifact_id == artifact_id)

    def add(self, title, story, author, artifact_id=None):
        if not title.strip() or not story.strip() or not author.strip():
            raise ValueError("Title, story and author are required")
        if artifact_id and self._artifacts.get(artifact_id) is None:
            raise ValueError("Linked artifact not found")
        entry = TimeCapsuleEntry(self._ids.next("CAP"), title.strip(),
                                 story.strip(), author.strip(), artifact_id or None)
        self._entries.add_last(entry)
        self._history.record(self.MODULE, "ADD",
                             f"Archived story '{entry.title}'", {"id": entry.id})
        return entry

    def delete(self, entry_id):
        found = self._entries.remove(lambda e: e.id == entry_id)
        if found is None:
            raise ValueError("Entry not found")
        index, entry = found
        self._history.record(self.MODULE, "DELETE",
                             f"Removed story '{entry.title}'",
                             {"index": index, "entry": entry.to_dict()})

    def undo(self, action):
        d = action.data
        if action.kind == "ADD":
            self._entries.remove(lambda e: e.id == d["id"])
        elif action.kind == "DELETE":
            self._entries.insert_at(d["index"], TimeCapsuleEntry.from_dict(d["entry"]))

    def to_list(self):
        return [e.to_dict() for e in self._entries]

    def load_list(self, items):
        self._entries = LinkedList()
        for e in items:
            self._entries.add_last(TimeCapsuleEntry.from_dict(e))


class TourManager:
    """Daily guided tours repeat in a fixed cycle -> Circular Queue.
    'Run next tour' serves the front tour and sends it to the back."""

    MODULE = "Tours"

    def __init__(self, history, ids, max_tours=8):
        self._history = history
        self._ids = ids
        self._tours = CircularQueue(max_tours)

    def all(self):
        return iter(self._tours)

    def size(self):
        return self._tours.size()

    def capacity(self):
        return self._tours.capacity()

    def current(self):
        return None if self._tours.is_empty() else self._tours.peek()

    def slots(self):
        """(cells, front, rear) of the circular queue's array, for the diagram."""
        return self._tours.snapshot()

    def add(self, name, time, guide):
        if not name.strip() or not time.strip() or not guide.strip():
            raise ValueError("Tour name, time and guide are required")
        if self._tours.is_full():
            raise ValueError(f"The schedule holds at most {self.capacity()} tours")
        tour = Tour(self._ids.next("TOUR"), name.strip(), time.strip(), guide.strip())
        self._tours.enqueue(tour)
        self._history.record(self.MODULE, "ADD", f"Scheduled tour '{tour.name}'",
                             {"id": tour.id})
        return tour

    def run_next(self):
        if self._tours.is_empty():
            raise ValueError("No tours scheduled")
        tour = self._tours.rotate()
        self._history.record(self.MODULE, "RUN", f"Started tour '{tour.name}'",
                             {"id": tour.id})
        return tour

    def undo(self, action):
        if action.kind == "ADD":
            self._tours.remove_last()
        elif action.kind == "RUN":
            self._tours.enqueue_front(self._tours.remove_last())   # reverse rotate

    def to_list(self):
        return [t.to_dict() for t in self._tours]

    def load_list(self, items, max_tours=8):
        self._tours = CircularQueue(max_tours)
        for t in items:
            self._tours.enqueue(Tour.from_dict(t))


class EventManager:
    """Upcoming events shown on the dashboard (Linked List, read-mostly)."""

    def __init__(self):
        self._events = LinkedList()

    def add(self, title, date, kind, image=""):
        self._events.add_last(Event(title, date, kind, image))

    def all(self):
        return iter(self._events)

    def to_list(self):
        return [e.to_dict() for e in self._events]

    def load_list(self, items):
        self._events = LinkedList()
        for e in items:
            self._events.add_last(Event.from_dict(e))
