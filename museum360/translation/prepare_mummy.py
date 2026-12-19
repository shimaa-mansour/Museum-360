"""Turn extracted MuMMy label files into a corpus for load_corpus.

    python -m museum360.translation.prepare_mummy <mummy_folder> <corpus.jsonl>

Only train files are written by default, so the test records stay held out.
Both transcription and transliteration field names are accepted. Do not commit the output.
"""
import json
import pathlib
import sys
import re


def prepare(folder, output, include_test=False):
    files = sorted(pathlib.Path(folder).rglob("*_labels.json"))
    if not files:
        raise FileNotFoundError(f"no *_labels.json files under {folder}")
    entries = []
    for path in files:
        parts = re.split(r"[^a-z0-9]+", path.relative_to(folder).as_posix().lower())
        if not include_test and (not {"train", "training"}.intersection(parts)
                                 or {"test", "val", "valid", "validation"}.intersection(parts)):
            continue
        for number, record in enumerate(json.loads(path.read_text(encoding="utf-8"))):
            if not record.get("gardiner"):
                continue
            entries.append({
                "id": f"{path.relative_to(folder).as_posix()}-{number}",
                "gardiner": record["gardiner"].split("-") if isinstance(record["gardiner"], str) else record["gardiner"],
                "transliteration": record.get("transliteration") or record.get("transcription"),
                "arabic": record.get("arabic"),
                "translation": record.get("translation"),
                "source": "MuMMy", "license": "CC BY-SA 4.0",
            })
    if not entries:
        raise ValueError("No usable training records. Check the split names.")
    with open(output, "x", encoding="utf-8") as out:
        for entry in entries:
            out.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return len(entries)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(prepare(sys.argv[1], sys.argv[2]), "records written")
