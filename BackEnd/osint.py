import re

# Deterministic local registry representing verified databases for instant query handling.
MOCK_OSINT_REGISTRY = {
    "acme_acquisition": {
        "keywords": ["acme", "betatech", "acquisition", "acquire", "billion", "merger"],
        "assertions": {
            "Acme Corp is acquiring BetaTech for $5 billion": {
                "verified": True,
                "status": "VERIFIED",
                "sources": ["SEC Filings", "Bloomberg Business", "Reuters Press Release"],
                "details": "The transaction was finalized on January 15, 2026, as an all-cash merger transaction."
            },
            "BetaTech CEO to step down following acquisition": {
                "verified": False,
                "status": "UNVERIFIED",
                "sources": [],
                "details": "Corporate communications indicate CEO Sarah Jenkins remains in place under a locked 2-year retention contract."
            }
        }
    },
    "mars_mission_2029": {
        "keywords": ["mars", "spacex", "colony", "landing", "2029", "starship"],
        "assertions": {
            "SpaceX plans a manned Mars landing by 2029": {
                "verified": True,
                "status": "PARTIALLY_VERIFIED",
                "sources": ["SpaceX Public Roadmap Document", "NASA Advisory Joint Council Briefings"],
                "details": "Launch windows are projected for late 2028 with entry maneuvers planned for early 2029. Payload and safety configurations are pending approval."
            }
        }
    },
    "geneva_summit": {
        "keywords": ["geneva", "health", "treaty", "summit", "pandemic", "who"],
        "assertions": {
            "Global health summit in Geneva announces binding pandemic response treaty": {
                "verified": False,
                "status": "DISPROVED",
                "sources": ["World Health Organization Official Statement", "Geneva Press Corps Archives"],
                "details": "Delegates reached consensus only on non-binding advisory guidelines; proposal draft for a binding treaty failed to pass assembly vote."
            }
        }
    }
}

def query_osint_registry(claim: str) -> dict | None:
    """
    Queries the deterministic OSINT local database for corroborative matches.
    Employs token overlap scoring on keywords and registered assertion fields.
    """
    normalized_claim = claim.lower()
    matched_entry = None
    max_keyword_hits = 0
    
    # 1. Broad category keyword matching
    for entry_id, entry_data in MOCK_OSINT_REGISTRY.items():
        hits = sum(1 for kw in entry_data["keywords"] if kw in normalized_claim)
        if hits > max_keyword_hits and hits >= 2:
            max_keyword_hits = hits
            matched_entry = entry_data
            
    if not matched_entry:
        return None
        
    # 2. Assertive level token extraction and matching
    best_match_assertion = None
    highest_token_overlap = 0
    
    claim_tokens = set(re.findall(r'\w+', normalized_claim))
    
    for assertion_text, details in matched_entry["assertions"].items():
        assertion_tokens = set(re.findall(r'\w+', assertion_text.lower()))
        overlap = len(assertion_tokens.intersection(claim_tokens))
        
        if overlap > highest_token_overlap:
            highest_token_overlap = overlap
            best_match_assertion = {
                "assertion_text": assertion_text,
                **details
            }
            
    return best_match_assertion