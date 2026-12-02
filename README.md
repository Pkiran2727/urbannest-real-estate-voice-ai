# UrbanNest Properties — Agentic AI Voice Calling MVP

A local-first, **simulation-only** real-estate outbound voice assistant reference project.
It combines the previously delivered synthetic dataset, CRM ingestion, property knowledge
base, and Steps 4–12 in one repository.

## Important safety boundary
- This package is configured for **local/browser simulation only**.
- `LIVE_DIAL_ALLOWED` defaults to `false`; the backend rejects live dialing.
- Synthetic records use non-dialable `TEST-NUM-*` identifiers. Never replace them with
  real phone numbers or connect this dataset to a dialer.
- Actual PSTN/mobile calling requires a properly authorized telecom provider and applicable
  Indian regulatory compliance, consent, DND/suppression checks and approved calling setup.
  This project does not implement or authorize that.
- Do not treat a phone number in a spreadsheet as proof of consent. Unknown, withdrawn,
  revoked or suppressed leads must not be contacted.
- Property facts/prices/availability are illustrative. Current price and availability are
  read from SQLite, never inferred from vector search.

## Architecture
1. Excel/CSV CRM -> validation, stable `lead_id` upsert, opt-out handling.
2. Property CSV/PDFs -> SQLite structured facts + local Qdrant brochure retrieval.
3. LangGraph -> deterministic eligibility gate, bounded conversation, qualification,
   CRM update and call outcome.
4. Voice adapter -> optional local Ollama LLM, optional STT/TTS; text simulation always works.
5. FastAPI -> local backend API.
6. Streamlit -> local operations dashboard.
7. Tests -> consent gate, suppression, idempotency basics and API safeguards.

## Quick start
Use Python 3.11/3.12. The virtual environment `.venv` is pre-configured and ready.

```bash
# 1. Start the FastAPI Backend (Port 8005)
./run_api.sh

# 2. Start the New React SaaS Frontend (Port 5173)
cd frontend
cp .env.example .env   # VITE_API_BASE_URL=http://localhost:8005
npm install
npm run dev

# 3. Fallback Streamlit Operations Dashboard (Port 8501)
./run_dashboard.sh
```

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

## Tests
```bash
pytest -q
python scripts/compile_check.py
```
The compile check validates syntax only. Integration tests requiring model downloads, Qdrant,
Ollama or microphone hardware must be run on the target machine.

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
