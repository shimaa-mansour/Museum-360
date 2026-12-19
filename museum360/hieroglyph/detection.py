"""Hieroglyph detection and image processing. Input: an image. Output: signs and boxes.

    python -m museum360.hieroglyph.detection photo.jpg --weights models/hieroglyph/best.pt
"""
import argparse
import json
from os import PathLike

from .image import open_image, MAX_PIXELS
from .reading import canonical_code

import cv2
import numpy as np

ENHANCEMENTS = ("none", "clahe", "denoise", "sharpen", "clahe_denoise")


def enhance(img, method="none"):
    """img: BGR uint8 array. Geometry never changes, so boxes stay valid."""
    if method not in ENHANCEMENTS:
        raise ValueError(f"Unknown enhancement: {method}")
    if "clahe" in method:              # local contrast, on lightness only
        light, a, b = cv2.split(cv2.cvtColor(img, cv2.COLOR_BGR2LAB))
        light = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(light)
        img = cv2.cvtColor(cv2.merge((light, a, b)), cv2.COLOR_LAB2BGR)
    if "denoise" in method:            # smooths stone grain, keeps edges
        img = cv2.bilateralFilter(img, 7, 40, 7)
    if method == "sharpen":
        img = cv2.addWeighted(img, 1.6, cv2.GaussianBlur(img, (0, 0), 2), -0.6, 0)
    return img


def load_image(source):
    """Path, bytes or BGR array -> BGR array. Transparency becomes white."""
    if isinstance(source, np.ndarray):
        if (source.dtype != np.uint8 or source.ndim != 3 or source.shape[2] != 3
                or not source.size or source.shape[0] * source.shape[1] > MAX_PIXELS):
            raise ValueError("Expected a non-empty BGR uint8 image up to 20 megapixels.")
        return source
    return cv2.cvtColor(np.asarray(open_image(source)), cv2.COLOR_RGB2BGR)


def detect(source, model, conf=0.25, method="none", imgsz=960):
    """model: a loaded ultralytics YOLO, or a path to the weights."""
    if not 0 < conf <= 1:
        raise ValueError("Confidence must be between 0 and 1.")
    if isinstance(model, (str, PathLike)):
        from ultralytics import YOLO
        model = YOLO(str(model))
    img = load_image(source)
    res = model.predict(enhance(img, method), imgsz=imgsz, conf=conf, verbose=False)[0]
    detections = [{"code": canonical_code(res.names[int(b.cls)]),
                   "confidence": round(float(b.conf), 4),
                   "box": [int(round(v)) for v in b.xyxy[0].tolist()]} for b in res.boxes]
    return {"detections": detections, "image_width": img.shape[1], "image_height": img.shape[0]}


def draw(source, result):
    img = load_image(source).copy()
    for d in result["detections"]:
        x1, y1, x2, y2 = d["box"]
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 190, 255), 2)
        cv2.putText(img, f"{d['code']} {d['confidence']:.2f}", (x1, max(12, y1 - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 190, 255), 1, cv2.LINE_AA)
    return img


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Detect hieroglyphs in an image.")
    p.add_argument("image")
    p.add_argument("--weights", default="models/hieroglyph/best.pt")
    p.add_argument("--conf", type=float, default=0.25)
    p.add_argument("--enhance", choices=ENHANCEMENTS, default="none")
    p.add_argument("--draw", help="save an annotated copy here")
    a = p.parse_args()
    out = detect(a.image, a.weights, a.conf, a.enhance)
    print(json.dumps(out, indent=2))
    if a.draw:
        cv2.imwrite(a.draw, draw(a.image, out))
