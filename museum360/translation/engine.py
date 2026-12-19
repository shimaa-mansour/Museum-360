"""Corpus-retrieval baseline (standard library only).

This looks sequences up in a corpus. It does not translate unseen text.

The input sequence must already be in reading order (the reading-order
module's job); "direction" is validated but never used to reverse it.

Confidence = 1 - edit_distance(query, entry) / max(len(query), len(entry)),
counted in whole signs. It measures sign-sequence similarity only. It is NOT
the probability that a translation is correct.
"""

import json
import re

SIGN = re.compile(r"^((AA|[A-IK-Z])[0-9]+[A-Z]?|UNKNOWN)$", re.IGNORECASE)
DIRECTIONS = ("rtl", "ltr", "ttb")
TEXT_FIELDS = ("transliteration", "translation", "english", "arabic", "arabic_method")


def codes(value):
    """Upper-case sign list from a list or an "A1-G17" string."""
    if isinstance(value, str):
        value = value.split("-")
    return [c.strip().upper() for c in value if c.strip()]


def load_corpus(path):
    """Read a corpus.

    *.json: the corpus.json written by notebooks/hieroglyph_training.ipynb
    (gardiner string, transliteration, translation in English or German, Arabic
    machine translation). Anything else: JSON Lines with "id", "gardiner",
    "source" and optional "transliteration", "english", "arabic", "license".
    """
    with open(path, encoding="utf-8") as handle:
        if str(path).endswith(".json"):
            entries = [{"id": f"mummy-{n}", "gardiner": r["gardiner"],
                        "transliteration": r.get("transliteration") or r.get("transcription"),
                        "translation": r.get("translation"),
                        "arabic": r.get("arabic"),
                        "arabic_method": "machine_translation" if r.get("arabic") else None,
                        "source": "MuMMy, via the training notebook",
                        "license": "CC BY-SA 4.0 (as stated in the notebook)"}
                       for n, r in enumerate(json.load(handle))]
        else:
            entries = [json.loads(line) for line in handle if line.strip()]
    for number, entry in enumerate(entries, 1):
        if not entry.get("id") or not entry.get("source") or not entry.get("gardiner"):
            raise ValueError(f"entry {number}: id, source and gardiner are required")
    return entries


def edit_distance(a, b):
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def similarity(a, b):
    return 1 - edit_distance(a, b) / max(len(a), len(b), 1)


class TranslationEngine:
    def __init__(self, corpus=(), min_similarity=0.6, to_arabic=None):
        """to_arabic: optional callable, English or German text -> Arabic text
        (see arabic.py; its source language must match the corpus). min_similarity is a provisional value, to be tuned on
        held-out data."""
        self.corpus = list(corpus)
        self.min_similarity = min_similarity
        self.to_arabic = to_arabic

    def translate(self, request):
        sequence = request.get("sequence")
        if (not isinstance(sequence, list) or not sequence
                or not all(isinstance(s, str) and SIGN.match(s) for s in sequence)):
            raise ValueError("sequence must be a non-empty list of Gardiner codes")
        if request.get("direction") not in DIRECTIONS:
            raise ValueError(f"direction must be one of {DIRECTIONS}")

        result = {"gardiner": "-".join(sequence), "transliteration": None,
                  "translation": None, "english": None, "arabic": None, "method": "corpus_retrieval",
                  "confidence": None, "verified": False, "status": "unavailable",
                  "source": None, "arabic_method": None, "nearest": None,
                  "explanation": "No sufficiently similar corpus entry."}
        if not self.corpus:
            result["explanation"] = "No corpus is loaded."
            return result

        query = codes(sequence)
        scored = [(similarity(query, codes(e["gardiner"])), e) for e in self.corpus]
        best = max(score for score, _ in scored)
        if best < self.min_similarity:
            return result
        matches = [e for score, e in scored if score == best]
        result["confidence"] = round(best, 3)

        if best < 1 or "UNKNOWN" in query:
            # Never copy a neighbour's text into the answer fields.
            entry = matches[0]
            result["status"] = "uncertain"
            result["nearest"] = {k: entry.get(k) for k in
                                 ("id", "gardiner", "source", "license") + TEXT_FIELDS}
            result["explanation"] = ("No exact match. 'nearest' is a similar, different "
                                     "inscription, not a translation of this one.")
            return result

        readings = {tuple(e.get(k) for k in TEXT_FIELDS) for e in matches}
        result["source"] = [{"id": e["id"], "source": e["source"],
                             "license": e.get("license")} for e in matches]
        if len(readings) > 1:
            result["status"] = "uncertain"
            result["explanation"] = "Exact matches disagree; see the listed sources."
            return result

        result.update({k: matches[0].get(k) for k in TEXT_FIELDS})
        result["status"] = "exact_match"
        result["explanation"] = ("Exact sign-sequence match in the corpus. "
                                 "Retrieved, not independently translated or verified.")
        if result["arabic"]:
            result["arabic_method"] = result["arabic_method"] or "corpus"
        elif self.to_arabic and (result["english"] or result["translation"]):
            result["arabic"] = self.to_arabic(result["english"] or result["translation"])
            result["arabic_method"] = "machine_translation"
        return result
