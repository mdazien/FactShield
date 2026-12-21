import re
import requests

MOCK_OSINT_REGISTRY = {
    "acme_acquisition": {
        "keywords": ["acme", "betatech", "acquisition", "acquire", "billion", "merger"],
        "assertions": {
            "Acme Corp is acquiring BetaTech for $5 billion": {
                "verified": True,
                "status": "VERIFIED",
                "sources": ["SEC Filings", "Bloomberg Business", "Reuters Press Release"],
                "details": "Finalized on January 15, 2026, as an all-cash merger transaction.",
            },
            "BetaTech CEO to step down following acquisition": {
                "verified": False,
                "status": "UNVERIFIED",
                "sources": [],
                "details": "Corporate communications confirm CEO Sarah Jenkins remains under a 2-year retention contract.",
            },
        },
    },
    "mars_mission_2029": {
        "keywords": ["mars", "spacex", "colony", "landing", "2029", "starship"],
        "assertions": {
            "SpaceX plans a manned Mars landing by 2029": {
                "verified": True,
                "status": "PARTIALLY_VERIFIED",
                "sources": ["SpaceX Public Roadmap Document", "NASA Advisory Joint Council Briefings"],
                "details": "Launch windows target late 2028/early 2029; payload and safety approvals remain pending.",
            }
        },
    },
    "geneva_summit": {
        "keywords": ["geneva", "health", "treaty", "summit", "pandemic", "who"],
        "assertions": {
            "Global health summit in Geneva announces binding pandemic response treaty": {
                "verified": False,
                "status": "DISPROVED",
                "sources": ["World Health Organization Official Statement", "Geneva Press Corps Archives"],
                "details": "Delegates agreed only on non-binding guidelines; the binding treaty draft failed to pass.",
            }
        },
    },
}

WIKI_API = "https://en.wikipedia.org/w/api.php"


def _query_local_registry(claim: str) -> dict | None:
    normalized = claim.lower()
    matched_entry = max(
        (
            (sum(1 for kw in entry["keywords"] if kw in normalized), entry)
            for entry in MOCK_OSINT_REGISTRY.values()
        ),
        key=lambda item: item[0],
        default=(0, None),
    )
    if matched_entry[0] < 2 or not matched_entry[1]:
        return None

    claim_tokens = set(re.findall(r"\w+", normalized))
    best, best_overlap = None, 0
    for text, info in matched_entry[1]["assertions"].items():
        overlap = len(claim_tokens & set(re.findall(r"\w+", text.lower())))
        if overlap > best_overlap:
            best_overlap = overlap
            best = {"assertion_text": text, **info, "provider": "local_registry"}
    return best


def _query_wikipedia(claim: str, timeout: float = 4.0) -> dict | None:
    keywords = [w for w in re.findall(r"[A-Za-z0-9]{4,}", claim)][:6]
    if not keywords:
        return None

    try:
        resp = requests.get(
            WIKI_API,
            params={"action": "query", "list": "search", "srsearch": " ".join(keywords), "srlimit": 3, "format": "json"},
            headers={"User-Agent": "FactShield/1.0 (Academic OSINT Audit Project)"},
            timeout=timeout,
        )
        resp.raise_for_status()
        hits = resp.json().get("query", {}).get("search", [])
    except requests.RequestException:
        return None

    if not hits:
        return None

    claim_tokens = set(re.findall(r"[a-z0-9]{4,}", claim.lower()))
    urls, snippets, best_overlap = [], [], 0.0
    for hit in hits:
        title = hit.get("title", "")
        snippet = re.sub(r"<[^>]+>", "", hit.get("snippet", "")).strip()
        urls.append(f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}")
        if snippet:
            snippets.append(f"{title}: {snippet}")
        hit_tokens = set(re.findall(r"[a-z0-9]{4,}", f"{title} {snippet}".lower()))
        if claim_tokens:
            best_overlap = max(best_overlap, len(claim_tokens & hit_tokens) / len(claim_tokens))

    if best_overlap < 0.2:
        return None

    status = "PARTIALLY_VERIFIED" if best_overlap >= 0.45 else "UNVERIFIED"
    return {
        "verified": status == "PARTIALLY_VERIFIED",
        "status": status,
        "sources": urls,
        "details": snippets[0] if snippets else "Related Wikipedia articles found; manual review advised.",
        "provider": "wikipedia_live",
    }


def query_osint_registry(claim: str, enable_live: bool = True) -> dict | None:
    """Checks deterministic local OSINT first, then falls back to live Wikipedia search."""
    local_hit = _query_local_registry(claim)
    if local_hit:
        return local_hit
    return _query_wikipedia(claim) if enable_live else None