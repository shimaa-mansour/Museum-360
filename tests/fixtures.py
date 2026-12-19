"""Synthetic UI/contract fixture. NOT trained inference or an Egyptology example."""
import io
import json
from pathlib import Path


class FixtureModel:
    """Return fixed boxes on a synthetic image to exercise real pipeline wiring."""
    names = {0: "a1", 1: "n35", 2: "x1", 3: "cartouche"}
    task = "detect"

    def predict(self, img, **kwargs):
        import numpy as np
        class Box:
            def __init__(self, cls, box, confidence):
                self.cls = cls
                self.xyxy = np.array([box])
                self.conf = confidence
        return [type("FixtureResult", (), {
            "names": self.names,
            "boxes": [Box(0, [100, 15, 120, 45], 0.92),
                      Box(1, [60, 15, 80, 45], 0.88),
                      Box(2, [20, 15, 40, 45], 0.82),
                      Box(3, [5, 5, 140, 60], 0.91)]
        })()]


def sample_image():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (150, 70), "#f6e5bc")
    draw = ImageDraw.Draw(img)
    for x in (20, 60, 100):
        draw.rectangle((x, 15, x + 20, 45), outline="#5b391f", width=2)
    draw.text((5, 55), "QA FIXTURE", fill="black")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def fixture_corpus(directory):
    p = Path(directory) / "corpus.json"
    record = {"gardiner": "A1-N35-X1", "transcription": "QA-only transcription",
              "translation": "Synthetic test text, not an ancient translation.",
              "arabic": "نص تجريبي لاختبار العرض فقط"}
    p.write_text(json.dumps([record], ensure_ascii=False), encoding="utf-8")
    return record
