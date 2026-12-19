# Detection (experimental)

Owner: Menna.

## Setup

| Item | Value |
|---|---|
| Model | YOLO11s (transfer learning) |
| Dataset | Thoth-Sphinx (Gardiner-coded hieroglyph photos) |
| Training | Google Colab GPU, synthetic mosaics included in training |
| Split | separate train, validation and held-out real test photos |

## What was evaluated
- Detection on held-out real photos, per class.
- Most confused, visually similar signs.
- Confidence threshold chosen on the validation set.
- Effect of preprocessing (CLAHE, denoise, sharpen) and of simulated damage.

## Limitations
- The detector misses many signs and confuses visually similar ones.
- Rare classes have very few examples, so their results are not reliable.
- Damage tests use simulated degradation, not real erosion.
- Synthetic mosaics may contain crops from test photos.
- No tiling for very large inscriptions.

## Model files are not in the repository
`best.pt`, `class_map.json`, `corpus.json` and `metrics.json` stay local in `models/hieroglyph/`
(ignored by git) because of dataset licences (Thoth-Sphinx CC BY-NC 4.0) and size.
