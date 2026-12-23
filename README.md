<div align="center">

# 🛡️ FactShield — AI Misinformation & Claim Audit Engine

**A full-stack Python misinformation detection pipeline powered by FastAPI, Streamlit, Google Gemini (`gemini-helium`), and Hybrid OSINT (Local Registry + Live Wikipedia API).**

[![Live Demo](https://img.shields.io/badge/🚀_Live_App-Open_FactShield-ff3366?style=for-the-badge)](https://factshield-5kcb.onrender.com)
[![GitHub Repo](https://img.shields.io/badge/GitHub-mdazien%2FFactShield-181717?style=for-the-badge&logo=github)](https://github.com/mdazien/FactShield)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](#-quick-start)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](#-api-endpoints)
[![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](#-quick-start)
[![Gemini](https://img.shields.io/badge/Gemini-gemini--helium-4285F4?style=for-the-badge&logo=google&logoColor=white)](#-architecture--pipeline)

[🚀 Launch Live Demo](https://factshield-5kcb.onrender.com) • [⚡ Quick Start](#-quick-start) • [🏗️ Architecture](#-architecture--pipeline) • [📡 API Docs](#-api-endpoints) • [🧪 Tests](#-running-tests) • [🌐 24/7 Deployment](#-deployment-render--uptimerobot)

</div>

---

## ✨ Key Highlights

- **Pre-LLM Input Guardrails (`backend/guardrails.py`):** Blocks short text (`<40` chars), single/multi-character keyboard mash (e.g., `asdfasdf...`), low character diversity, and anomalous vowel-to-consonant entropy at `HTTP 400` before spending LLM tokens.
- **Two-Agent Structured Pipeline (`backend/agents.py`):**
  - **Auditor Agent:** Strips emotional spin and extracts **3–5 testable factual claims** (`C1..C5`) using Pydantic structured outputs.
  - **Adversarial Critic Agent:** Matches claims by `claim_id` against OSINT evidence (preventing LLM status hallucinations), scores manipulation tactics (`1–10`), and writes a clear verdict.
- **Multi-Tier Model & Offline Resilience:** Runs on `gemini-helium` (`thinking_level="low"`, 15s HTTP timeout, 1-attempt fail-fast), automatically falls over to `gemini-3.5-flash-lite`, and degrades gracefully to deterministic offline heuristics if rate-limited or offline.
- **Hybrid OSINT Engine (`backend/osint.py`):** Checks a deterministic local fact registry first, then queries the free **Wikipedia MediaWiki Search API** for real-world claims with clickable source citations.
- **Interactive Dashboard & Export (`frontend/app.py`):** Includes sample preset templates, status badges (`VERIFIED`, `PARTIALLY_VERIFIED`, `UNVERIFIED`, `DISPROVED`, `NO_RECORDS`), latency/request-ID telemetry, session history, and **JSON / Markdown** report downloads.

---

## 🏗️ Architecture & Pipeline

```text
User Input (Streamlit UI)
        │
        ▼
[1] Pre-LLM Guardrails (guardrails.py)
    ├── Invalid / Gibberish / Spam ──► HTTP 400 (Zero LLM cost)
    └── Valid Text ──────────────────► Lexical Metrics
        │
        ▼
[2] Auditor Agent (Gemini: gemini-helium -> gemini-3.5-flash-lite -> offline)
    └── Extracts 3–5 neutral claims (claim_id: C1..C5) + removes hype words
        │
        ▼
[3] Hybrid OSINT Lookup (osint.py)
    ├── Local Fact Registry (instant verified/disproved presets)
    └── Live Wikipedia API (token-overlap scoring + citation URLs)
        │
        ▼
[4] Adversarial Critic Agent
    └── claim_id-aligned merge + Manipulation Score (1–10) + Verdict
        │
        ▼
JSON Response ──► Streamlit Dashboard + JSON / Markdown Report Export
```

---

## 📁 Project Structure

```text
FactShield/
├── backend/
│   ├── main.py                # FastAPI gateway (/api/v1/health, /api/v1/audit) & telemetry
│   ├── agents.py              # Auditor & Critic Gemini agents + multi-tier fallbacks
│   ├── guardrails.py          # Pre-LLM spam, keyboard-mash & lexical entropy filter
│   ├── osint.py               # Hybrid local registry + live Wikipedia search adapter
│   └── test_factshield.py     # Pytest unit & FastAPI integration test suite
├── frontend/
│   └── app.py                 # Streamlit UI, preset modal, status badges & report export
├── start.py                   # Single-command supervisor launching FastAPI + Streamlit
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation
└── .gitignore                 # Excludes .env, .venv, and Python cache files
```

---

## ⚡ Quick Start

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/mdazien/FactShield.git
cd FactShield

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create `backend/.env` (never commit this file to Git):
```env
GEMINI_API_KEY=your_google_ai_studio_api_key_here

# Optional overrides
GEMINI_MODEL=gemini-helium
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
BACKEND_URL=http://127.0.0.1:8000/api/v1
ALLOWED_ORIGINS=http://localhost:8501,http://127.0.0.1:8501
```
> *If `GEMINI_API_KEY` is omitted, FactShield still runs in deterministic offline + live Wikipedia mode.*

### 3. Run Locally

**Option A — Single Command (Recommended):**
```bash
python start.py
```
This starts FastAPI on `http://127.0.0.1:8000`, waits for `/api/v1/health`, and launches Streamlit on `http://localhost:8501`.

**Option B — Separate Terminals (Development):**
```bash
# Terminal 1 (Backend)
cd backend
uvicorn main:app --reload

# Terminal 2 (Frontend)
cd frontend
streamlit run app.py
```
Interactive FastAPI docs are available locally at `http://127.0.0.1:8000/docs`.

---

## 🧪 Running Tests

```bash
pytest -v
```
Runs 5 automated tests covering:
- Guardrail rejections (short text, single-char spam, repeating substrings like `asdfasdf...`, non-alphabetic input)
- Guardrail acceptance and lexical metrics on valid prose
- Local OSINT registry matching
- FastAPI `GET /api/v1/health` and `HTTP 400` contract checks
- Full offline `POST /api/v1/audit` pipeline schema bounds (`3–5` claims, `1–10` score)

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Returns service health and subsystem readiness |
| `POST` | `/api/v1/audit` | Runs guardrails, Auditor, OSINT lookup, and Critic (`request_id`, `processing_ms`, metrics, and verdict) |

**Sample `POST /api/v1/audit` Request:**
```json
{
  "text": "BREAKING NEWS: Acme Corp is acquiring BetaTech for $5 billion while rumors claim the CEO will step down."
}
```

---

## 🌐 Deployment (Render + UptimeRobot)

FactShield is deployed as a **single unified Web Service** on Render using `start.py` to keep both FastAPI and Streamlit within Render's **750 free hours/month** limit (`744 hrs/mo ≤ 750 hrs`) and **512 MB RAM** cap:

1. **Render Web Service Settings:**
   - **Runtime:** `Python 3`
   - **Region:** `Singapore`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python start.py`
   - **Environment Variables:** `GEMINI_API_KEY` and `PYTHON_VERSION=3.12.8`
2. **24/7 Keep-Alive (Zero Cold Starts):**
   - Configured an **UptimeRobot** HTTP(S) monitor pinging `https://factshield-5kcb.onrender.com` every **5 minutes**, preventing Render's 15-minute idle spin-down.
