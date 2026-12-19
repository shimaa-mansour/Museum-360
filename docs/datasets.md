# Linguistic datasets

Checked on 2026-12-16 from the pages listed. No data from the two new candidates has
been downloaded or inspected yet.

| Dataset | Size | Signs given as | Translation | Licence |
|---|---|---|---|---|
| MuMMy (in use) | 210 train / 882 test as loaded | Gardiner codes | see evaluation.md | CC BY-SA 4.0 (LICENSE file) |
| bbaw_egyptian | 100,736 rows, no split | Gardiner codes with editorial marks | mostly German, some English | CC BY-SA 4.0 (dataset card) |
| TLA Earlier Egyptian v18 premium | 12.8k rows | mostly Unicode, some `<g>` tags | German | CC BY-SA 4.0 (dataset card) |

- https://huggingface.co/datasets/bbaw_egyptian
- https://huggingface.co/datasets/thesaurus-linguae-aegyptiae/tla-Earlier_Egyptian_original-v18-premium

## Recommendation
Try bbaw_egyptian first: it is the largest and already uses Gardiner codes.

## Limitations to handle
- Editorial marks in the sign field (e.g. `-D37`, `G1&W11`, `[? ... ?]`) need cleaning.
- German translations: Arabic would come from NLLB (German to Arabic), labelled as
  machine translation. NLLB is CC BY-NC 4.0 (non-commercial).
- No official split. Formulaic texts repeat, so remove duplicate sign sequences and
  duplicate translations across train and test. A preprint reports 32% of test targets
  also present in train in one benchmark: https://arxiv.org/html/2605.07453
- TLA and bbaw both derive from the Thesaurus Linguae Aegyptiae, so do not use one to
  test a model or corpus built from the other.
- MuMMy overlap with these two has not been checked.
- Share-alike: redistributed derived data must keep CC BY-SA; give attribution.
