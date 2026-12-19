# Reading and translation integration

This release combines GitHub main 75cda41 (including Shimaa's PR #2) and local audit 96940de.
The older audit and training handoffs describe earlier revisions. This update supersedes
their branch status, test counts and missing-training observations.

## Run from the extracted project root

    python main.py --data-file data/demo.json

The museum, JSON import and manual lookup use standard Python 3.10+.
Open Hieroglyph AI and try these options.

1. Try sample boxes (or Choose image → docs/demo/QA-boxes.json) → Rows → Right to left → Order imported boxes.
   Expected synthetic order A1 – N35 – X1. For actual results replace this with the detector's
   example_output.json from Colab 4d. The display shows coordinates without the original photo.
   This path does not load YOLO or verify the submitted confidence scores.
2. Choose Compare RTL / LTR to see both orders. One unique exact sequence match in the
   corpus can suggest direction. Otherwise the RTL table is a preview and no translation
   is returned until a direction is chosen. This cannot infer visual sign orientation.
   Layout is manually selected. Low-confidence detections still suppress exact answer text.
3. Enter 3–128 ordered Gardiner codes in Gardiner lookup. This independent text query
   bypasses detection and its confidence checks. The corpus must be installed to retrieve text.
4. To detect from photos install requirements-ai.txt and put trusted matching best.pt
   and class_map.json into models/hieroglyph/. Optional metrics.json contains evaluation metadata.

## Corpus preparation

In Colab, use the updated step 5 and the following export cell together.
The loader accepts transcription or transliteration and reports missing fields.
Records with empty Gardiner strings are skipped. Only training records enter the export.
The original dataset stays unchanged.


    python -m museum360.translation.prepare_mummy PATH_TO_EXTRACTED_MUMMY models/hieroglyph/corpus.jsonl

Use the dataset root containing files or subfolders explicitly marked train/training.
Check split names before use. Unmarked files and test/validation paths are excluded by default.
Use a fresh output name. Never commit the dataset. This loader accepts transcription or
transliteration and preserves supplied Arabic. corpus.jsonl takes precedence over corpus.json.
The legacy JSON export may mix train and test. Keep held-out records separate when evaluating.
No corpus is included. A nearest record is evidence from a different inscription.
An exact corpus match still requires expert review.

For a verified single-language source only, generate an Arabic export offline after installing
torch, transformers and sentencepiece. Initial model retrieval requires internet unless a local
NLLB model directory is passed with --model. Do not apply one language setting to a mixed file.

    python -m museum360.translation.arabic train-en.jsonl models/hieroglyph/corpus.jsonl --source eng_Latn

For German use deu_Latn. Use new output paths. This tool translates modern text, and preserves
existing Arabic. The export wiring was exercised with a test callback. Real NLLB was not run.

## Evaluation

    python -m unittest discover -s tests -v
    python -m pip install -r requirements-test.txt
    python -m playwright install chromium
    python tools/web_smoke_test.py shots
    python -m pip install -r requirements-reading-experiment.txt
    python tools/evaluate_reading.py --compare

Unit and integration tests passed, plus Chromium navigation and 20 reversible museum actions.
Browser QA includes manual lookup, JSON import, direction comparison, mock detection, Arabic RTL.
See docs/qa/unit-and-api.log and browser.log. Older desktop and clean
environment logs are historical. reading-clean.log predates this visual update.

The optional random forest ranks pairs of boxes using geometry and supplied layout/direction.
It was trained and compared on generated layouts only, so it says nothing about real photos.
Production keeps the geometric method. This experiment
assumes detections are already available. It does not train an image-to-text network.
To score real annotations use python tools/evaluate_reading.py --cases labeled.jsonl --compare.
Supply one JSON object per line with detections (same box schema as QA-boxes.json), layout
(rows/columns), direction (rtl/ltr) and expected (expert-ordered array of sign strings).
Use preassigned directions. Never choose the direction using the reference during scoring.

Real model files, real corpus, labeled test sequences and results of the enhancement study remain external.
