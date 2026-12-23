# FactShield

FactShield is a misinformation detection and claim-verification pipeline built with FastAPI, Streamlit, and Google Gemini. It separates sensational framing from testable claims, cross-references those claims against local OSINT records and live Wikipedia search, scores psychological manipulation (`1–10`), and exports structured audit reports.

[![Live Demo](https://img.shields.io/badge/Live_Demo-Open_App-ff3366?style=flat-square)](https://factshield-5kcb.onrender.com)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)


---

## Pipeline & Architecture

```text
Text Input (Streamlit)
  │
  ▼
[1] Pre-LLM Guardrails (guardrails.py)
    ├── Spam / Gibberish / Low Entropy ──► HTTP 400 (0 LLM tokens used)
    └── Valid Text ──────────────────────► Lexical Metrics
  │
  ▼
[2] Auditor Agent (agents.py — gemini-helium -> gemini-3.5-flash-lite -> offline)
    └── Extracts 3–5 neutral claims (claim_id: C1..C5) + strips emotive words
  │
  ▼
[3] Hybrid OSINT Lookup (osint.py)
    ├── Local Registry (deterministic matches)
    └── Wikipedia MediaWiki API (token-overlap scoring + source URLs)
  │
  ▼
[4] Adversarial Critic Agent (agents.py)
    └── claim_id-aligned evidence merge + Manipulation Score (1–10) + Verdict
```

### Engineering Highlights

- **Pre-LLM Entropy Gate:** Filters out inputs under 40 characters, fewer than 5 words, low character diversity, repeated single/multi-character patterns (e.g., `asdfasdf...`), and anomalous vowel-to-consonant ratios before invoking Gemini.
- **Structured Outputs & Merge Safety:** Enforces Pydantic bounds (`3–5` claims per audit, `1–10` score) and keys critic reviews by `claim_id` (`C1..C5`) so OSINT statuses (`VERIFIED`, `PARTIALLY_VERIFIED`, `UNVERIFIED`, `DISPROVED`, `NO_RECORDS`) cannot be overwritten by LLM hallucinations.
- **Fail-Fast Resilience:** Configured with a 15-second HTTP timeout and single-attempt failover from `gemini-helium` to `gemini-3.5-flash-lite`, falling back to deterministic heuristics if the API is unreachable or unconfigured.
- **Telemetry & Export:** Attaches `X-Request-ID` headers and `processing_ms` timing to every response, with session history and one-click JSON/Markdown report downloads in the UI.

---

## Project Structure

```text
FactShield/
├── backend/
│   ├── main.py              # FastAPI gateway (/api/v1/health, /api/v1/audit) & timing
│   ├── agents.py            # Auditor & Critic Gemini agents + offline fallbacks
│   ├── guardrails.py        # Pre-LLM spam, keyboard-mash, and entropy checks
│   ├── osint.py             # Local registry + live Wikipedia search adapter
│   └── test_factshield.py   # Pytest unit and FastAPI integration tests
├── frontend/
│   └── app.py               # Streamlit dashboard, presets, badges, and report export
├── start.py                 # Process launcher starting FastAPI + Streamlit together
└── requirements.txt
```

---

## Run Locally

```bash
git clone https://github.com/mdazien/FactShield.git
cd FactShield

python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` (excluded from Git):

```env
GEMINI_API_KEY=your_api_key_here

# Optional overrides
GEMINI_MODEL=gemini-helium
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
BACKEND_URL=http://127.0.0.1:8000/api/v1
```

Start both services with a single command (FastAPI on `:8000`, Streamlit on `:8501`):

```bash
python start.py
```

Or run them in separate terminals for backend development (`http://127.0.0.1:8000/docs` for Swagger UI):

```bash
cd backend && uvicorn main:app --reload
cd frontend && streamlit run app.py
```

---

## API & Testing

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service and subsystem readiness check |
| `POST` | `/api/v1/audit` | Runs guardrails, Auditor, OSINT lookup, and Critic (`request_id`, `processing_ms`, metrics, and verdict) |

Run the automated test suite (`guardrails`, `osint`, schema bounds, and FastAPI endpoints):

```bash
pytest -v
```

---

## Deployment

Deployed on Render at [factshield-5kcb.onrender.com](https://factshield-5kcb.onrender.com). `start.py` supervises both processes inside a single container—running FastAPI internally on `127.0.0.1:8000` and serving the Streamlit interface on the exposed `$PORT`—eliminating cross-origin overhead between frontend and backend.
