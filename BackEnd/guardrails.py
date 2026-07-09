import re

def analyze_input_integrity(text: str) -> dict:
    """
    Validates input text for length constraints, character repetition patterns, 
    and anomalous lexical (vowel-to-consonant) distribution ratios to filter out gibberish.
    """
    stripped_text = text.strip()
    
    # 1. Volumetric gate (fail strings under 40 characters)
    if len(stripped_text) < 40:
        return {
            "status": "rejected",
            "reason": "Length below minimal threshold of 40 characters.",
            "message": "Aborting pipeline. Our system detected what appears to be a cat walking across your keyboard, or absolute gibberish. Try pasting an actual article."
        }
    
    # 2. Character spam monitor (catch strings of 6+ repeated characters)
    spam_pattern = re.compile(r'(.)\1{5,}')
    if spam_pattern.search(stripped_text):
        return {
            "status": "rejected",
            "reason": "Repeated character pattern (spam sequence) detected.",
            "message": "Aborting pipeline. Our system detected what appears to be a cat walking across your keyboard, or absolute gibberish. Try pasting an actual article."
        }
    
    # 3. Lexical Entropy check (Vowel-to-Consonant Distribution Ratio)
    letters = [char.lower() for char in stripped_text if char.isalpha()]
    if not letters:
        return {
            "status": "rejected",
            "reason": "Input text contains no alphabetic characters.",
            "message": "Aborting pipeline. Our system detected what appears to be a cat walking across your keyboard, or absolute gibberish. Try pasting an actual article."
        }
    
    vowels_set = set("aeiou")
    v_count = sum(1 for char in letters if char in vowels_set)
    c_count = len(letters) - v_count
    
    # Handle mathematical boundary
    ratio = v_count / c_count if c_count > 0 else float('inf')
    
    # Calculate density relative to punctuation and whitespace
    letter_density = len(letters) / len(stripped_text)
    
    # Natural languages consistently fall between a specific 0.15 and 4.0 ratio.
    # We also verify that at least 35% of the payload consists of readable characters.
    if ratio < 0.15 or ratio > 4.0 or letter_density < 0.35:
        return {
            "status": "rejected",
            "reason": f"Anomalous lexical distribution. Ratio: {ratio:.2f}, Density: {letter_density:.2f}",
            "message": "Aborting pipeline. Our system detected what appears to be a cat walking across your keyboard, or absolute gibberish. Try pasting an actual article."
        }
    
    return {
        "status": "passed",
        "message": "Input passed integrity checks.",
        "metrics": {
            "character_count": len(stripped_text),
            "vowel_consonant_ratio": round(ratio, 4),
            "letter_density": round(letter_density, 4)
        }
    }