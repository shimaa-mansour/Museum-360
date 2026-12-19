import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from museum360.hieroglyph import inference
from museum360.hieroglyph.reading import choose_order, reading_order
from museum360.translation.prepare_mummy import prepare
from museum360.translation.arabic import enrich
from tools.evaluate_reading import evaluate


def sign(code, x, y, w=10, h=10):
    return dict(code=code, box=[x, y, x+w, y+h])


class SequenceTests(TestCase):
    def test_stack_bridged_by_tall_neighbour(self):
        items = [sign("A1", 0, 0), sign("X1", 0, 12), sign("N35", 18, 0, h=23)]
        lines = reading_order(items[::-1], "rows", "ltr")
        self.assertEqual(lines, [items])

    def test_compare_abstains_on_ties_and_no_match(self):
        items = [sign("A1", 0, 0), sign("X1", 14, 0), sign("N35", 27, 0)]
        seq = [d["code"] for d in items]
        corpus = [{"gardiner": seq}, {"gardiner": seq[::-1]}]
        for rows in ([], corpus):
            self.assertIsNone(choose_order(items, "rows", "auto", rows)[1])
        self.assertEqual(choose_order(items, "rows", "auto", corpus[:1])[1], "ltr")
        self.assertEqual(choose_order(items, "rows", "auto", corpus[1:])[1], "rtl")

    def test_column_group(self):
        left, right = sign("A1", 0, 0), sign("X1", 12, 0)
        base = sign("N35", 0, 20, w=22)
        self.assertEqual(reading_order([base, left, right], "columns", "rtl"), [[right, left, base]])

    def test_evaluation_counts_missed_symbols(self):
        case = dict(layout="rows", direction="ltr", detections=[sign("N35", 0, 0)], expected=["A1","N35"])
        self.assertEqual(evaluate([case])["sign_error_rate"], 0.5)

    def test_prepare_lookup_and_arabic_export(self):
        with TemporaryDirectory() as directory, patch.object(inference, "MODEL_DIR", Path(directory)):
            root = Path(directory)
            record = {"gardiner":"A1-N35-X1", "translation":"QA", "transcription":"TR"}
            for name in ("train_labels.json", "TEST_labels.json", "unknown_labels.json"):
                (root / name).write_text(json.dumps([record]))
            self.assertEqual(prepare(root, root / "train.jsonl"), 1)
            enrich(root / "train.jsonl", root / "corpus.jsonl", lambda text: "اختبار", "eng_Latn")
            (root / "corpus.json").write_text("invalid old export")
            answer = inference.manual_lookup("a01 N35-x1")["translation"]
            self.assertEqual((answer["arabic"], answer["transliteration"]), ("اختبار", "TR"))
            self.assertFalse(answer["verified"])
            self.assertEqual(inference.manual_lookup("a1 n35 g1")["translation"]["status"], "uncertain")
            with self.assertRaises(FileExistsError):
                enrich(root / "train.jsonl", root / "corpus.jsonl", str, "eng_Latn")

    def test_manual_bad_codes(self):
        for value in ([], "", "A1", "A1 N35 xxx", "A1 " * 129):
            with self.assertRaises(ValueError):
                inference.manual_lookup(value)

    def test_import_refuses_bad_boxes_and_scores(self):
        row = dict(code="A1", box=[1, 1, 5, 5], confidence=.8)
        for change in (dict(box=[1, 1, 7, 80]), dict(confidence=float("nan")),
                       dict(confidence=True), dict(code="unrecognized")):
            with self.assertRaises(ValueError):
                inference.import_boxes({"result": dict(image_width=20, image_height=20,
                                                       detections=[row | change])})

    def test_import_direction_unresolved(self):
        with TemporaryDirectory() as directory, patch.object(inference, "MODEL_DIR", Path(directory)):
            rows = [dict(code=code, box=[x, 1, x+5, 8], confidence=.9)
                    for code, x in zip(["A1","X1","N35"], [0, 10, 20])]
            result = inference.import_boxes({"result": dict(image_width=30, image_height=10,
                                             detections=rows), "direction": "auto"})
            self.assertIsNone(result["direction"])
            self.assertIsNone(result["match"])
            self.assertIsNone(result["translation"]["translation"])
            self.assertEqual(result["alternatives"]["ltr"], ["A1","X1","N35"])
