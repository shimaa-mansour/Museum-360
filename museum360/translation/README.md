# Translation / linguistic analysis module

Looks an ordered Gardiner sequence up in a corpus. It does not translate unseen text.

## Use
```python
from museum360.translation import TranslationEngine, load_corpus
engine = TranslationEngine(load_corpus("corpus.json"))  # corpus is not in git
engine.translate({"sequence": ["A1", "G17", "N35"], "direction": "rtl"})
```

## Prepare MuMMy
`python -m museum360.translation.prepare_mummy <mummy_folder> corpus.jsonl` (train records only).

## Arabic
`TranslationEngine(corpus, to_arabic=nllb_translator("eng_Latn"))` from `arabic.py`; use
"deu_Latn" for German. NLLB is CC BY-NC 4.0. `arabic.py` has not been run yet.

## Example (real output with no corpus loaded)
Input:
```json
{"sequence": ["A1", "G17", "N35"], "direction": "rtl"}
```
Output:
```json
{
  "gardiner": "A1-G17-N35",
  "transliteration": null,
  "translation": null,
  "english": null,
  "arabic": null,
  "method": "corpus_retrieval",
  "confidence": null,
  "verified": false,
  "status": "unavailable",
  "source": null,
  "arabic_method": null,
  "nearest": null,
  "explanation": "No corpus is loaded."
}
```

## Status values
- `exact_match`: the same sign sequence is in the corpus (retrieved, `verified` stays false).
- `uncertain`: only a similar sequence (in `nearest`), or exact matches disagree.
- `unavailable`: nothing similar enough, or no corpus.

Confidence is sign-sequence similarity, not the probability of a correct translation (see `engine.py`).
Arabic comes from the corpus, or from an optional English/German-to-Arabic function; it is machine translation.

## Not done
Not connected to the web page.

## Docs
`docs/evaluation.md`, `docs/datasets.md`; tests in `tests/test_translation.py`.
