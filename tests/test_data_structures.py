"""Unit tests for the from-scratch data structures.

Run from the project root:
    python -m unittest discover -s tests -v
"""

import unittest

from museum360.data_structures import (
    StaticArray, Grid2D, LinkedList, LinkedQueue, CircularQueue, LinkedStack,
)


class TestStaticArray(unittest.TestCase):
    def test_add_get_clear(self):
        halls = StaticArray(3)
        self.assertEqual(halls.add("Hall A"), 0)
        self.assertEqual(halls.add("Hall B"), 1)
        self.assertEqual(halls.get(1), "Hall B")
        self.assertEqual(halls.clear(0), "Hall A")
        self.assertEqual(halls.size(), 1)
        self.assertEqual(halls.first_empty_index(), 0)   # freed slot reused

    def test_full_and_bounds(self):
        slots = StaticArray(2)
        slots.add(1)
        slots.add(2)
        self.assertTrue(slots.is_full())
        with self.assertRaises(OverflowError):
            slots.add(3)
        with self.assertRaises(IndexError):
            slots.get(5)

    def test_iteration_skips_empty(self):
        arr = StaticArray(4)
        arr.set(2, "x")
        self.assertEqual(list(arr), [(2, "x")])
        self.assertEqual(arr.index_of(lambda v: v == "x"), 2)


class TestGrid2D(unittest.TestCase):
    def test_cells_and_bounds(self):
        g = Grid2D(2, 3)
        self.assertEqual(g.capacity(), 6)
        g.set(1, 2, "A")
        self.assertEqual(g.get(1, 2), "A")
        self.assertFalse(g.is_free(1, 2))
        self.assertFalse(g.is_free(5, 5))               # out of range is not free
        with self.assertRaises(IndexError):
            g.get(2, 0)
        self.assertEqual(g.find("A"), (1, 2))
        self.assertEqual(g.first_free(), (0, 0))
        self.assertEqual(g.clear(1, 2), "A")
        self.assertEqual(g.size(), 0)

    def test_full(self):
        g = Grid2D(1, 2)
        g.set(0, 0, 1)
        g.set(0, 1, 2)
        self.assertTrue(g.is_full())
        self.assertIsNone(g.first_free())
        self.assertEqual(len(list(g)), 2)


class TestLinkedList(unittest.TestCase):
    def setUp(self):
        self.lst = LinkedList()
        for name in ["Scarab", "Mask", "Papyrus"]:
            self.lst.add_last(name)

    def test_order_and_size(self):
        self.assertEqual(list(self.lst), ["Scarab", "Mask", "Papyrus"])
        self.assertEqual(len(self.lst), 3)

    def test_find_and_filter(self):
        self.assertEqual(self.lst.find(lambda x: x.startswith("M")), "Mask")
        self.assertIsNone(self.lst.find(lambda x: x == "Nope"))
        self.assertEqual(list(self.lst.filter(lambda x: "a" in x)),
                         ["Scarab", "Mask", "Papyrus"])

    def test_remove_head_middle_tail(self):
        self.assertEqual(self.lst.remove(lambda x: x == "Mask"), (1, "Mask"))
        self.assertEqual(self.lst.remove(lambda x: x == "Papyrus"), (1, "Papyrus"))
        self.lst.add_last("Stela")                      # tail must be correct
        self.assertEqual(list(self.lst), ["Scarab", "Stela"])
        self.assertEqual(self.lst.remove(lambda x: x == "Scarab"), (0, "Scarab"))
        self.assertEqual(list(self.lst), ["Stela"])
        self.assertIsNone(self.lst.remove(lambda x: x == "Nope"))

    def test_insert_at_restores_position(self):
        index, data = self.lst.remove(lambda x: x == "Mask")
        self.lst.insert_at(index, data)
        self.assertEqual(list(self.lst), ["Scarab", "Mask", "Papyrus"])

    def test_replace(self):
        old = self.lst.replace(lambda x: x == "Mask", "Golden Mask")
        self.assertEqual(old, "Mask")
        self.assertEqual(list(self.lst), ["Scarab", "Golden Mask", "Papyrus"])

    def test_remove_until_empty(self):
        for name in ["Scarab", "Mask", "Papyrus"]:
            self.lst.remove(lambda x, n=name: x == n)
        self.assertTrue(self.lst.is_empty())
        self.lst.add_last("New")
        self.assertEqual(list(self.lst), ["New"])


class TestLinkedQueue(unittest.TestCase):
    def test_fifo(self):
        q = LinkedQueue()
        for v in ["Ali", "Mona", "Omar"]:
            q.enqueue(v)
        self.assertEqual(q.peek(), "Ali")
        self.assertEqual(q.dequeue(), "Ali")
        self.assertEqual(list(q), ["Mona", "Omar"])
        q.dequeue()
        q.dequeue()
        self.assertTrue(q.is_empty())
        with self.assertRaises(IndexError):
            q.dequeue()
        q.enqueue("Sara")                                # rear reset correctly
        self.assertEqual(list(q), ["Sara"])

    def test_undo_helpers(self):
        q = LinkedQueue()
        q.enqueue(1)
        q.enqueue(2)
        served = q.dequeue()
        q.enqueue_front(served)                          # undo a serve
        self.assertEqual(list(q), [1, 2])
        self.assertEqual(q.remove_last(), 2)             # undo an enqueue
        self.assertEqual(q.remove_last(), 1)
        self.assertTrue(q.is_empty())


class TestCircularQueue(unittest.TestCase):
    def test_wrap_around(self):
        cq = CircularQueue(3)
        cq.enqueue("T1")
        cq.enqueue("T2")
        cq.enqueue("T3")
        self.assertTrue(cq.is_full())
        self.assertEqual(cq.dequeue(), "T1")
        cq.enqueue("T4")                                 # rear wraps to index 0
        self.assertEqual(list(cq), ["T2", "T3", "T4"])
        with self.assertRaises(OverflowError):
            cq.enqueue("T5")

    def test_rotate_cycles(self):
        cq = CircularQueue(3)
        for t in ["Morning", "Noon", "Evening"]:
            cq.enqueue(t)
        served = [cq.rotate() for _ in range(4)]
        self.assertEqual(served, ["Morning", "Noon", "Evening", "Morning"])
        self.assertEqual(cq.peek(), "Noon")

    def test_undo_helpers(self):
        cq = CircularQueue(3)
        for t in ["A", "B", "C"]:
            cq.enqueue(t)
        cq.rotate()                                      # B C A
        cq.enqueue_front(cq.remove_last())               # undo -> A B C
        self.assertEqual(list(cq), ["A", "B", "C"])
        cq.remove_last()
        cq.enqueue("D")
        self.assertEqual(list(cq), ["A", "B", "D"])
        empty = CircularQueue(2)
        empty.enqueue_front("X")
        self.assertEqual((empty.peek(), list(empty)), ("X", ["X"]))


class TestLinkedStack(unittest.TestCase):
    def test_lifo(self):
        s = LinkedStack()
        for op in ["add", "update", "delete"]:
            s.push(op)
        self.assertEqual(list(s), ["delete", "update", "add"])
        self.assertEqual(s.pop(), "delete")
        self.assertEqual(s.peek(), "update")
        s.pop()
        s.pop()
        with self.assertRaises(IndexError):
            s.pop()


if __name__ == "__main__":
    unittest.main()
