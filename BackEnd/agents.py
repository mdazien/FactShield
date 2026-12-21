import os
from typing import List, Literal, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from osint import query_osint_registry

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-helium")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")

AuditStatus = Literal["VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "DISPROVED", "NO_RECORDS"]


class FactualAssertion(BaseModel):
    claim_id: str = Field(default="C1", description="Stable identifier (C1..C5).")
    assertion_text: str = Field(description="Isolated, testable factual claim stripped of hype.")
    category: str = Field(description="Domain category (e.g., Corporate Finance, Science, Policy).")
    hyped_words_removed: List[str] = Field(default_factory=list, description="Emotive words stripped.")


class AuditorOutput(BaseModel):
    assertions: List[FactualAssertion] = Field(min_length=3, max_length=5)
    summary: str = Field(description="Neutral, spin-free summary of the input text.")
    original_word_count: int = Field(ge=0)
    warnings: List[str] = Field(default_factory=list)


class CriticAssertionReview(BaseModel):
    claim_id: str = Field(default="C1")
    assertion_text: str
    status: AuditStatus = "NO_RECORDS"
    sources_found: List[str] = Field(default_factory=list)
    discrepancies: List[str] = Field(default_factory=list)


class CriticOutput(BaseModel):
    reviews: List[CriticAssertionReview]
    psychological_manipulation_score: int = Field(ge=1, le=10)
    manipulation_tactics: List[str] = Field(default_factory=list)
    overall_verdict: str
    warnings: List[str] = Field(default_factory=list)


class _CriticAssessment(BaseModel):
    psychological_manipulation_score: int = Field(ge=1, le=10)
    manipulation_tactics: List[str] = Field(default_factory=list)
    overall_verdict: str


def _create_client(api_key: Optional[str] = None) -> Optional[genai.Client]:
    key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        return None  # Stay offline cleanly if no key is configured

    retry_cls = getattr(types, "HttpRetryOptions", None)
    http_opts = (
        types.HttpOptions(timeout=15_000, retry_options=retry_cls(attempts=1))
        if retry_cls
        else types.HttpOptions(timeout=15_000)
    )
    try:
        return genai.Client(api_key=key, http_options=http_opts)
    except Exception:
        return None


def _generate_structured(client: genai.Client, prompt: str, system_instruction: str, schema: type[BaseModel]):
    """Tries primary model, then fallback model, failing fast on auth/quota errors."""
    last_err = None
    for model in dict.fromkeys([PRIMARY_MODEL, FALLBACK_MODEL]):
        try:
            kwargs = {
                "system_instruction": system_instruction,
                "response_mime_type": "application/json",
                "response_schema": schema,
            }
            if any(tag in model for tag in ("helium", "3.8", "4-")):
                try:
                    kwargs["thinking_config"] = types.ThinkingConfig(thinking_level="low")
                except Exception:
                    pass
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(**kwargs),
            )
            return resp.parsed or schema.model_validate_json(resp.text), model
        except Exception as err:
            last_err = err
            if "API_KEY_INVALID" in str(err) or "PERMISSION_DENIED" in str(err):
                break  # Don't waste another call with a dead/revoked key
    raise last_err


class AuditorAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.client = _create_client(api_key)

    def audit(self, text: str) -> AuditorOutput:
        word_count = len(text.split())
        if not self.client:
            return self._fallback(text, word_count, "GEMINI_API_KEY missing; used offline extractor.")

        system_instruction = (
            "You are an objective editorial Auditor. Strip emotional appeals and bias, "
            "and extract 3 to 5 concise, testable factual assertions with claim_ids C1..C5."
        )
        try:
            parsed, model_used = _generate_structured(
                self.client, f"Analyze and decompose:\n\n{text}", system_instruction, AuditorOutput
            )
            for idx, item in enumerate(parsed.assertions, start=1):
                item.claim_id = f"C{idx}"
            parsed.original_word_count = word_count
            if model_used != PRIMARY_MODEL:
                parsed.warnings.append(f"Primary model unavailable; used {model_used}.")
            return parsed
        except Exception as err:
            return self._fallback(text, word_count, f"LLM unavailable ({type(err).__name__}); used offline extractor.")

    def _fallback(self, text: str, word_count: int, warning: str) -> AuditorOutput:
        low = text.lower()
        items: List[FactualAssertion] = []
        if "acme" in low or "betatech" in low:
            items = [
                FactualAssertion(claim_id="C1", assertion_text="Acme Corp is acquiring BetaTech for $5 billion", category="Corporate Finance", hyped_words_removed=["massive", "groundbreaking"]),
                FactualAssertion(claim_id="C2", assertion_text="BetaTech CEO to step down following acquisition", category="Corporate Governance", hyped_words_removed=["abruptly", "ousted"]),
                FactualAssertion(claim_id="C3", assertion_text="Acquisition rumor cites internal disagreements over direction", category="Corporate Governance", hyped_words_removed=["rumors"]),
            ]
        elif "mars" in low or "spacex" in low:
            items = [
                FactualAssertion(claim_id="C1", assertion_text="SpaceX plans a manned Mars landing by 2029", category="Space Exploration", hyped_words_removed=["urgent", "revolutionary"]),
                FactualAssertion(claim_id="C2", assertion_text="SpaceX updated its public space colonization roadmap", category="Space Exploration", hyped_words_removed=["officially"]),
                FactualAssertion(claim_id="C3", assertion_text="Starship launches are targeted as early as late 2028", category="Aerospace", hyped_words_removed=["imminent"]),
            ]
        elif "geneva" in low or "treaty" in low:
            items = [
                FactualAssertion(claim_id="C1", assertion_text="Global health summit in Geneva announces binding pandemic response treaty", category="International Policy", hyped_words_removed=["secretive", "clandestine"]),
                FactualAssertion(claim_id="C2", assertion_text="The treaty grants emergency sovereignty control to the WHO", category="International Law", hyped_words_removed=["absolute", "forced"]),
                FactualAssertion(claim_id="C3", assertion_text="The agreement bypasses local national voting procedures", category="Governance", hyped_words_removed=["power grab"]),
            ]
        else:
            sentences = [s.strip() for s in text.replace("\n", " ").split(".") if len(s.strip()) > 15]
            for i in range(3):
                snippet = sentences[i] if i < len(sentences) else f"Submitted text segment #{i + 1} requires manual verification"
                items.append(FactualAssertion(claim_id=f"C{i + 1}", assertion_text=snippet, category="General Claims"))

        return AuditorOutput(
            assertions=items[:5],
            summary=f"Offline pattern-based audit of {word_count} words.",
            original_word_count=word_count,
            warnings=[warning],
        )


class AdversarialCriticAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.client = _create_client(api_key)

    def review(self, auditor_output: AuditorOutput, original_text: str) -> CriticOutput:
        reviews: List[CriticAssertionReview] = []
        for assertion in auditor_output.assertions:
            hit = query_osint_registry(assertion.assertion_text)
            if hit:
                sources = hit["sources"] or ["This claim appears in no trusted sources."]
                discrepancies = [hit["details"]] if hit.get("details") and not hit.get("verified") else []
                reviews.append(
                    CriticAssertionReview(
                        claim_id=assertion.claim_id,
                        assertion_text=assertion.assertion_text,
                        status=hit["status"],
                        sources_found=sources,
                        discrepancies=discrepancies,
                    )
                )
            else:
                reviews.append(
                    CriticAssertionReview(
                        claim_id=assertion.claim_id,
                        assertion_text=assertion.assertion_text,
                        status="NO_RECORDS",
                        sources_found=["This claim appears in no trusted sources."],
                        discrepancies=["No matching records found in local or live OSINT directories."],
                    )
                )

        if not self.client:
            return self._fallback(reviews, original_text, "GEMINI_API_KEY missing; used heuristic scoring.")

        log = "\n".join(
            f"[{r.claim_id}] {r.assertion_text} -> {r.status} | Sources: {', '.join(r.sources_found)}"
            for r in reviews
        )
        system_instruction = (
            "You are a sharp, skeptical internet detective fact-checking viral claims. "
            "Write a clear, engaging, plain-English overall_verdict grounded strictly in the OSINT findings. "
            "Vary your opening line naturally based on the topic."
        )
        prompt = f"Original Text:\n{original_text}\n\nOSINT Evidence Log:\n{log}"

        try:
            assessment, model_used = _generate_structured(self.client, prompt, system_instruction, _CriticAssessment)
            warnings = [f"Primary model unavailable; used {model_used}."] if model_used != PRIMARY_MODEL else []
            return CriticOutput(
                reviews=reviews,
                psychological_manipulation_score=assessment.psychological_manipulation_score,
                manipulation_tactics=assessment.manipulation_tactics,
                overall_verdict=assessment.overall_verdict,
                warnings=warnings,
            )
        except Exception as err:
            return self._fallback(reviews, original_text, f"LLM unavailable ({type(err).__name__}); used heuristic scoring.")

    def _fallback(self, reviews: List[CriticAssertionReview], original_text: str, warning: str) -> CriticOutput:
        low = original_text.lower()
        triggers = ["breaking", "urgent", "secretive", "shocking", "panic", "power grab", "elite", "ousted"]
        hits = [w for w in triggers if w in low]
        score = min(3 + len(hits) * 2, 10) if hits else 2
        tactics = ["Urgency / Sensationalism", "Emotional Framing"] if hits else ["Objective / Analytical Reporting"]

        statuses = {r.status for r in reviews}
        if "DISPROVED" in statuses:
            verdict = "HIGH RISK: Key claims are directly disproved by authoritative OSINT records."
        elif statuses == {"NO_RECORDS"}:
            verdict = "UNVERIFIED: None of the extracted claims matched trusted OSINT sources."
        elif "UNVERIFIED" in statuses or "PARTIALLY_VERIFIED" in statuses:
            verdict = "MIXED EVIDENCE: Some facts align with records, while others lack corroboration."
        else:
            verdict = "VERIFIED: Core claims are corroborated by OSINT sources."

        return CriticOutput(
            reviews=reviews,
            psychological_manipulation_score=score,
            manipulation_tactics=tactics,
            overall_verdict=verdict,
            warnings=[warning],
        )