"""Evaluate exact retrieval without adding held-out labels to the corpus."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unicodedata
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from museum360.hieroglyph import inference as ai
from museum360.translation.engine import SIGN, TranslationEngine


def norm(text):
    return ' '.join(unicodedata.normalize('NFC', text or '').casefold().split())


def evaluate(archive):
    corpus, warning = ai._corpus()
    if not corpus:
        raise ValueError(warning)
    engine = TranslationEngine(corpus)
    index = {tuple(row['gardiner']) for row in corpus}
    references = {norm(row.get('translation')) for row in corpus}
    report = {}
    for kind in ('clauses', 'paragraphs'):
        rows = json.loads(archive.read(f'MuMMy/{kind}/labels/test_labels.json'))
        stats = dict(total=len(rows), skipped=0, usable=0, accepted_input=0,
                     exact_codes=0, returned=0, correct_text=0, text_in_corpus=0)
        for row in rows:
            if not all(s.strip() for s in row['gardiner'].split('-')) or not all((v or '').strip() for v in (row.get('file_name'), row.get('gardiner'),
                  row.get('transcription') or row.get('transliteration'), row.get('translation'))):
                stats['skipped'] += 1
                continue
            stats['usable'] += 1
            seq = ai.codes_of(row['gardiner'])
            ref = norm(row['translation'])
            stats['text_in_corpus'] += int(ref in references)
            stats['exact_codes'] += int(tuple(seq) in index)
            if not (3 <= len(seq) <= 128 and all(ai.is_gardiner(s) and SIGN.fullmatch(s) for s in seq)):
                continue
            stats['accepted_input'] += 1
            answer = engine.translate(dict(sequence=seq, direction='ltr'))
            if answer['status'] == 'exact_match':
                stats['returned'] += 1
                stats['correct_text'] += int(norm(answer['translation']) == ref)
        report[kind] = stats
    total = dict(Counter(report['clauses']) + Counter(report['paragraphs']))
    total = {k:total.get(k,0) for k in report['clauses']}
    return dict(corpus=len(corpus), unique_sequences=len(index), warning=warning,
                **report, combined=total, exact_coverage=total['returned']/total['usable'],
                precision_on_returns=total['correct_text']/total['returned'] if total['returned'] else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    with ZipFile(parser.parse_args().archive) as archive:
        print(json.dumps(evaluate(archive), indent=2))
