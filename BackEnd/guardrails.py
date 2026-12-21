import re

REJECTION_MSG = (
    "Aborting pipeline. Input looks like keyboard mashing, spam, or gibberish. "
    "Try pasting a real news snippet or article."
)


def _reject(reason: str) -> dict:
    return {"status": "rejected", "reason": reason, "message": REJECTION_MSG}


def analyze_input_integrity(text: str) -> dict:
    """Pre-LLM gate checking length, spam repetition, and lexical entropy."""
    cleaned = text.strip()
    if len(cleaned) < 40:
        return _reject("Length below minimal threshold of 40 characters.")

    if re.search(r"(.)\1{5,}", cleaned):
        return _reject("Repeated character pattern (spam sequence) detected.")

    letters = [c.lower() for c in cleaned if c.isalpha()]
    if not letters:
        return _reject("Input text contains no alphabetic characters.")

    vowels = sum(1 for c in letters if c in "aeiou")
    consonants = len(letters) - vowels
    ratio = vowels / consonants if consonants > 0 else float("inf")
    density = len(letters) / len(cleaned)

    if ratio < 0.15 or ratio > 4.0 or density < 0.35:
        return _reject(f"Anomalous lexical distribution (ratio={ratio:.2f}, density={density:.2f}).")

    return {
        "status": "passed",
        "message": "Input passed integrity checks.",
        "metrics": {
            "character_count": len(cleaned),
            "vowel_consonant_ratio": round(ratio, 4),
            "letter_density": round(density, 4),
        },
    }