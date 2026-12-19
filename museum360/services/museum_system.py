"""MuseumSystem: one object the GUI talks to.

It owns every manager, routes Undo to the right module, computes dashboard
statistics and saves everything to a local JSON file after each change.
"""

import json
import os

from ..models import LOC_GALLERY, LOC_STORAGE
from .history import HistoryManager, IdGenerator
from .storage_manager import StorageManager
from .gallery_manager import GalleryManager
from .artifact_manager import ArtifactManager
from .visitor_manager import VisitorManager
from .restoration_manager import RestorationManager
from .archive_managers import TimeCapsuleManager, TourManager, EventManager

DATA_VERSION = 1


class MuseumSystem:
    def __init__(self, data_path, seed_if_empty=True):
        self.data_path = data_path
        self._loading = False
        self.ids = IdGenerator()
        self.history = HistoryManager()
        self.storage = StorageManager(capacity=24)
        self.galleries = GalleryManager(self.history, max_halls=6)
        self.artifacts = ArtifactManager(self.history, self.ids,
                                         self.galleries, self.storage)
        self.visitors = VisitorManager(self.history, self.ids)
        self.restoration = RestorationManager(self.history, self.ids, self.artifacts)
        self.time_capsule = TimeCapsuleManager(self.history, self.ids, self.artifacts)
        self.tours = TourManager(self.history, self.ids, max_tours=8)
        self.events = EventManager()

        self._undo_routes = {
            "Artifacts": self.artifacts,
            "Galleries": self.galleries,
            "Visitors": self.visitors,
            "Restoration": self.restoration,
            "Time Capsule": self.time_capsule,
            "Tours": self.tours,
        }

        if os.path.exists(self.data_path):
            self.load()
        elif seed_if_empty:
            from .seed_data import seed
            seed(self)
            self.history.clear()        # demo data is not undoable
            self.save()
        self.history.on_change = self.save   # autosave after every action

    # ---- undo -----------------------------------------------------------
    def can_undo(self):
        return not self.history.is_empty()

    def undo(self):
        """Pop the newest action from the stack and reverse it."""
        if self.history.is_empty():
            raise ValueError("Nothing to undo")
        action = self.history.pop()
        self._undo_routes[action.module].undo(action)
        self.save()
        return action

    # ---- dashboard ------------------------------------------------------
    def stats(self):
        total = self.artifacts.size()
        exhibited = self.artifacts.count_by_location(LOC_GALLERY)
        stored = self.artifacts.count_by_location(LOC_STORAGE)
        return {
            "total_artifacts": total,
            "exhibited": exhibited,
            "in_storage": stored,
            "pending_restoration": self.restoration.pending_count(),
            "under_restoration": self.restoration.active_count(),
            "total_visitors": self.visitors.admitted_count(),
            "visitors_today": self.visitors.admitted_today(),
            "waiting_visitors": self.visitors.waiting_count(),
            "galleries": self.galleries.size(),
            "storage_used": self.storage.used(),
            "storage_capacity": self.storage.capacity(),
            "time_capsule_entries": self.time_capsule.size(),
            "exhibited_pct": round(100 * exhibited / total) if total else 0,
            "stored_pct": round(100 * stored / total) if total else 0,
        }

    # ---- persistence ----------------------------------------------------
    def to_dict(self):
        return {
            "version": DATA_VERSION,
            "ids": self.ids.counters,
            "storage": self.storage.to_dict(),
            "galleries": self.galleries.to_dict(),
            "artifacts": self.artifacts.to_list(),
            "visitors": self.visitors.to_dict(),
            "restoration": self.restoration.to_dict(),
            "time_capsule": self.time_capsule.to_list(),
            "tours": {"capacity": self.tours.capacity(),
                      "items": self.tours.to_list()},
            "events": self.events.to_list(),
            "history": self.history.to_list(),
        }

    def save(self):
        """Write to a temp file first, then replace: a crash mid-save can't
        corrupt the real data file."""
        if self._loading:
            return
        folder = os.path.dirname(self.data_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        tmp = self.data_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.data_path)

    def load(self):
        with open(self.data_path, encoding="utf-8") as f:
            data = json.load(f)
        self._loading = True
        try:
            self.ids.counters = data["ids"]
            self.storage.load_dict(data["storage"])
            self.galleries.load_dict(data["galleries"])
            self.artifacts.load_list(data["artifacts"])
            self.visitors.load_dict(data["visitors"])
            self.restoration.load_dict(data["restoration"])
            self.time_capsule.load_list(data["time_capsule"])
            self.tours.load_list(data["tours"]["items"], data["tours"]["capacity"])
            self.events.load_list(data["events"])
            self.history.load_list(data["history"])
        finally:
            self._loading = False
