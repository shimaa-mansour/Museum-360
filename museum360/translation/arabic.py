"""Optional English/German -> Arabic with NLLB-200 (CC BY-NC 4.0, non-commercial).

It translates the modern-language translation, never hieroglyphs.
Needs transformers and torch.
"""


def nllb_translator(source="deu_Latn", name="facebook/nllb-200-distilled-600M"):
    """Return a function text -> Arabic. source: "deu_Latn" or "eng_Latn"."""
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(name, src_lang=source)
    model = AutoModelForSeq2SeqLM.from_pretrained(name).eval()

    def to_arabic(text):
        batch = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        out = model.generate(**batch, max_length=512,
                             forced_bos_token_id=tokenizer.convert_tokens_to_ids("arb_Arab"))
        return tokenizer.batch_decode(out, skip_special_tokens=True)[0]

    return to_arabic


def enrich(input_path, output_path, translator, source):
    """Create a separate JSONL export for a language-checked, single-language corpus."""
    import json
    from .engine import load_corpus
    records = load_corpus(input_path)
    if not records:
        raise ValueError("Empty corpus")
    for record in records:
        if record.get("arabic"):
            continue
        text = record.get("translation") or (record.get("english") if source == "eng_Latn" else None)
        if text:
            record["arabic"] = translator(text)
            record["arabic_method"] = "machine_translation"
            record["source_language"] = source
    with open(output_path, "x", encoding="utf-8") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", required=True, choices=["eng_Latn", "deu_Latn"],
                        help="Only use a corpus verified to contain this single source language")
    parser.add_argument("--model", default="facebook/nllb-200-distilled-600M")
    args = parser.parse_args()
    if args.output.exists() or args.output.suffix != ".jsonl":
        parser.error("Choose a new .jsonl output path")
    enrich(args.input, args.output, nllb_translator(args.source, args.model), args.source)
