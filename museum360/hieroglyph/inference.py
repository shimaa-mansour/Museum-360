"""Local inference orchestrator; training and Arabic corpus creation are offline."""
import base64
import io
import importlib.util
import json
import threading
from pathlib import Path

from .image import open_image
from .fragments import fragments
from .arabic_display import display_text
from .reading import LOW_CONF, canonical_code, codes_of, is_gardiner, choose_order
from ..translation import TranslationEngine, load_corpus
from ..translation.engine import SIGN

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models" / "hieroglyph"
ENHANCEMENTS = ("none", "clahe", "denoise", "sharpen", "clahe_denoise")
_lock = threading.Lock()
_model = None
_model_key = None


class NotReady(Exception):
    """An external AI dependency is not installed or cannot be loaded."""


def _path(name):
    return Path(MODEL_DIR) / name


def _reject_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def _json(name):
    with _path(name).open(encoding="utf-8") as f:
        return json.load(f, parse_constant=_reject_constant)


def normalize_map(raw):
    if isinstance(raw, list):
        raw = dict(enumerate(raw))
    elif isinstance(raw, dict):
        count = len(raw)
        if all(str(k).isdigit() for k in raw):
            raw = {int(k): v for k, v in raw.items()}
        else:
            raw = {int(v): k for k, v in raw.items()}
        if len(raw) != count:
            raise ValueError("Class map contains duplicate IDs")
    else:
        raise ValueError("Invalid class map")
    if not raw or sorted(raw) != list(range(len(raw))):
        raise ValueError("Class map IDs must be contiguous from zero")
    if not all(isinstance(v, str) for v in raw.values()):
        raise ValueError("Class names must be text")
    names = {k: canonical_code(v) for k, v in raw.items()}
    if len(set(names.values())) != len(names) or not all(
            is_gardiner(v) or v in ("cartouche", "unknown") for v in names.values()):
        raise ValueError("Class map contains duplicate or unsupported sign names")
    return names


def _corpus():
    """Read the translation team's corpus contract, excluding unsupported records."""
    path = _path("corpus.jsonl") if _path("corpus.jsonl").is_file() else _path("corpus.json")
    if not path.is_file():
        return [], "corpus.jsonl / corpus.json missing; translation retrieval unavailable."
    try:
        raw = load_corpus(path)
        valid = []
        for record in raw:
            value = record["gardiner"]
            if isinstance(value, str):
                codes = codes_of(value)
            elif isinstance(value, list) and all(isinstance(v, str) for v in value):
                codes = [canonical_code(v) for v in value]
            else:
                continue
            if not codes or not all(is_gardiner(c) and SIGN.fullmatch(c) for c in codes):
                continue
            if not any(isinstance(record.get(k), str) and record[k].strip()
                       for k in ("translation", "english", "transliteration")):
                continue
            if any(record.get(k) is not None and not isinstance(record[k], str)
                   for k in ("translation", "english", "transliteration", "arabic_method")):
                continue
            if record.get("arabic") is not None and not isinstance(record["arabic"], str):
                continue
            valid.append(display_text({**record, "gardiner": codes}))
        warning = f"{len(raw) - len(valid)} unsupported corpus entries ignored." if len(valid) < len(raw) else ""
        if not valid:
            warning = "No compatible corpus records; translation retrieval unavailable."
        return valid, warning
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return [], f"{path.name} is invalid; translation retrieval unavailable."


def _translate(sequence, direction, order, corpus):
    """Adapt detector output to team engine; withhold text on low-confidence exact matches."""
    if len(sequence) < 3:
        return {"gardiner": "-".join(sequence), "transliteration": None, "translation": None,
                "english": None, "arabic": None, "method": "corpus_retrieval", "confidence": None,
                "verified": False, "status": "unavailable", "source": None, "arabic_method": None,
                "nearest": None, "explanation": "At least three ordered signs are needed for this demo's retrieval."}
    query = [c if SIGN.fullmatch(c) else "UNKNOWN" for c in sequence]
    result = TranslationEngine(corpus).translate({"sequence": query, "direction": direction})
    result["gardiner"] = "-".join(sequence)
    if result["status"] == "exact_match" and any(d["uncertain"] for d in order):
        # The engine matched the predicted codes but the image reading is unreliable.
        for key in ("transliteration", "translation", "english", "arabic", "arabic_method"):
            result[key] = None
        result["status"] = "uncertain"
        result["explanation"] = "Exact sequence match, but one or more detected signs are low-confidence. Text withheld."
    if result["status"] != "exact_match" and direction:
        result["fragments"] = fragments(sequence, corpus, order)
    return result


def status():
    missing = [name for name in ("best.pt", "class_map.json") if not _path(name).is_file()]
    dependencies = [name for name in ("ultralytics", "PIL", "cv2", "numpy")
                    if importlib.util.find_spec(name) is None]
    errors = []
    if missing:
        errors.append("Missing model files: " + ", ".join(missing))
    if dependencies:
        errors.append("AI dependencies missing: " + ", ".join(dependencies))
    if "class_map.json" not in missing:
        try:
            normalize_map(_json("class_map.json"))
        except (OSError, ValueError, TypeError, AttributeError):
            errors.append("class_map.json is invalid or uses unsupported labels.")
    corpus, corpus_warning = _corpus()
    warnings = [corpus_warning] if corpus_warning else []
    metrics = None
    if _path("metrics.json").is_file():
        try:
            metrics = _json("metrics.json")
            if not isinstance(metrics, dict):
                raise ValueError()
        except (OSError, ValueError):
            metrics = None
            warnings.append("metrics.json is invalid; evaluation unavailable.")
    return {"ready": not errors, "model_loaded": _model is not None,
            "errors": errors, "warnings": warnings, "metrics": metrics,
            "corpus": len(corpus), "arabic_records": sum(bool(r.get("arabic")) for r in corpus)}


def _load():
    global _model, _model_key
    path, map_path = _path("best.pt"), _path("class_map.json")
    if not path.is_file() or not map_path.is_file():
        raise NotReady("Copy the trained best.pt and matching class_map.json to models/hieroglyph/.")
    try:
        expected = normalize_map(_json("class_map.json"))
        key = (path.resolve(), path.stat().st_mtime_ns, map_path.stat().st_mtime_ns)
        if _model is None or key != _model_key:
            from ultralytics import YOLO
            candidate = YOLO(str(path))
            if candidate.task != "detect" or normalize_map(candidate.names) != expected:
                raise ValueError("Weights and class mapping do not describe the same detection model.")
            _model, _model_key = candidate, key
    except ImportError as exc:
        raise NotReady("Install AI packages: python -m pip install -r requirements-ai.txt") from exc
    except Exception as exc:
        raise NotReady("Cannot load trusted detection weights/class map: " + str(exc)) from exc
    return _model


def analyze(data, layout="rows", direction="rtl", enhancement="none"):
    if layout not in ("rows", "columns") or direction not in ("rtl", "ltr", "auto"):
        raise ValueError("Choose rows or columns, and rtl, ltr or auto.")
    if enhancement not in ENHANCEMENTS:
        raise ValueError("Unknown image enhancement.")
    try:
        import numpy as np
        from .detection import detect
        img = open_image(data)
    except ImportError as exc:
        raise NotReady("Install AI packages: python -m pip install -r requirements-ai.txt") from exc
    # Detection and CLI use the same BGR image and enhancement implementation.
    with _lock:
        out = detect(np.asarray(img)[:, :, ::-1].copy(), _load(), conf=0.25, method=enhancement)
    preview = img.copy()
    preview.thumbnail((1200, 1200))
    buffer = io.BytesIO()
    preview.save(buffer, "JPEG", quality=85)
    preview_data = "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    result = read_boxes(out, layout, direction)
    result.update(preview=preview_data, enhancement=enhancement, detection_threshold=0.25, input="image")
    return result


def import_boxes(body):
    """Accept a detector JSON export without loading or deserializing weights."""
    out = body.get("result")
    if not isinstance(out, dict):
        raise ValueError("Choose the detector JSON export.")
    w, h = out.get("image_width"), out.get("image_height")
    if not all(type(v) is int and 0 < v <= 100000 for v in (w, h)):
        raise ValueError("Invalid image dimensions.")
    raw = out.get("detections")
    if not isinstance(raw, list) or len(raw) > 300:
        raise ValueError("Expected up to 300 detections.")
    detections = []
    for row in raw:
        if not isinstance(row, dict) or not isinstance(row.get("code"), str) or len(row["code"]) > 32:
            raise ValueError("Invalid detection code.")
        code = canonical_code(row["code"])
        if not is_gardiner(code) and code not in ("unknown", "cartouche"):
            raise ValueError("Unsupported sign label.")
        box, conf = row.get("box"), row.get("confidence")
        if (not isinstance(box, list) or len(box) != 4
                or not all(type(v) in (float, int) for v in [*box, conf])
                or not 0 <= conf <= 1 or not 0 <= box[0] < box[2] <= w
                or not 0 <= box[1] < box[3] <= h):
            raise ValueError("Check box coordinates and confidence.")
        detections.append(dict(code=code, confidence=conf, box=box))
    return read_boxes(dict(image_width=w, image_height=h, detections=detections),
                      body.get("layout", "rows"), body.get("direction", "rtl"))


def read_boxes(out, layout, direction):
    dets = []
    for i, d in enumerate(out["detections"]):
        dets.append({**d, "id": i, "uncertain": d["confidence"] < LOW_CONF or
                     (not is_gardiner(d["code"]) and d["code"] != "cartouche")})
    corpus, warning = _corpus()
    lines, selected, candidates = choose_order(dets, layout, direction, corpus)
    order = [d for line in lines for d in line]
    sequence = [d["code"] for d in order]
    translation = _translate(sequence, selected or "rtl", order, corpus if selected else [])
    if not selected:
        translation["explanation"] = "Direction unresolved. RTL preview only. Select a direction to retrieve text."
    translation["direction"] = selected
    # Backward-compatible response field: never supply a nearest match as translation.
    match = None
    if translation["status"] == "exact_match":
        match = {"gardiner": translation["gardiner"], "transcription": translation["transliteration"],
                 "translation": translation["translation"], "arabic": translation["arabic"],
                 "similarity": translation["confidence"], "certain": False,
                 "method": "corpus_retrieval", "verified": False}
    return {"input": "import", "width": out["image_width"], "height": out["image_height"], "detections": dets,
            "lines": [[d["id"] for d in line] for line in lines], "sequence": sequence,
            "translation": translation, "match": match, "corpus_available": bool(corpus), "warning": warning,
            "layout": layout, "direction": selected, "alternatives": candidates}


def manual_lookup(text):
    """Already ordered codes from a human reader. No image or model required."""
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError("Enter up to 128 Gardiner codes.")
    tokens = text.strip().replace("-", " ").split()
    if not 3 <= len(tokens) <= 128:
        raise ValueError("Enter 3–128 Gardiner codes separated by spaces or hyphens.")
    seq = [canonical_code(c) for c in tokens]
    if not all(is_gardiner(c) and SIGN.fullmatch(c) for c in seq):
        raise ValueError("Invalid Gardiner code. Example format: A1-G17-N35.")
    corpus, warning = _corpus()
    return {"sequence": seq, "translation": _translate(seq, "ltr", [], corpus),
            "warning": warning, "input": "manual"}
