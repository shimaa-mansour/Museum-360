"""Fixed-size array (static array).

Used for: gallery halls and storage slots. A museum has a fixed number of
halls and a fixed number of storage shelves, so a fixed-capacity array with
index access fits the real-world constraint.

Python has no built-in static array, so we allocate a block of `capacity`
cells once (`[None] * capacity`) and never grow or shrink it. All operations
below work by index only, exactly like an array in Java/C++.
"""


class StaticArray:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._cells = [None] * capacity   # allocated once, never resized
        self._count = 0                   # number of occupied cells

    # ---- basic info -----------------------------------------------------
    def capacity(self):
        return self._capacity

    def size(self):
        """Number of occupied cells. O(1)."""
        return self._count

    def is_full(self):
        return self._count == self._capacity

    def is_empty(self):
        return self._count == 0

    def _check_index(self, index):
        if index < 0 or index >= self._capacity:
            raise IndexError(f"index {index} out of range 0..{self._capacity - 1}")

    # ---- index access: O(1) ------------------------------------------
    def get(self, index):
        self._check_index(index)
        return self._cells[index]

    def set(self, index, value):
        """Put a value in a cell (overwrite allowed). O(1)."""
        self._check_index(index)
        if self._cells[index] is None and value is not None:
            self._count += 1
        elif self._cells[index] is not None and value is None:
            self._count -= 1
        self._cells[index] = value

    def clear(self, index):
        """Empty a cell and return what was in it. O(1)."""
        self._check_index(index)
        old = self._cells[index]
        self.set(index, None)
        return old

    # ---- searching: O(n) linear scan -----------------------------------
    def first_empty_index(self):
        """Index of the first free cell, or -1 if the array is full."""
        for i in range(self._capacity):
            if self._cells[i] is None:
                return i
        return -1

    def add(self, value):
        """Store value in the first free cell. Returns the index. O(n)."""
        index = self.first_empty_index()
        if index == -1:
            raise OverflowError("array is full")
        self.set(index, value)
        return index

    def index_of(self, predicate):
        """Index of the first occupied cell matching predicate, else -1."""
        for i in range(self._capacity):
            item = self._cells[i]
            if item is not None and predicate(item):
                return i
        return -1

    # ---- traversal ------------------------------------------------------
    def __iter__(self):
        """Yield (index, value) for every occupied cell."""
        for i in range(self._capacity):
            if self._cells[i] is not None:
                yield i, self._cells[i]

    def __len__(self):
        return self._count
