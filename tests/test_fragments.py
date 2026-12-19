import unittest
from museum360.hieroglyph.fragments import fragments


class PhraseTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="one", source="fixture", gardiner="A1-G17-N35",
                        translation="Example", arabic="مثال")
        self.seq = ["X1", "A1", "G17", "N35"]

    def test_exact_span_only(self):
        result = fragments(self.seq, [self.row])
        self.assertEqual([(p["start"], p["end"], p["arabic"]) for p in result],
                         [(2, 4, "مثال")])
        self.assertEqual(fragments(self.seq[1:], [self.row]), [])

    def test_ambiguous_or_low_confidence(self):
        self.assertFalse(fragments(self.seq, [self.row, dict(self.row, translation="Other")]))
        order = [dict(uncertain=i == 1) for i in range(4)]
        self.assertFalse(fragments(self.seq, [self.row], order))

    def test_no_guess_without_corpus(self):
        self.assertFalse(fragments(["G39", "I9", "A1"], []))
