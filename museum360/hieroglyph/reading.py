"""Reading order and corpus lookup. No ML imports, so it is easy to test."""
from difflib import SequenceMatcher
import re

LOW_CONF = 0.50          # below this a sign is marked uncertain
STRONG, WEAK = 0.90, 0.60


def canonical_code(name):
    """Normalize the Gardiner spellings shared by detector and corpus."""
    match = re.fullmatch(r"(aa|[a-z])(\d+)([a-z]?)", name.strip(), re.I)
    if not match:
        return name.strip().lower()
    letters, number, variant = match.groups()
    return letters.capitalize() + str(int(number)) + variant.upper()


def is_gardiner(code):
    return bool(re.fullmatch(r"(?:Aa|[A-Z])[1-9]\d*[A-Z]?", canonical_code(code)))


def _span(d, axis):
    return d["box"][axis], d["box"][axis + 2]


def _groups(items, axis):
    """Group boxes that overlap along one axis (0 = x, 1 = y) by over 40%."""
    groups = []
    # Connected components also handle anchors encountered after two disjoint groups.
    for d in sorted(items, key=lambda d: _span(d, axis)):

        lo, hi = _span(d, axis)
        members = [d]
        for group in groups[:]:
            left, right, others = group
            if min(hi, right) - max(lo, left) > 0.4 * min(hi - lo, right - left):
                groups.remove(group)
                lo, hi = min(lo, left), max(hi, right)
                members.extend(others)
        groups.append([lo, hi, members])
    groups.sort(key=lambda g: g[0] + g[1])
    return [g[2] for g in groups]


def reading_order(dets, layout="rows", direction="rtl"):
    """Lines of signs. rows: top to bottom; columns: in the chosen direction.
    Stacked signs (a quadrat) are read top to bottom. A heuristic, not a proof."""
    if layout not in ("rows", "columns") or direction not in ("rtl", "ltr"):
        raise ValueError("Choose rows or columns, and rtl or ltr.")
    rtl = direction == "rtl"
    signs = [d for d in dets if d["code"].lower() != "cartouche"]
    out = []
    if layout == "columns":
        lines = _groups(signs, 0)
        if rtl:
            lines.reverse()
        for line in lines:
            ordered = []
            for row in _groups(line, 1):
                ordered += sorted(row, key=lambda d: d["box"][0], reverse=rtl)
            out.append(ordered)
    else:
        for line in _groups(signs, 1):
            stacks = _groups(line, 0)
            if rtl:
                stacks.reverse()
            out.append([d for s in stacks for d in sorted(s, key=lambda d: d["box"][1])])
    return out


def codes_of(text):
    return [canonical_code(c) for c in text.split("-") if c.strip()]


def lookup(codes, corpus):
    """Closest corpus sentence, or None. Never generates text."""
    codes = [canonical_code(c) for c in codes]
    if len(codes) < 3 or not corpus:
        return None
    candidates = [(SequenceMatcher(None, codes, codes_of(r["gardiner"]), autojunk=False)
                   .ratio(), r) for r in corpus]
    score, rec = max(candidates, key=lambda p: p[0])
    if score < WEAK:
        return None
    # Equal-scoring records may disagree; never present the result as unambiguous.
    tied = [r for similarity, r in candidates if similarity == score]
    ambiguous = any(any(r.get(k) != rec.get(k) for k in
                        ("gardiner", "transcription", "translation", "arabic")) for r in tied)
    return {**rec, "similarity": round(score, 3),
            "certain": score >= STRONG and not ambiguous and all(is_gardiner(c) for c in codes),
            "ambiguous": ambiguous, "method": "corpus_lookup"}


def choose_order(detections, layout, direction, corpus):
    """Only suggest direction when one distinct candidate has exact corpus support."""
    if direction != "auto":
        return reading_order(detections, layout, direction), direction, {}
    candidates = {d: reading_order(detections, layout, d) for d in ("rtl", "ltr")}
    sequences = {d: [item["code"] for line in lines for item in line]
                 for d, lines in candidates.items()}
    known = {tuple(record["gardiner"]) for record in corpus}
    supported = [d for d, seq in sequences.items() if len(seq) >= 3 and tuple(seq) in known]
    selected = supported[0] if len(supported) == 1 else None
    return candidates[selected or "rtl"], selected, sequences
