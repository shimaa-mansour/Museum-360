import json
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO


class ColabImportTests(unittest.TestCase):
    def test_missing_gardiner_and_alias(self):
        notebook = Path(__file__).resolve().parents[1] / "notebooks/hieroglyph_training.ipynb"
        source = json.loads(notebook.read_text(encoding="utf8"))["cells"][19]["source"]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            folder = Path(tmp) / "MuMMy/clauses/labels"
            folder.mkdir(parents=True)
            valid = dict(file_name="102_0.png", gardiner="M17-D37-N35-U36-Z1-I9-W25-X1-N35-M17-V4-F51B-G17-M13B-X1-Z2D",
                         transliteration="jw ḏi̯.n ḥm =f jni̯.tw n =j jwꜣ m wꜣḏ.t",
                         translation="His Majesty caused that a raw ox be brought to me.")
            rows = [valid, dict(valid, file_name="94_5.png", gardiner=""), dict(valid, gardiner="  ")]
            (folder/"test_labels.json").write_text(json.dumps(rows))
            (folder/"train_labels.json").write_text(json.dumps([dict(valid, transcription="original")]))
            scope = {"OUT":Path(tmp)}
            exec(source[source.index("# Colab step 5"):].replace("/content/mummy", Path(tmp).as_posix()), scope)
            self.assertEqual([r["split"] for r in scope["records"]], ["test", "train"])
            self.assertEqual(scope["records"][0]["transcription"], valid["transliteration"])
            self.assertEqual(scope["records"][1]["transcription"], "original")
            self.assertEqual(len(scope["skipped"]), 2)
            self.assertEqual(scope["skipped"][0]["missing"], ["gardiner"])
            self.assertTrue((Path(tmp)/"mummy_skipped.json").is_file())
