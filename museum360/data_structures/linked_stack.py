"""Stack (LIFO) built on linked nodes.

Used for: Activity History and Undo. Every operation is pushed; Undo pops the
most recent one and reverses it. Last done = first undone, which is LIFO.
"""

from .linked_list import Node


class LinkedStack:
    def __init__(self):
        self._top = None
        self._size = 0

    def size(self):
        return self._size

    def is_empty(self):
        return self._top is None

    def push(self, data):
        """O(1)."""
        node = Node(data)
        node.next = self._top
        self._top = node
        self._size += 1

    def pop(self):
        """O(1)."""
        if self._top is None:
            raise IndexError("pop from empty stack")
        node = self._top
        self._top = node.next
        self._size -= 1
        return node.data

    def peek(self):
        if self._top is None:
            raise IndexError("peek from empty stack")
        return self._top.data

    def __iter__(self):
        """Top (newest) to bottom (oldest), for the history table."""
        current = self._top
        while current is not None:
            yield current.data
            current = current.next

    def __len__(self):
        return self._size
