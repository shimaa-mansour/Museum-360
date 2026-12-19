from museum360.translation.engine import TranslationEngine


def normalize_gardiner_code(code: str) -> str:
    return code.strip().lstrip("-").upper()


def normalize_sequence(sequence: list[str]) -> list[str]:
    return [normalize_gardiner_code(item) for item in sequence if str(item).strip()]


def summarize_engine_state(corpus=()) -> dict:
    engine = TranslationEngine(corpus=corpus)
    return {
        "corpus_size": len(engine.corpus),
        "min_similarity": engine.min_similarity,
    }


def evaluate_inscription_credibility(
    sequence: list[str],
    corpus=(),
    direction: str = "ltr",
) -> dict:
    cleaned_seq = normalize_sequence(sequence)
    engine = TranslationEngine(corpus=corpus)
    raw_result = engine.translate({"sequence": cleaned_seq, "direction": direction})
    status = raw_result.get("status", "unknown")

    if status == "exact_match":
        inscription_type = "known_inscription"
        credibility_score = 0.95
        confidence_level = "high"
    elif status == "uncertain":
        inscription_type = "ambiguous_known_inscription"
        credibility_score = 0.50
        confidence_level = "low"
    else:
        inscription_type = "new_or_unmatched_inscription"
        credibility_score = 0.25 if cleaned_seq else 0.0
        confidence_level = "low"

    return {
        "normalized_sequence": cleaned_seq,
        "inscription_type": inscription_type,
        "engine_status": status,
        "credibility_score": credibility_score,
        "confidence_level": confidence_level,
        "arabic_method": raw_result.get("arabic_method"),
        "explanation": raw_result.get("explanation", ""),
    }


if __name__ == "__main__":
    sample_corpus = [
        {
            "id": "mummy_sample_001",
            "source": "MuMMy",
            "gardiner": ["G1", "W11"],
            "english": "Sample offering formula",
            "arabic": "Offering formula",
            "license": "CC BY-SA 4.0",
        }
    ]
    sample_codes = [" -d37 ", "G1", "W11"]
    print("Normalized codes:", normalize_sequence(sample_codes))
    print("Engine summary:", summarize_engine_state(sample_corpus))
    print("Known check:", evaluate_inscription_credibility(["g1", "w11"], sample_corpus))
    print("New check:", evaluate_inscription_credibility(["-d37", "x1"], sample_corpus))
