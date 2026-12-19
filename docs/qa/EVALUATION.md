# What the translation test checks

Run `python tools/evaluate_retrieval.py PATH_TO_MuMMy.zip` with the original MuMMy archive linked in the Colab notebook.
Keep the training corpus installed and do not index the test labels.

The controlled test bypasses detection: expert Gardiner sequences are supplied in reference order and the
returned text is compared with the original after normalization. The engine only returns answer text for
an exact code match; a suggested neighbour is not an answer.

**Result:** test inscriptions do not appear in the training corpus, so retrieval does not translate them.
The engine reports such cases as unavailable or uncertain instead of inventing a translation.

## Arabic spot check
An AI-assisted qualitative comparison of sample source/Arabic pairs found machine-translation errors
(mistranslated names, reversed meanings, dropped clauses). Arabic text is machine output and is not verified.
Display edits are in `museum360/hieroglyph/arabic_display.py` and labeled separately.

## Demonstration
The 15 library inscriptions are rendered with AI-generated textures and reuse known training keys; they
are not archaeological photographs. Reference lookup works for all of them, and two curated layouts
(*Life and power*, *Amenemhat*) return the exact answer through real detection. This is not a benchmark.
