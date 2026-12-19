import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from museum360.hieroglyph import inference


class AIConfigTests(unittest.TestCase):
    def test_normalize_class_map(self):
        expected = {0: "A1", 1: "Aa15"}
        for mapping in (["a1", "AA15"], {"0": "a1", "1": "AA15"}, {"a1": 0, "AA15": 1}):
            self.assertEqual(inference.normalize_map(mapping), expected)
        for mapping in ({"1": "A1"}, ["A1", "a1"], ["not hieroglyph"], [1], {"a1": 0, "n35": 0}):
            with self.assertRaises(ValueError):
                inference.normalize_map(mapping)

    def test_weights_must_match_class_map(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Sentinel files only. Mock the YOLO constructor; never unpickle unknown weights.
            (root / "best.pt").touch()
            (root / "class_map.json").write_text(json.dumps({"0": "A1"}))
            fake = types.SimpleNamespace(YOLO=lambda path: types.SimpleNamespace(task="detect", names={0: "N35"}))
            with patch.object(inference, "MODEL_DIR", root), patch.object(inference, "_model", None), \
                 patch.object(inference, "_model_key", None), patch.dict(sys.modules, {"ultralytics": fake}):
                with self.assertRaisesRegex(inference.NotReady, "class mapping"):
                    inference._load()
                fake.YOLO = lambda path: types.SimpleNamespace(task="detect", names={0: "a1"})
                self.assertEqual(inference._load().names, {0: "a1"})
                self.assertIs(inference._load(), inference._load())

    def test_absent_or_unsupported_sequence(self):
        for sequence in ([], ["A1"], ["A1", "N35", "bad"]):
            out = inference._translate(sequence, "rtl", [], [])
            self.assertEqual(out["status"], "unavailable")
            self.assertFalse(out["verified"])
            self.assertIsNone(out["arabic"])


if __name__ == "__main__":
    unittest.main()
