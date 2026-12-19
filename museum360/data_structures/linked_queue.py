"""Queue (FIFO) built on linked nodes.

Used for: the visitor entry line and restoration requests. Both are served
first-come, first-served, which is exactly FIFO. Linked nodes give an
unbounded queue with O(1) enqueue (at rear) and O(1) dequeue (at front).
"""

from .linked_list import Node


class LinkedQueue:
    def __init__(self):
        self._front = None
        self._rear = None
        self._size = 0

    def size(self):
        return self._size

    def is_empty(self):
        return self._front is None

    def enqueue(self, data):
        """Add to the rear. O(1)."""
        node = Node(data)
        if self._rear is None:
            self._front = self._rear = node
        else:
            self._rear.next = node
            self._rear = node
        self._size += 1

    def dequeue(self):
        """Remove and return the front element. O(1)."""
        if self._front is None:
            raise IndexError("dequeue from empty queue")
        node = self._front
        self._front = node.next
        if self._front is None:
            self._rear = None
        self._size -= 1
        return node.data

    def peek(self):
        """Front element without removing it. O(1)."""
        if self._front is None:
            raise IndexError("peek from empty queue")
        return self._front.data

    def enqueue_front(self, data):
        """Put an element back at the FRONT. O(1).
        Only used by Undo, to restore a visitor/request that was just served,
        so the queue returns to its exact previous state."""
        node = Node(data)
        node.next = self._front
        self._front = node
        if self._rear is None:
            self._rear = node
        self._size += 1

    def remove_last(self):
        """Remove the rear element. O(n) (singly linked).
        Only used by Undo of an enqueue."""
        if self._front is None:
            raise IndexError("remove from empty queue")
        if self._front is self._rear:
            data = self._front.data
            self._front = self._rear = None
            self._size -= 1
            return data
        current = self._front
        while current.next is not self._rear:
            current = current.next
        data = self._rear.data
        current.next = None
        self._rear = current
        self._size -= 1
        return data

    def __iter__(self):
        """Front to rear, for displaying the line in a table."""
        current = self._front
        while current is not None:
            yield current.data
            current = current.next

    def __len__(self):
        return self._size
