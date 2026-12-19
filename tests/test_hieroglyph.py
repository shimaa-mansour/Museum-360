import unittest

from museum360.hieroglyph.reading import reading_order, lookup


def d(code, x, y):
    return {"code": code, "box": [x, y, x + 10, y + 10]}


def codes(lines):
    return [[s["code"] for s in line] for line in lines]


class ReadingTests(unittest.TestCase):
    def test_rows_stacks_and_direction(self):
        dets = [d("A", 0, 0), d("B", 20, 0), d("C", 20, 11), d("D", 0, 40)]
        dets[0]["box"] = [0, 0, 10, 21]
        dets[1]["box"] = [20, 0, 30, 10]
        self.assertEqual(codes(reading_order(dets, "rows", "ltr")), [["A", "B", "C"], ["D"]])
        self.assertEqual(codes(reading_order(dets, "rows", "rtl")), [["B", "C", "A"], ["D"]])

    def test_columns_right_to_left(self):
        dets = [d("A", 0, 0), d("B", 40, 0), d("C", 40, 20)]
        self.assertEqual(codes(reading_order(dets, "columns", "rtl")), [["B", "C"], ["A"]])

    def test_lookup_never_guesses(self):
        corpus = [{"gardiner": "M23-X1-R4-X8"}]
        self.assertTrue(lookup(["m23", "x1", "r4", "x8"], corpus)["certain"])
        self.assertFalse(lookup(["M23", "X1", "R4", "A1"], corpus)["certain"])
        self.assertIsNone(lookup(["G1", "G17", "N35"], corpus))
        self.assertIsNone(lookup(["M23", "X1"], corpus))
