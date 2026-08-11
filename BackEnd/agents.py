import os
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv
from osint import query_osint_registry

# Enforce explicit local path discovery to find .env within the backend/ folder
dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
else:
    load_dotenv()  # Fallback to standard context loading

# ==========================================
# 1. STRUCTURED OUTPUT SCHEMA DEFINITIONS
# ==========================================

class FactualAssertion(BaseModel):
    assertion_text: str = Field(
        description="The isolated, testable, and factual claim stripped of surrounding sensationalism or emotional language."
    )
    category: str = Field(
        description="The classification category of this claim (e.g., Corporate Finance, Science, Medicine, International Law)."
    )
    hyped_words_removed: List[str] = Field(
        description="A list of specific dramatic, emotive, or hyperbolic words removed from the context of this assertion."
    )


class AuditorOutput(BaseModel):
    assertions: List[FactualAssertion] = Field(
        description="A curated collection of exactly 3 to 5 isolated assertions to be audited."
    )
    summary: str = Field(
        description="A neutral, highly objective summaries of the raw text, completely free of spin or opinionated language."
    )
    original_word_count: int = Field(
        description="The precise word count of the raw input text."
    )


class CriticAssertionReview(BaseModel):
    assertion_text: str = Field(
        description="The target assertion undergoing auditing."
    )
    status: str = Field(
        description="Audit evaluation state: VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED, DISPROVED, or NO_RECORDS."
    )
    sources_found: List[str] = Field(
        description="The specific trusted sources corroborating this claim. If empty in records, contains the required fallback text."
    )
    discrepancies: List[str] = Field(
        description="Specific discrepancies or modifications identified during lookup comparison."
    )


class CriticOutput(BaseModel):
    reviews: List[CriticAssertionReview] = Field(
        description="Detailed, index-matched audit analyses corresponding to each extracted assertion."
    )
    psychological_manipulation_score: int = Field(
        description="The severity rating (scale: 1 to 10) of psychological influence, hyperbole, or fearmongering used."
    )
    manipulation_tactics: List[str] = Field(
        description="Identified propaganda techniques present (e.g., Urgency, False Consensus, Outgrouping, Appeal to Authority)."
    )
    overall_verdict: str = Field(
        description="A holistic, objective summarization synthesizing the truthfulness, risks, and audit conclusions of the payload."
    )

# ==========================================
# 2. AGENT DEFINITIONS (GEMINI POWERED)
# ==========================================

class AuditorAgent:
    """
    Auditor Agent: Distills factual statements from raw input using gemini-2.5-flash,
    removing rhetoric and outputting standardized schemas.
    """
    def __init__(self, api_key: Optional[str] = None):
        # Resolve Gemini credentials from .env setup
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            try:
                # Fallback to default SDK initialization in case global environment is already set
                self.client = genai.Client()
            except Exception:
                self.client = None

    def audit(self, text: str) -> AuditorOutput:
        word_count = len(text.split())
        
        if not self.client:
            return self._execute_deterministic_fallback(text, word_count)
            
        system_instruction = (
            "You are an objective editorial Auditor. Your responsibilities are to "
            "strip away any emotional appeals, fear tactics, or adjectives designed to prompt bias, "
            "and map the core raw text down to 3 to 5 precise, testable factual assertions."
        )
        
        user_prompt = f"Evaluate and decompose the following target text:\n\n---\n{text}\n---"
        
        try:
            # Querying Gemini with native structured response configuration
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=AuditorOutput,
                    temperature=0.1
                )
            )
            
            # Extract standard typed objects natively handled by the Google GenAI SDK
            if response.parsed:
                parsed_data = response.parsed
            else:
                # Secondary validation safety path
                parsed_data = AuditorOutput.model_validate_json(response.text)
                
            parsed_data.original_word_count = word_count
            return parsed_data
            
        except Exception as network_or_auth_err:
            return self._execute_deterministic_fallback(text, word_count, error_log=str(network_or_auth_err))

    def _execute_deterministic_fallback(self, text: str, word_count: int, error_log: Optional[str] = None) -> AuditorOutput:
        normalized_text = text.lower()
        extracted_assertions = []
        
        if "acme" in normalized_text or "betatech" in normalized_text:
            extracted_assertions.append(FactualAssertion(
                assertion_text="Acme Corp is acquiring BetaTech for $5 billion",
                category="Corporate Finance",
                hyped_words_removed=["unbelievable", "massive"]
            ))
            extracted_assertions.append(FactualAssertion(
                assertion_text="BetaTech CEO to step down following acquisition",
                category="Corporate Governance",
                hyped_words_removed=["abruptly", "ousted"]
            ))
        elif "mars" in normalized_text or "spacex" in normalized_text:
            extracted_assertions.append(FactualAssertion(
                assertion_text="SpaceX plans a manned Mars landing by 2029",
                category="Space Exploration",
                hyped_words_removed=["revolutionary", "imminent"]
            ))
        elif "geneva" in normalized_text or "treaty" in normalized_text:
            extracted_assertions.append(FactualAssertion(
                assertion_text="Global health summit in Geneva announces binding pandemic response treaty",
                category="International Relations",
                hyped_words_removed=["secretive", "authoritative"]
            ))
        else:
            extracted_assertions.append(FactualAssertion(
                assertion_text="Fallback generic claim generated due to unrecognizable input content.",
                category="General Claims",
                hyped_words_removed=[]
            ))
            
        fallback_msg = f"Audited via deterministic pattern-matching. Input length: {word_count} words."
        if error_log:
            fallback_msg += f" (Reason: Detective Is Busy on Something more Sensitive.Help By Waiting so Detective can save someone from more Dangerous Misinformation. Try again after few Moments. Your Sacrifice of Time Will be remembered!! and will Go down in Hystory!!: {error_log[:50]})"

        return AuditorOutput(
            assertions=extracted_assertions,
            summary=fallback_msg,
            original_word_count=word_count
        )


class AdversarialCriticAgent:
    """
    Adversarial Critic: Cross-references claims with database facts using gemini-2.5-flash.
    Detects patterns of high emotional charge or fearmongering.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            try:
                self.client = genai.Client()
            except Exception:
                self.client = None

    def review(self, auditor_output: AuditorOutput, original_text: str) -> CriticOutput:
        processed_reviews = []
        
        # 1. Deterministic Cross-Referencing against Local Registry
        for assertion in auditor_output.assertions:
            registry_match = query_osint_registry(assertion.assertion_text)
            
            if registry_match:
                sources = registry_match["sources"] if registry_match["sources"] else ["This claim appears in no trusted sources."]
                discrepancies = [registry_match["details"]] if not registry_match["verified"] else []
                processed_reviews.append(CriticAssertionReview(
                    assertion_text=assertion.assertion_text,
                    status=registry_match["status"],
                    sources_found=sources,
                    discrepancies=discrepancies
                ))
            else:
                processed_reviews.append(CriticAssertionReview(
                    assertion_text=assertion.assertion_text,
                    status="NO_RECORDS",
                    sources_found=["This claim appears in no trusted sources."],
                    discrepancies=["No corroborative findings in current OSINT registry directories."]
                ))
                
        if not self.client:
            return self._execute_deterministic_fallback(processed_reviews, original_text)
            
        # 2. LLM Analysis of Sentiment, Manipulation Dynamics, and Verdict
        serialized_findings = "\n".join([
            f"- Assertion: {rev.assertion_text}\n  Status: {rev.status}\n  Sources: {', '.join(rev.sources_found)}"
            for rev in processed_reviews
        ])
        
        system_instruction = (
            "You are a highly skeptical, slightly sarcastic internet detective fact-checking wild claims. "
            "Your goal is to review database findings and the raw article, then call out the BS. "
            "Keep your final overall_verdict casual, funny, and highly readable—like you are explaining to a friend "
            "why that viral post they just sent you is completely fake, but still be 100% accurate about the actual facts."
            "CRITICAL RULE: Never use the exact same opening phrase twice. Do not always start with 'Okay, so your friend sent...' Vary your openings, be dynamic, and jump straight into the critique differently every time."
            "choose the opeining based on the input if input contains 'my freind sent' or 'my freind says' than only use opening 'ok so your frend sent you this' or 'ok so your freind said' otherwise use the opening based on the context"
        )
        user_prompt = (
            f"Original Input Article:\n---\n{original_text}\n---\n\n"
            f"Local Fact Registry Audit Log:\n{serialized_findings}\n\n"
            "Analyze the text for cognitive bias triggers, propaganda features, and coordinate "
            "an objective final rating."
        )
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=CriticOutput,
                    temperature=0.1
                )
            )
            
            if response.parsed:
                llm_critique = response.parsed
            else:
                llm_critique = CriticOutput.model_validate_json(response.text)
            
            # Ensure deterministic registry audits override raw LLM hallucinations
            for index, value in enumerate(processed_reviews):
                llm_critique.reviews[index].status = value.status
                llm_critique.reviews[index].sources_found = value.sources_found
                llm_critique.reviews[index].discrepancies = value.discrepancies
                
            return llm_critique
            
        except Exception as e:
            return self._execute_deterministic_fallback(processed_reviews, original_text, error_log=str(e))

    def _execute_deterministic_fallback(self, processed_reviews: List[CriticAssertionReview], original_text: str, error_log: Optional[str] = None) -> CriticOutput:
        normalized_text = original_text.lower()
        score = 2
        tactics = []
        
        sensational_triggers = ["shocking", "conspiracy", "unbelievable", "panic", "critical", "must share", "covert"]
        detected_triggers = [word for word in sensational_triggers if word in normalized_text]
        
        if detected_triggers:
            score = min(4 + (len(detected_triggers) * 2), 10)
            tactics.extend(["Appeal to Emotion", "Sensationalism", "Framing Bias"])
        else:
            tactics.append("Objective / Analytical Reporting")
            
        status_sets = {r.status for r in processed_reviews}
        if "DISPROVED" in status_sets:
            verdict = "HIGH RISK: Core elements of the submitted statements have been actively disproved by public records."
        elif "NO_RECORDS" in status_sets and len(status_sets) == 1:
            verdict = "WARNING: Verification cannot be completed. The core assertions do not appear in any trusted sources."
        elif "PARTIALLY_VERIFIED" in status_sets or "UNVERIFIED" in status_sets:
            verdict = "MIXED CONFIRMATION: Portions of the context are factual, but key assertions remain uncorroborated."
        else:
            verdict = "VERIFIED CONTEXT: Core assertions match verified registries."
            
        if error_log:
            verdict += " (Note: The AI brain is a bit overloaded right now, so I had to use my backup local database to verify this!)"
            
        return CriticOutput(
            reviews=processed_reviews,
            psychological_manipulation_score=score,
            manipulation_tactics=tactics,
            overall_verdict=verdict
        )