"""Storage Management: storage shelves are a fixed-size Array.

Each cell holds the id of the artifact on that shelf, or None if it is empty.
Shelf number = array index, so finding what is on shelf k is O(1).
"""

from ..data_structures import StaticArray


class StorageManager:
    def __init__(self, capacity=24):
        self._slots = StaticArray(capacity)

    def capacity(self):
        return self._slots.capacity()

    def used(self):
        return self._slots.size()

    def free(self):
        return self.capacity() - self.used()

    @staticmethod
    def slot_code(index):
        """Human label for a shelf: S-01, S-02, ..."""
        return f"S-{index + 1:02d}"

    def artifact_at(self, index):
        return self._slots.get(index)

    def is_free(self, index):
        return self._slots.get(index) is None

    def first_free(self):
        return self._slots.first_empty_index()

    def occupy(self, index, artifact_id):
        if not self.is_free(index):
            raise ValueError(f"Shelf {self.slot_code(index)} is already occupied")
        self._slots.set(index, artifact_id)

    def release(self, index):
        return self._slots.clear(index)

    def cells(self):
        """Every shelf (including empty ones) as (index, artifact_id|None),
        for the storage grid in the GUI."""
        for i in range(self.capacity()):
            yield i, self._slots.get(i)

    # ---- persistence ----------------------------------------------------
    def to_dict(self):
        return {"capacity": self.capacity(),
                "slots": [aid for _, aid in self.cells()]}

    def load_dict(self, data):
        self._slots = StaticArray(data["capacity"])
        for i, aid in enumerate(data["slots"]):
            if aid is not None:
                self._slots.set(i, aid)
