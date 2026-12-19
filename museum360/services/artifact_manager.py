"""Artifact Management: the whole collection is a singly Linked List.

Every artifact lives either in a gallery hall (gallery_index) or on a storage
shelf (storage_slot). This manager keeps the artifact, the hall array and the
storage array consistent, and records every change on the history stack.
"""

from ..data_structures import LinkedList
from ..models import (Artifact, LOC_GALLERY, LOC_STORAGE, COND_GOOD)

MODULE = "Artifacts"
EDITABLE_FIELDS = ("name", "era", "category", "material", "description", "image")


class ArtifactManager:
    def __init__(self, history, ids, galleries, storage):
        self._history = history
        self._ids = ids
        self._galleries = galleries
        self._storage = storage
        self._items = LinkedList()

    # ---- queries --------------------------------------------------------
    def size(self):
        return self._items.size()

    def all(self):
        return iter(self._items)

    def get(self, artifact_id):
        return self._items.find(lambda a: a.id == artifact_id)

    def search(self, text):
        """Linear search over the list on id, name, era, category, material."""
        text = text.strip().lower()
        if not text:
            return self._items
        return self._items.filter(lambda a: any(
            text in str(getattr(a, f)).lower()
            for f in ("id", "name", "era", "category", "material")))

    def in_gallery(self, index):
        return self._items.filter(lambda a: a.location == LOC_GALLERY
                                  and a.gallery_index == index)

    def count_by_location(self, location):
        count = 0
        for a in self._items:
            if a.location == location:
                count += 1
        return count

    def location_label(self, artifact):
        if artifact.location == LOC_GALLERY:
            pos = self._galleries.position_label(artifact.gallery_row, artifact.gallery_col)
            return f"{self._galleries.get(artifact.gallery_index).name} · {pos}"
        return f"Storage {self._storage.slot_code(artifact.storage_slot)}"

    # ---- placement helpers (keep arrays and artifact in sync) -----------
    def _pick_cell(self, index, row, col):
        """Validate a hall position, or take the first free one."""
        if not self._galleries.exists(index):
            raise ValueError("Choose an existing gallery")
        if (row is None) != (col is None):
            raise ValueError("Specify both row and column, or neither")
        if row is None:
            cell = self._galleries.first_free_cell(index)
            if cell is None:
                raise ValueError(f"Gallery '{self._galleries.get(index).name}' is full")
            return cell
        if not self._galleries.is_cell_free(index, row, col):
            raise ValueError(f"Position {self._galleries.position_label(row, col)} "
                             "is taken or outside the hall")
        return row, col

    def _pick_shelf(self, slot):
        if slot is None:
            slot = self._storage.first_free()
            if slot == -1:
                raise ValueError("Storage is full")
        elif not isinstance(slot, int) or isinstance(slot, bool) or not 0 <= slot < self._storage.capacity():
            raise ValueError("Shelf is outside storage")
        elif not self._storage.is_free(slot):
            raise ValueError(f"Shelf {self._storage.slot_code(slot)} is occupied")
        return slot

    def _place(self, artifact, location, gallery_index=None, gallery_row=None,
               gallery_col=None, storage_slot=None):
        in_gallery = location == LOC_GALLERY
        artifact.location = location
        artifact.gallery_index = gallery_index if in_gallery else None
        artifact.gallery_row = gallery_row if in_gallery else None
        artifact.gallery_col = gallery_col if in_gallery else None
        artifact.storage_slot = None if in_gallery else storage_slot
        if in_gallery:
            self._galleries.occupy(gallery_index, gallery_row, gallery_col, artifact.id)
        else:
            self._storage.occupy(storage_slot, artifact.id)

    def _release(self, artifact):
        if artifact.location == LOC_STORAGE and artifact.storage_slot is not None:
            self._storage.release(artifact.storage_slot)
        elif artifact.location == LOC_GALLERY and artifact.gallery_index is not None:
            self._galleries.release(artifact.gallery_index,
                                    artifact.gallery_row, artifact.gallery_col)

    @staticmethod
    def _placement(artifact):
        return {"location": artifact.location,
                "gallery_index": artifact.gallery_index,
                "gallery_row": artifact.gallery_row,
                "gallery_col": artifact.gallery_col,
                "storage_slot": artifact.storage_slot}

    @staticmethod
    def _validate(fields):
        for key in ("name", "era", "category", "material"):
            if not isinstance(fields.get(key), str) or not fields[key].strip():
                raise ValueError(f"{key.capitalize()} is required")

    # ---- operations -----------------------------------------------------
    def add(self, name, era, category, material, description="", image="",
            location=LOC_STORAGE, gallery_index=None, gallery_row=None,
            gallery_col=None, storage_slot=None):
        self._validate(locals())
        if not isinstance(description, str) or not isinstance(image, str):
            raise ValueError("Description and image must be text")
        if location not in (LOC_GALLERY, LOC_STORAGE):
            raise ValueError("Unknown artifact location")
        if location == LOC_GALLERY:
            gallery_row, gallery_col = self._pick_cell(gallery_index, gallery_row, gallery_col)
        else:
            storage_slot = self._pick_shelf(storage_slot)
        artifact = Artifact(self._ids.next("ART"), name.strip(), era.strip(),
                            category.strip(), material.strip(),
                            description.strip(), image)
        self._place(artifact, location, gallery_index, gallery_row, gallery_col,
                    storage_slot)
        self._items.add_last(artifact)                     # O(1) with tail
        self._history.record(MODULE, "ADD",
                             f"Added artifact '{artifact.name}' ({artifact.id})",
                             {"id": artifact.id})
        return artifact

    def update(self, artifact_id, **changes):
        artifact = self.get(artifact_id)
        if artifact is None:
            raise ValueError("Artifact not found")
        merged = artifact.to_dict()
        merged.update({k: v for k, v in changes.items() if k in EDITABLE_FIELDS})
        self._validate(merged)
        if not isinstance(merged["description"], str) or not isinstance(merged["image"], str):
            raise ValueError("Description and image must be text")
        old = artifact.to_dict()
        for key in EDITABLE_FIELDS:
            value = merged[key]
            setattr(artifact, key, value.strip() if isinstance(value, str) else value)
        self._history.record(MODULE, "UPDATE",
                             f"Updated artifact '{artifact.name}' ({artifact.id})",
                             {"old": old})
        return artifact

    def delete(self, artifact_id):
        artifact = self.get(artifact_id)
        if artifact is None:
            raise ValueError("Artifact not found")
        if artifact.condition != COND_GOOD:
            raise ValueError("Cannot delete an artifact that is in restoration")
        index, _ = self._items.remove(lambda a: a.id == artifact_id)
        self._release(artifact)
        self._history.record(MODULE, "DELETE",
                             f"Deleted artifact '{artifact.name}' ({artifact.id})",
                             {"index": index, "artifact": artifact.to_dict()})

    def move_to_gallery(self, artifact_id, gallery_index, row=None, col=None):
        """Move into a hall position (any free one if row/col not given).
        Also used to move an artifact to another showcase in the same hall."""
        artifact = self.get(artifact_id)
        if artifact is None:
            raise ValueError("Artifact not found")
        if (artifact.location == LOC_GALLERY and artifact.gallery_index == gallery_index
                and (row is None or (row, col) == (artifact.gallery_row, artifact.gallery_col))):
            raise ValueError("The artifact is already in this position")
        row, col = self._pick_cell(gallery_index, row, col)
        old = self._placement(artifact)
        self._release(artifact)
        self._place(artifact, LOC_GALLERY, gallery_index, row, col)
        self._history.record(
            MODULE, "MOVE",
            f"Moved '{artifact.name}' to {self._galleries.get(gallery_index).name} "
            f"{self._galleries.position_label(row, col)}",
            {"id": artifact.id, "old": old})

    def move_to_storage(self, artifact_id, storage_slot=None):
        artifact = self.get(artifact_id)
        if artifact is None:
            raise ValueError("Artifact not found")
        if artifact.location == LOC_STORAGE and storage_slot in (None, artifact.storage_slot):
            raise ValueError("The artifact is already on this shelf")
        old = self._placement(artifact)
        slot = self._pick_shelf(storage_slot)    # validate before releasing old location
        self._release(artifact)
        self._place(artifact, LOC_STORAGE, storage_slot=slot)
        self._history.record(
            MODULE, "MOVE",
            f"Moved '{artifact.name}' to storage {self._storage.slot_code(slot)}",
            {"id": artifact.id, "old": old})

    def set_condition(self, artifact_id, condition):
        """Called by the restoration module (its history entry covers it)."""
        self.get(artifact_id).condition = condition

    # ---- undo -----------------------------------------------------------
    def undo(self, action):
        d = action.data
        if action.kind == "ADD":
            _, artifact = self._items.remove(lambda a: a.id == d["id"])
            self._release(artifact)
        elif action.kind == "DELETE":
            artifact = Artifact.from_dict(d["artifact"])
            self._items.insert_at(d["index"], artifact)    # same position
            placement = self._placement(artifact)
            self._place(artifact, **placement)             # re-occupy cell/shelf
        elif action.kind == "UPDATE":
            old = Artifact.from_dict(d["old"])
            self._items.replace(lambda a: a.id == old.id, old)
        elif action.kind == "MOVE":
            artifact = self.get(d["id"])
            self._release(artifact)
            self._place(artifact, **d["old"])

    # ---- persistence ----------------------------------------------------
    def to_list(self):
        return [a.to_dict() for a in self._items]

    def load_list(self, items):
        self._items = LinkedList()
        for item in items:
            self._items.add_last(Artifact.from_dict(item))
