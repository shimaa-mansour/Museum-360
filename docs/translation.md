# Translation module

Status: corpus-retrieval engine, used by the Hieroglyph AI page. Without a corpus it returns
`unavailable`. Translation accuracy has not been measured.

```python
from museum360.translation import TranslationEngine
TranslationEngine().translate({"sequence": ["A1", "G17", "N35"], "direction": "rtl"})
```

This returns `gardiner: "A1-G17-N35"`, null text fields, `status: "unavailable"`,
`verified: false`.

To connect data: `TranslationEngine(load_corpus("path/to/corpus.jsonl"))`.
`load_corpus` reads the training notebook's `corpus.json`. Its translations may be
English or German, so they are returned in `translation` and `english` stays null.
Formats are described in `load_corpus`; the confidence formula is at the top of `engine.py`.
Do not commit the corpus.

Tests: `python -m unittest tests.test_translation -v`
