# 🛡️ FactShield — AI Misinformation & Claim Audit Engine

FactShield is a full-stack Python misinformation detection and claim-verification pipeline built with **FastAPI**, **Streamlit**, **Google Gemini (`gemini-helium`)**, and **Hybrid OSINT (Local Registry + Live Wikipedia API)**.

It separates rhetoric from verifiable facts, cross-references claims against external sources, scores psychological manipulation tactics (`1–10`), and exports structured audit reports.

---

## ✨ Key Features

- **Pre-LLM Input Guardrails (`guardrails.py`):** Rejects short text, single/multi-character keyboard mash (e.g., `asdfasdf...`), low character diversity, and anomalous vowel-to-consonant entropy at `HTTP 400` before spending LLM tokens.
- **Two-Agent Structured Pipeline (`agents.py`):**
  - **Auditor Agent:** Strips emotional spin and extracts **3–5 testable factual assertions** (`claim_id`: `C1..C5`) using Pydantic structured outputs.
  - **Adversarial Critic Agent:** Cross-checks claims against OSINT sources using `claim_id`-keyed merging (preventing LLM status hallucinations), scores manipulation (`1–10`), and generates a plain-English verdict.
- **Multi-Tier Resilience:** Uses `gemini-helium` (with `thinking_level="low"` and fast 15s HTTP timeouts), automatically fails over to `gemini-3.5-flash-lite`, and falls back to deterministic offline heuristics if offline or rate-limited.
- **Hybrid OSINT Verification (`osint.py`):** Combines an instant local fact registry (`MOCK_OSINT_REGISTRY`) with live **Wikipedia MediaWiki API** retrieval and clickable citation links.
- **Interactive Dashboard & Export (`app.py`):** Displays status badges (`VERIFIED`, `PARTIALLY_VERIFIED`, `UNVERIFIED`, `DISPROVED`, `NO_RECORDS`), latency/request ID telemetry, session history, and **JSON / Markdown** report downloads.

---

## 🏗️ Project Structure

```text
factshield/
├── app.py                 # Streamlit frontend UI, presets, badges & report export
├── main.py                # FastAPI gateway (/api/v1/health, /api/v1/audit) & telemetry
├── guardrails.py          # Pre-LLM spam, gibberish & lexical entropy filter
├── agents.py              # Auditor & Critic Gemini agents + offline fallbacks
├── osint.py               # Hybrid local registry + live Wikipedia search adapter
├── test_factshield.py     # Pytest unit & FastAPI integration tests
├── requirements.txt       # Python dependencies
└── .gitignore             # Excludes .env, venv, and cache files
