"""Singly linked list.

Used for: the artifact collection. Artifacts are added and removed often and
the collection has no fixed size, so a linked list (no shifting, no resizing)
is a natural fit. We keep a `tail` pointer so appending is O(1).
"""


class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def size(self):
        return self._size

    def is_empty(self):
        return self._head is None

    # ---- insertion ------------------------------------------------------
    def add_first(self, data):
        """Insert at the head. O(1)."""
        node = Node(data)
        node.next = self._head
        self._head = node
        if self._tail is None:
            self._tail = node
        self._size += 1

    def add_last(self, data):
        """Insert at the tail. O(1) thanks to the tail pointer."""
        node = Node(data)
        if self._head is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def insert_at(self, index, data):
        """Insert at a position (0 = head). O(n). Used by undo of a delete,
        to put an artifact back exactly where it was."""
        if index < 0 or index > self._size:
            raise IndexError("index out of range")
        if index == 0:
            self.add_first(data)
            return
        if index == self._size:
            self.add_last(data)
            return
        prev = self._head
        for _ in range(index - 1):
            prev = prev.next
        node = Node(data)
        node.next = prev.next
        prev.next = node
        self._size += 1

    # ---- search: O(n) ---------------------------------------------------
    def find(self, predicate):
        """Return the first element matching predicate, or None."""
        current = self._head
        while current is not None:
            if predicate(current.data):
                return current.data
            current = current.next
        return None

    def index_of(self, predicate):
        """Position of the first element matching predicate, or -1."""
        current = self._head
        index = 0
        while current is not None:
            if predicate(current.data):
                return index
            current = current.next
            index += 1
        return -1

    def filter(self, predicate):
        """Return a NEW LinkedList with every matching element (for search)."""
        result = LinkedList()
        current = self._head
        while current is not None:
            if predicate(current.data):
                result.add_last(current.data)
            current = current.next
        return result

    # ---- update: O(n) ---------------------------------------------------
    def replace(self, predicate, new_data):
        """Replace the first matching element. Returns the old one or None."""
        current = self._head
        while current is not None:
            if predicate(current.data):
                old = current.data
                current.data = new_data
                return old
            current = current.next
        return None

    # ---- deletion: O(n) -------------------------------------------------
    def remove(self, predicate):
        """Unlink the first matching node. Returns (index, data) or None."""
        prev = None
        current = self._head
        index = 0
        while current is not None:
            if predicate(current.data):
                if prev is None:              # removing the head
                    self._head = current.next
                else:
                    prev.next = current.next
                if current is self._tail:     # removing the tail
                    self._tail = prev
                self._size -= 1
                return index, current.data
            prev = current
            current = current.next
            index += 1
        return None

    # ---- traversal ------------------------------------------------------
    def __iter__(self):
        current = self._head
        while current is not None:
            yield current.data
            current = current.next

    def __len__(self):
        return self._size
