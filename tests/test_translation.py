import json
import os
import tempfile
import unittest

from museum360.translation import TranslationEngine, load_corpus
from museum360.translation.prepare_mummy import prepare

# Synthetic placeholders that test the logic only; not real Egyptian text.
CORPUS = [{"id": "t1", "gardiner": ["A1", "G17", "N35"], "source": "test fixture",
           "english": "PLACEHOLDER"}]


def ask(engine, *signs):
    return engine.translate({"sequence": list(signs), "direction": "rtl"})


class TranslationTests(unittest.TestCase):
    def test_no_corpus_is_unavailable(self):
        out = ask(TranslationEngine(), "A1")
        self.assertEqual(out["status"], "unavailable")
        self.assertIsNone(out["english"])

    def test_exact_match(self):
        out = ask(TranslationEngine(CORPUS, to_arabic=lambda t: "AR " + t), "A1", "G17", "N35")
        self.assertEqual((out["english"], out["confidence"]), ("PLACEHOLDER", 1.0))
        self.assertEqual(out["arabic_method"], "machine_translation")
        self.assertFalse(out["verified"])

    def test_near_match_is_not_presented_as_translation(self):
        out = ask(TranslationEngine(CORPUS), "A1", "G17", "D21")
        self.assertEqual(out["status"], "uncertain")
        self.assertIsNone(out["english"])
        self.assertEqual(out["nearest"]["id"], "t1")

    def test_unrelated_sequence(self):
        self.assertEqual(ask(TranslationEngine(CORPUS), "D21")["status"], "unavailable")

    def test_conflicting_exact_matches(self):
        other = dict(CORPUS[0], id="t2", english="OTHER")
        out = ask(TranslationEngine(CORPUS + [other]), "A1", "G17", "N35")
        self.assertEqual(out["status"], "uncertain")
        self.assertIsNone(out["english"])

    def test_notebook_corpus_format(self):
        record = {"gardiner": "AA1-G17-N35", "transliteration": "TR",
                  "translation": "PLACEHOLDER", "arabic": "AR"}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "corpus.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump([record], handle)
            out = ask(TranslationEngine(load_corpus(path)), "Aa1", "g17", "N35")
        self.assertEqual((out["transliteration"], out["translation"]), ("TR", "PLACEHOLDER"))
        self.assertIsNone(out["english"])  # language is not recorded
        self.assertEqual(out["arabic_method"], "machine_translation")

    def test_unknown_sign_is_not_an_error(self):
        out = ask(TranslationEngine(CORPUS), "A1", "G17", "unknown")
        self.assertEqual(out["status"], "uncertain")
        self.assertIsNone(out["english"])

    def test_prepare_mummy_keeps_test_out(self):
        record = {"gardiner": "A1-G17-N35", "translation": "PLACEHOLDER", "transliteration": "TR"}
        with tempfile.TemporaryDirectory() as folder:
            for name, gardiner in (("train_labels.json", "A1-G17-N35"), ("test_labels.json", "D21-D21")):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                    json.dump([dict(record, gardiner=gardiner)], handle)
            path = os.path.join(folder, "corpus.jsonl")
            self.assertEqual(prepare(folder, path), 1)
            out = ask(TranslationEngine(load_corpus(path), to_arabic=lambda t: "AR"), "A1", "G17", "N35")
        self.assertEqual((out["transliteration"], out["arabic"]), ("TR", "AR"))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            ask(TranslationEngine(), "hello")


if __name__ == "__main__":
    unittest.main()
