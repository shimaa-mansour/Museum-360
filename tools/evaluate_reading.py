"""Compare geometric order and an optional pairwise ranker on labeled box layouts."""
import argparse
import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from museum360.hieroglyph.reading import reading_order, canonical_code
from museum360.translation.engine import edit_distance


def synthetic(n, seed):
    """Construct known reading order before shuffling. Artificial boxes only."""
    rng = random.Random(seed)
    for i in range(n):
        layout = "columns" if i % 2 else "rows"
        direction = "rtl" if i % 4 < 2 else "ltr"
        dets = []
        for line in range(rng.randint(1, 3)):
            for cell in range(rng.randint(2, 5)):
                count = rng.choice([1, 1, 2])
                for level in range(count):
                    x, y = (cell * 42, line * 50) if layout == "rows" else (line * 50, cell * 42)
                    w, h = 32, 32
                    if layout == "rows":
                        h //= count
                        y += level * h
                    else:
                        w //= count
                        x += level * w
                    x += rng.randint(-3, 3)
                    y += rng.randint(-3, 3)
                    if direction == "rtl":
                        x = 260 - x - w
                    dets.append({"code": "A" + str(len(dets)+1), "box": [x, y, x+w-2, y+h-2]})
        expected = [d["code"] for d in dets]
        rng.shuffle(dets)
        yield dict(layout=layout, direction=direction, detections=dets, expected=expected)


def read_cases(path):
    with open(path, encoding="utf8") as f:
        for line in f:
            if line.strip():
                case = json.loads(line)
                if not isinstance(case["expected"], list) or not case["expected"]:
                    raise ValueError("Expected an ordered nonempty list of reference codes")
                yield case


def features(a, b, case):
    ax, ay, ar, ab = a["box"]
    bx, by, br, bb = b["box"]
    dx = (bx+br-ax-ar) / max(1, ar-ax+br-bx)
    dy = (by+bb-ay-ab) / max(1, ab-ay+bb-by)
    return [dx if case["direction"] == "ltr" else -dx, dy,
            (min(ar,br)-max(ax,bx))/max(1,min(ar-ax,br-bx)),
            (min(ab,bb)-max(ay,by))/max(1,min(ab-ay,bb-by)),
            int(case["layout"] == "rows")]


def train(cases):
    from sklearn.ensemble import RandomForestClassifier
    x, y = [], []
    for case in cases:
        # Synthetic training labels are unique per case. Glyph codes are never features.
        positions = {c: i for i, c in enumerate(case["expected"])}
        for a, b in itertools.permutations(case["detections"], 2):
            x.append(features(a, b, case))
            y.append(positions[a["code"]] < positions[b["code"]])
    return RandomForestClassifier(n_estimators=24, max_depth=10, random_state=360).fit(x, y)


def predict(case, model=None):
    if model is None:
        lines = reading_order(case["detections"], case["layout"], case["direction"])
        return [item["code"] for line in lines for item in line]
    items = [d for d in case["detections"] if d["code"].lower() != "cartouche"]
    pairs = list(itertools.permutations(range(len(items)), 2))
    score = [0.] * len(items)
    if pairs:
        probs = model.predict_proba([features(items[i], items[j], case) for i,j in pairs])
        for (i, _), p in zip(pairs, probs):
            score[i] += p[1]
    return [items[i]["code"] for i in sorted(range(len(items)), key=score.__getitem__, reverse=True)]


def evaluate(cases, model=None):
    exact = edits = signs = 0
    for case in cases:
        expected = list(map(canonical_code, case["expected"]))
        predicted = list(map(canonical_code, predict(case, model)))
        exact += predicted == expected
        edits += edit_distance(expected, predicted)
        signs += len(expected)
    if not signs:
        raise ValueError("No labeled signs")
    return dict(cases=len(cases), exact_sequences=exact, sign_edits=edits,
                reference_signs=signs, sign_error_rate=round(edits/signs, 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", help="JSONL with detections, layout, direction and expected sign list")
    parser.add_argument("--compare", action="store_true", help="Also train a synthetic box ranker")
    args = parser.parse_args()
    cases = list(read_cases(args.cases) if args.cases else synthetic(120, 147))
    results = {"source": args.cases or "synthetic box layouts only", "geometry": evaluate(cases)}
    if args.compare:
        results["pairwise_forest_trained_on_300_synthetic_layouts"] = evaluate(cases, train(synthetic(300, 360)))
    print(json.dumps(results, indent=2))
