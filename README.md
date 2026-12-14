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
# 1. Configure backend authentication & start the FastAPI Backend first (Port 8005)
# In your root .env (never in frontend/.env or client code):
#   URBANNEST_OPERATOR_TOKEN=<random-secret-token>
./run_api.sh

# 2. Start the Primary React SaaS Frontend (Port 5173)
cd frontend
cp .env.example .env   # VITE_API_BASE_URL=http://localhost:8005
npm ci
npm run build          # Verify TypeScript + production bundle
npm run dev            # Dev server on http://localhost:5173
# Open the UI and sign in with URBANNEST_OPERATOR_TOKEN (stored in an HttpOnly cookie, never in JS bundles).

# 3. Fallback Streamlit Operations Dashboard (Optional, Port 8501)
./run_dashboard.sh
```

## Authentication & Webhook Security
- **Operator Auth & Server-Side Session Revocation (`require_operator_auth`)**: All CRM, audit, knowledge-base, simulation, campaign, ingestion, and `/dial` endpoints fail closed (`503` if `URBANNEST_OPERATOR_TOKEN` is unset; `401` if unauthenticated). Use `Authorization: Bearer $URBANNEST_OPERATOR_TOKEN` for API clients or sign in through the React UI (`POST /auth/session` `HttpOnly` cookie). Logout (`DELETE /auth/session`) revokes the session ID hash in SQLite `revoked_sessions` across workers without storing raw tokens. Keep `URBANNEST_OPERATOR_TOKEN` strictly out of `frontend/` source files and Vite `VITE_*` variables.
- **CSRF & Explicit CORS**: Cookie-authenticated mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`) require both a valid `Origin` from `CORS_ALLOWED_ORIGINS` (default `http://localhost:5173,http://127.0.0.1:5173`) and a signed double-submit `X-CSRF-Token` matching `urbannest_csrf`. Non-cookie `Authorization: Bearer` / `X-Operator-Token` requests bypass cookie CSRF checks.
- **API Documentation (`/docs`, `/redoc`, `/openapi.json`)**: In development (`ENABLE_API_DOCS=true`, default), OpenAPI docs are protected behind `require_operator_auth` so unauthenticated callers receive `401`/`503`. Set `ENABLE_API_DOCS=false` in production to return `404` for all API documentation routes.
- **TLS Proxy Headers (`TRUST_PROXY_HEADERS` / `TRUSTED_PROXY_IPS`)**: `X-Forwarded-Proto` and `X-Forwarded-Host` are honored only when `TRUST_PROXY_HEADERS=true` AND the client IP is in `TRUSTED_PROXY_IPS` (default `127.0.0.1,::1`), ensuring `Secure` cookies behind trusted TLS proxies while blocking spoofed headers.
- **PII Minimization**: `GET /leads` masks `phone_number` and `email`; `GET /leads/{lead_id}` masks PII by default unless an authenticated operator requests `?unmask=true` on a non-DND, consent-granted record.
- **Twilio Webhook Signature Validation**: `/twilio/voice` and `/twilio/respond` verify `X-Twilio-Signature` with `twilio.request_validator.RequestValidator` against `TWILIO_AUTH_TOKEN` before reading parameters or mutating state (even in simulation mode). When running behind ngrok or a reverse proxy, set `TWILIO_WEBHOOK_BASE_URL` (recommended) or `TRUST_PROXY_HEADERS=true` with `TRUSTED_PROXY_IPS` in `.env`.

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
