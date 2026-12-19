"""Circular queue on a fixed-size array.

Used for: the repeating guided-tour schedule. The museum runs a fixed set of
tours in a loop (tour 1, 2, 3, then back to 1). `rotate()` serves the front
tour and sends it to the rear, so the schedule cycles forever without
allocating anything new. front/rear wrap around with modulo arithmetic.
"""


class CircularQueue:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._items = [None] * capacity   # fixed array, never resized
        self._front = 0
        self._rear = -1
        self._count = 0

    def capacity(self):
        return self._capacity

    def size(self):
        return self._count

    def is_empty(self):
        return self._count == 0

    def is_full(self):
        return self._count == self._capacity

    def enqueue(self, data):
        """O(1). rear moves forward and wraps to 0 after the last cell."""
        if self.is_full():
            raise OverflowError("circular queue is full")
        self._rear = (self._rear + 1) % self._capacity
        self._items[self._rear] = data
        self._count += 1

    def dequeue(self):
        """O(1). front moves forward and wraps to 0 after the last cell."""
        if self.is_empty():
            raise IndexError("dequeue from empty circular queue")
        data = self._items[self._front]
        self._items[self._front] = None
        self._front = (self._front + 1) % self._capacity
        self._count -= 1
        return data

    def peek(self):
        if self.is_empty():
            raise IndexError("peek from empty circular queue")
        return self._items[self._front]

    def rotate(self):
        """Serve the current tour and schedule it again at the end. O(1)."""
        data = self.dequeue()
        self.enqueue(data)
        return data

    def remove_last(self):
        """Remove the rear element. O(1). Used only by Undo (of an add)."""
        if self.is_empty():
            raise IndexError("remove from empty circular queue")
        data = self._items[self._rear]
        self._items[self._rear] = None
        self._rear = (self._rear - 1) % self._capacity
        self._count -= 1
        return data

    def enqueue_front(self, data):
        """Put an element back at the front. O(1). Used only by Undo."""
        if self.is_full():
            raise OverflowError("circular queue is full")
        self._front = (self._front - 1) % self._capacity
        self._items[self._front] = data
        self._count += 1
        if self._count == 1:
            self._rear = self._front

    def snapshot(self):
        """Raw view of the fixed array for the GUI diagram:
        (cells, front index, rear index). Empty cells are None."""
        return list(self._items), self._front, self._rear

    def __iter__(self):
        """Front to rear, following the wrap-around."""
        for i in range(self._count):
            yield self._items[(self._front + i) % self._capacity]

    def __len__(self):
        return self._count
