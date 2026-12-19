"""Gallery & Exhibition Management.

- The halls themselves      -> 1D Array (fixed number of hall positions).
- Showcases inside each hall -> 2D Array (rows x cols). A cell holds the id
  of the artifact displayed there, so two artifacts can never share a spot.

The two arrays are parallel: hall i is described by _halls[i] and its
floor plan is _grids[i].
"""

from ..data_structures import StaticArray, Grid2D
from ..models import Gallery

MODULE = "Galleries"
MAX_SIDE = 6          # max rows / cols of one hall


class GalleryManager:
    def __init__(self, history, max_halls=6):
        self._history = history
        self._halls = StaticArray(max_halls)
        self._grids = StaticArray(max_halls)

    # ---- queries --------------------------------------------------------
    def max_halls(self):
        return self._halls.capacity()

    def size(self):
        return self._halls.size()

    def get(self, index):
        return self._halls.get(index)

    def grid(self, index):
        return self._grids.get(index)

    def exists(self, index):
        return (index is not None and 0 <= index < self.max_halls()
                and self._halls.get(index) is not None)

    def all(self):
        """(index, Gallery) for every existing hall."""
        return iter(self._halls)

    def count_artifacts_in(self, index):
        return self.grid(index).size()                 # O(1)

    def free_places(self, index):
        grid = self.grid(index)
        return grid.capacity() - grid.size()

    @staticmethod
    def position_label(row, col):
        """Showcase label shown to the user: row letter + column number, e.g. B3."""
        return f"{chr(ord('A') + row)}{col + 1}"

    # ---- cells (called by ArtifactManager) ------------------------------
    def first_free_cell(self, index):
        return self.grid(index).first_free()

    def is_cell_free(self, index, row, col):
        return self.grid(index).is_free(row, col)

    def occupy(self, index, row, col, artifact_id):
        grid = self.grid(index)
        if not grid.in_range(row, col):
            raise ValueError("That position is outside the hall")
        if grid.get(row, col) is not None:
            raise ValueError(f"Position {self.position_label(row, col)} is taken")
        grid.set(row, col, artifact_id)

    def release(self, index, row, col):
        return self.grid(index).clear(row, col)

    # ---- validation -----------------------------------------------------
    @staticmethod
    def _validate(name, theme, rows, cols):
        if not name.strip():
            raise ValueError("Gallery name is required")
        if not theme.strip():
            raise ValueError("Gallery theme is required")
        for value, label in ((rows, "Rows"), (cols, "Columns")):
            if not isinstance(value, int) or not 1 <= value <= MAX_SIDE:
                raise ValueError(f"{label} must be between 1 and {MAX_SIDE}")

    @staticmethod
    def _resized(grid, rows, cols):
        """Copy a grid into a new rows x cols grid. Fails if an occupied
        showcase would fall outside the new size."""
        new_grid = Grid2D(rows, cols)
        for r, c, value in grid:
            if value is not None:
                if not new_grid.in_range(r, c):
                    raise ValueError("An artifact stands outside the new size; "
                                     "move it first")
                new_grid.set(r, c, value)
        return new_grid

    # ---- operations -----------------------------------------------------
    def add(self, name, theme, rows, cols):
        self._validate(name, theme, rows, cols)
        if self._halls.is_full():
            raise ValueError(f"The museum has only {self.max_halls()} hall positions")
        gallery = Gallery(name.strip(), theme.strip(), rows, cols)
        index = self._halls.add(gallery)
        self._grids.set(index, Grid2D(rows, cols))
        self._history.record(MODULE, "ADD", f"Created gallery '{gallery.name}'",
                             {"index": index})
        return index

    def update(self, index, name, theme, rows, cols):
        self._validate(name, theme, rows, cols)
        if not self.exists(index):
            raise ValueError("Gallery not found")
        old = self.get(index)
        new_grid = self._resized(self.grid(index), rows, cols)
        self._halls.set(index, Gallery(name.strip(), theme.strip(), rows, cols))
        self._grids.set(index, new_grid)
        self._history.record(MODULE, "UPDATE", f"Updated gallery '{name.strip()}'",
                             {"index": index, "old": old.to_dict()})

    def remove(self, index):
        if not self.exists(index):
            raise ValueError("Gallery not found")
        gallery = self.get(index)
        if self.count_artifacts_in(index) > 0:
            raise ValueError("Move the artifacts out of this hall before removing it")
        self._halls.clear(index)
        self._grids.clear(index)
        self._history.record(MODULE, "REMOVE", f"Removed gallery '{gallery.name}'",
                             {"index": index, "gallery": gallery.to_dict()})

    # ---- undo -----------------------------------------------------------
    def undo(self, action):
        d = action.data
        i = d.get("index")
        if action.kind == "ADD":
            self._halls.clear(i)
            self._grids.clear(i)
        elif action.kind == "UPDATE":
            old = Gallery.from_dict(d["old"])
            self._grids.set(i, self._resized(self.grid(i), old.rows, old.cols))
            self._halls.set(i, old)
        elif action.kind == "REMOVE":
            g = Gallery.from_dict(d["gallery"])
            self._halls.set(i, g)
            self._grids.set(i, Grid2D(g.rows, g.cols))

    # ---- persistence ----------------------------------------------------
    def to_dict(self):
        halls = []
        for i in range(self.max_halls()):
            g = self._halls.get(i)
            if g is None:
                halls.append(None)
            else:
                cells = [[r, c, v] for r, c, v in self.grid(i) if v is not None]
                halls.append({"gallery": g.to_dict(), "cells": cells})
        return {"max_halls": self.max_halls(), "halls": halls}

    def load_dict(self, data):
        self._halls = StaticArray(data["max_halls"])
        self._grids = StaticArray(data["max_halls"])
        for i, h in enumerate(data["halls"]):
            if h is not None:
                g = Gallery.from_dict(h["gallery"])
                grid = Grid2D(g.rows, g.cols)
                for r, c, v in h["cells"]:
                    grid.set(r, c, v)
                self._halls.set(i, g)
                self._grids.set(i, grid)
