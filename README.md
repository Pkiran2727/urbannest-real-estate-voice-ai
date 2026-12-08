# UrbanNest Properties — Agentic AI Voice Calling & CRM Platform

A real-estate outbound voice AI and CRM operations platform combining a **React + TypeScript SaaS frontend** (primary UI), a **FastAPI backend**, **SQLite** ground-truth CRM & property inventory, **Qdrant** brochure retrieval, **LangGraph** 11-node orchestration, and an optional **Streamlit** fallback console.

- **Visual Review Gallery (Before & After Screenshots):** [docs/ui-review/README.md](./docs/ui-review/README.md)

## Important safety boundary
- By default, `LIVE_DIAL_ALLOWED` is `false`; live PSTN dialing is blocked by both server-side 10-point eligibility gating (`app/tools.py` `tool_check_live_dial_eligibility`) and frontend controls.
- Synthetic records (`is_synthetic=1`, `TEST-NUM-*`) are strictly prohibited from live dialing.
- Actual PSTN/mobile calling requires `LIVE_DIAL_ALLOWED=true`, configured Twilio credentials, non-synthetic lead status (`is_synthetic=0`), `live_dial_allowed=1`, valid consent evidence (`consent_source`, `consent_timestamp`, `consent_purpose`), and zero DND/suppression flags.
- Property prices and unit availability are always grounded in SQLite (`data/urbannest.db`), never inferred from vector search alone.

## Architecture
1. **Primary Frontend (`frontend/`)**: React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, Recharts, Zod.
2. **Backend API (`app/api.py`)**: FastAPI (`http://localhost:8005`) serving CRM, simulation, live telephony webhooks, audio assets, and read-only operational health endpoints.
3. **Orchestration (`app/workflow.py`)**: LangGraph 11-node deterministic eligibility gate, RAG, multi-turn qualification, and CRM outcome persistence.
4. **CRM & Property KB (`app/db.py`, `app/property.py`)**: SQLite structured facts + local Qdrant PDF brochure vectors.
5. **Voice (`app/voice.py`)**: Multi-lingual (Telugu, English, Hindi) conversational adapters with Sarvam Bulbul v3 / gTTS and Ollama / Groq support.
6. **Fallback UI (`app/dashboard.py`)**: Legacy Streamlit operations console (`http://localhost:8501`).

## Quick start & Startup Order
Use Python 3.11/3.12 (`.venv`) and Node.js 20+.

```bash
# 1. Start the FastAPI Backend first (Port 8005)
./run_api.sh

# 2. Start the Primary React SaaS Frontend (Port 5173)
cd frontend
cp .env.example .env   # VITE_API_BASE_URL=http://localhost:8005
npm ci
npm run build          # Verify TypeScript + production bundle
npm run dev            # Dev server on http://localhost:5173

# 3. Fallback Streamlit Operations Dashboard (Optional, Port 8501)
./run_dashboard.sh
```

## Call Simulation Workflow
1. Open **AI Call Studio** (`/call-studio`) in the React UI.
2. Select a consent-granted synthetic lead and choose the simulator language (`Telugu`, `English`, or `Hindi`, defaulting to the lead's preference without mutating stored CRM data).
3. Click **Start Simulation** (`POST /call/start`) to hear the generated greeting audio and send utterances or quick responses via `POST /call/turn`.
4. Inspect live extracted qualification metrics (Location, BHK, Budget, Site Visit, Interest) and saved transcripts in **Leads & CRM** (`/leads/:leadId`).

Or run via python module directly:
```bash
# Initialize DB, structured knowledge base, brochure embeddings & CRM leads:
.venv/bin/python -m app.cli build-kb
.venv/bin/python -m app.cli ingest

# Start Streamlit:
.venv/bin/python -m streamlit run app/dashboard.py --server.port 8501

# Start FastAPI:
.venv/bin/python -m uvicorn app.api:app --host 127.0.0.1 --port 8005 --reload
```

## Ollama (optional)
Install Ollama separately and pull a tool-capable instruct model suitable for your hardware,
for example `qwen2.5:7b-instruct` (model availability/names may change). Start Ollama, then:
```bash
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_MODEL=qwen2.5:7b-instruct
```
Windows PowerShell:
```powershell
$env:OLLAMA_BASE_URL="http://localhost:11434"
$env:OLLAMA_MODEL="qwen2.5:7b-instruct"
```
If Ollama is unavailable, deterministic local responses are used. The workflow does not
depend on the LLM to enforce consent or dial permissions.

## Voice
- Browser microphone capture is available through Streamlit's `st.audio_input` when supported.
- `faster-whisper` and `pyttsx3` are optional adapters; install/configure local model assets
  and system audio dependencies as needed.
- Voice quality/latency must be benchmarked on the target machine and target languages.
- Text-based simulation is the reliable baseline; the package does not make phone calls.

## Data and paths
- Runtime SQLite DB: `data/urbannest.db`
- Qdrant local data: `data/qdrant/`
- Logs: `logs/`
- CRM exports: `exports/`
- Reports: `reports/`

## Tests & Verification
1. Install frontend dependencies first (`cd frontend && npm ci`) — the eligibility/timestamp parity tests use `frontend/node_modules/.bin/esbuild` with Node.js 20+ to verify identical Python and TypeScript validation.
2. Run the full test suite and frontend build:
```bash
.venv/bin/python -m pytest -v
cd frontend && npm ci && npm run build
```
The test suite uses isolated `tmp_path` SQLite databases and mocked Twilio/TTS adapters; no real PSTN calls are placed and `data/urbannest.db` is never modified.

## Environment Configuration & Current Limitations
- `LIVE_DIAL_ALLOWED=false` by default in `.env` (Simulation Mode). Live PSTN bulk campaigns are not enabled.
- `CONSENT_MAX_AGE_DAYS` (default `365`) is an internal UrbanNest application policy setting that requires business/compliance approval before production use.
- Simulator audio uses `gTTS`; live telephony audio uses Sarvam Bulbul v3 when `SARVAM_API_KEY` is configured.

## Steps included
1. Synthetic dataset (previous package)
2. CRM validation and ingestion (previous package)
3. Property knowledge base + RAG (previous package)
4. LangGraph agent workflow
5. Agent tools and business logic
6. Voice pipeline adapters
7. Conversation and lead qualification
8. CRM outcome updates and suppression
9. FastAPI backend
10. Streamlit dashboard
11. Guardrails and tests
12. End-to-end local run and deployment notes
