"""Separate, non-overlapping reference phrases. Never synthesize a sentence."""
from ..translation.engine import TranslationEngine, codes

# Contextual glosses inferred from repeated MuMMy training examples (CC BY-SA 4.0).
# Only show a gloss when both supporting examples exist in the installed corpus.
GLOSSES = {
    ("G39", "I9"): ("His son", "ابنه", (64, 65)),
    ("P6", "S29", "N35"): ("She stands for …", "إنها تمثّل …", (30, 58)),
    ("I10", "S43"): ("Words to be spoken", "كلمات تُتلى", (72, 74)),
}


def fragments(sequence, corpus, order=()):
    if not corpus or len(sequence) < 3:
        return []
    keys = codes(sequence)
    allowed = [not d["uncertain"] for d in order] if order else [True] * len(keys)
    index = {}
    support = {}
    for row in corpus:
        key = tuple(codes(row["gardiner"]))
        if 3 <= len(key) < len(keys):
            index.setdefault(key, []).append(row)
        if row.get("source") == "MuMMy, via the training notebook":
            support[row["id"]] = key
    glosses = {key: value for key, value in GLOSSES.items()
               if all(support.get(f"mummy-{n}", ())[:len(key)] == key for n in value[2])}
    lengths = sorted({len(key) for key in (*index, *glosses)}, reverse=True)
    result = []
    start = 0
    while start < len(keys):
        for length in lengths:
            end = start + length
            if end > len(keys) or not all(allowed[start:end]):
                continue
            key = tuple(keys[start:end])
            if key in index:
                match = TranslationEngine(index[key]).translate(
                    {"sequence": list(key), "direction": "ltr"})
                text = match.get("english") or match.get("translation")
                if match["status"] != "exact_match" or not text:
                    continue
                arabic = match.get("arabic")
                source = ", ".join(r["id"] for r in index[key])
            elif key in glosses:
                text, arabic, ids = glosses[key]
                source = "MuMMy gloss " + ", ".join(map(str, ids))
            else:
                continue
            result.append(dict(start=start + 1, end=end, codes="-".join(sequence[start:end]),
                               text=text, arabic=arabic, source=source))
            start = end
            break
        else:
            start += 1
    return result
