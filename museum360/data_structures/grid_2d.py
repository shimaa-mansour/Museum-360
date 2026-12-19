"""Two-dimensional array (rows x cols).

Used for: the display positions inside each gallery hall. Each cell is one
showcase position and holds an artifact id or None. Because one cell can
hold only one value, two artifacts can never be placed in the same spot.

The grid is one block of rows*cols cells allocated once. Cell (r, c) is
stored at index r * cols + c (row-major order), exactly how a 2D array is
laid out in memory in Java/C++.
"""


class Grid2D:
    def __init__(self, rows, cols):
        if rows <= 0 or cols <= 0:
            raise ValueError("rows and cols must be positive")
        self._rows = rows
        self._cols = cols
        self._cells = [None] * (rows * cols)   # allocated once, never resized
        self._count = 0

    def rows(self):
        return self._rows

    def cols(self):
        return self._cols

    def capacity(self):
        return self._rows * self._cols

    def size(self):
        """Occupied cells. O(1) (kept up to date by set/clear)."""
        return self._count

    def is_full(self):
        return self._count == self.capacity()

    def in_range(self, row, col):
        return 0 <= row < self._rows and 0 <= col < self._cols

    def _index(self, row, col):
        if not self.in_range(row, col):
            raise IndexError(f"cell ({row}, {col}) is outside the "
                             f"{self._rows}x{self._cols} grid")
        return row * self._cols + col          # row-major mapping

    # ---- O(1) cell access ---------------------------------------------
    def get(self, row, col):
        return self._cells[self._index(row, col)]

    def is_free(self, row, col):
        return self.in_range(row, col) and self.get(row, col) is None

    def set(self, row, col, value):
        i = self._index(row, col)
        if self._cells[i] is None and value is not None:
            self._count += 1
        elif self._cells[i] is not None and value is None:
            self._count -= 1
        self._cells[i] = value

    def clear(self, row, col):
        old = self.get(row, col)
        self.set(row, col, None)
        return old

    # ---- O(rows * cols) scans -----------------------------------------
    def first_free(self):
        """(row, col) of the first empty cell scanning row by row, or None."""
        for r in range(self._rows):
            for c in range(self._cols):
                if self._cells[r * self._cols + c] is None:
                    return r, c
        return None

    def find(self, value):
        """(row, col) holding value, or None."""
        for r in range(self._rows):
            for c in range(self._cols):
                if self._cells[r * self._cols + c] == value:
                    return r, c
        return None

    def __iter__(self):
        """Every cell as (row, col, value), including empty ones."""
        for r in range(self._rows):
            for c in range(self._cols):
                yield r, c, self._cells[r * self._cols + c]
