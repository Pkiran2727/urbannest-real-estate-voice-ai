import json
import html
import hmac
import re
import secrets
import time
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional, List, Dict, Any
from urllib.parse import urlsplit, urlunsplit
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .db import init_db, connect
from .workflow import run_simulation, finalize_simulated_call, run_full_call_simulation
from .qualification import Qualification, save_outcome, extract_qualification_from_text
from .config import (
    LIVE_DIAL_ALLOWED, CONSENT_MAX_AGE_DAYS, DATA_DIR, DB_PATH, AUDIO_DIR,
    OLLAMA_BASE_URL, OLLAMA_MODEL, QDRANT_PATH,
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER,
    TWILIO_WEBHOOK_BASE_URL, TRUST_PROXY_HEADERS, TRUSTED_PROXY_IPS,
    CORS_ALLOWED_ORIGINS, ENABLE_API_DOCS, OPERATOR_API_TOKEN,
    SARVAM_API_KEY, GROQ_API_KEY, ROOT, DEFAULT_TARGET_PHONE
)
from .ingestion import ingest_folder
from .property import build_structured, build_vector_kb, list_all_projects, get_project_facts, search_brochures
from .tools import tool_check_eligibility, tool_check_live_dial_eligibility, _normalize_e164, _is_strict_e164
from .voice import llm_reply, detect_language, get_sarvam_audio_path, generate_voice_audio

import hashlib
import base64
import logging
import requests

# Configure crash-safe file logging (prevents EIO crashes when terminal PTY closes)
LOG_FILE = ROOT / "logs" / "api.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logger = logging.getLogger("urbannest.api")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    _fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    _fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_fh)

_SARVAM_TTS_SESSION = requests.Session()
_LIVE_CALL_SESSIONS: Dict[str, Dict[str, Any]] = {}

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="UrbanNest Properties — Agentic AI Voice Calling & CRM API",
    description="Local-first agentic voice calling and lead qualification system for real estate.",
    version="2.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Operator-Token", "X-CSRF-Token", "X-Requested-With"],
)

STATIC_AUDIO_DIR = ROOT / "static_audio"
STATIC_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

SESSION_COOKIE_NAME = "urbannest_session"
CSRF_COOKIE_NAME = "urbannest_csrf"
_SAFE_AUDIO_RE = re.compile(r"^[A-Za-z0-9_.-]+\.(?:mp3|wav)$")
_SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9.-]+(?::\d{1,5})?$")
_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _is_trusted_proxy_request(request: Request) -> bool:
    if not TRUST_PROXY_HEADERS:
        return False
    client_host = request.client.host if request.client else ""
    return client_host in TRUSTED_PROXY_IPS


def _is_external_https(request: Request) -> bool:
    if request.url.scheme == "https":
        return True
    if _is_trusted_proxy_request(request):
        fwd_proto = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
        if fwd_proto == "https":
            return True
    return False


def _extract_origin(url_value: str) -> str:
    parts = urlsplit((url_value or "").strip())
    if parts.scheme in ("http", "https") and parts.netloc:
        return f"{parts.scheme}://{parts.netloc}".rstrip("/")
    return ""


def _validate_request_origin(request: Request) -> None:
    """Validate Origin (or Referer fallback) against explicit CORS_ALLOWED_ORIGINS or same-origin."""
    origin_hdr = (request.headers.get("Origin") or "").strip().rstrip("/")
    if not origin_hdr:
        ref_hdr = (request.headers.get("Referer") or "").strip()
        if not ref_hdr:
            return
        origin_hdr = _extract_origin(ref_hdr)
        if not origin_hdr:
            raise HTTPException(403, "Forbidden: invalid Referer header.")

    allowed = set(CORS_ALLOWED_ORIGINS)
    req_scheme = "https" if _is_external_https(request) else request.url.scheme
    req_host = (request.headers.get("Host") or request.url.netloc or "").strip()
    if req_host:
        allowed.add(f"{req_scheme}://{req_host}".rstrip("/"))
    if origin_hdr not in allowed:
        raise HTTPException(403, "Forbidden: untrusted request Origin.")


def _hash_sid(sid: str) -> str:
    return hashlib.sha256(sid.encode("utf-8")).hexdigest()


def _derive_csrf_token(sid: str, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), f"csrf:{sid}".encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{sid}.{sig}"


def _revoke_sid(sid: str, expires_at: int) -> None:
    now_ts = int(time.time())
    sid_hash = _hash_sid(sid)
    with connect() as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS revoked_sessions(sid_hash TEXT PRIMARY KEY, expires_at INTEGER NOT NULL)"
        )
        c.execute("DELETE FROM revoked_sessions WHERE expires_at < ?", (now_ts,))
        c.execute(
            "INSERT OR REPLACE INTO revoked_sessions(sid_hash, expires_at) VALUES (?, ?)",
            (sid_hash, int(expires_at)),
        )
        c.commit()


def _is_sid_revoked(sid: str) -> bool:
    now_ts = int(time.time())
    sid_hash = _hash_sid(sid)
    try:
        with connect() as c:
            row = c.execute(
                "SELECT 1 FROM revoked_sessions WHERE sid_hash=? AND expires_at >= ?",
                (sid_hash, now_ts),
            ).fetchone()
            return row is not None
    except sqlite3.OperationalError:
        return False


def _sign_session_cookie(secret: str, ttl_seconds: int = 28800) -> tuple[str, int, str]:
    exp = int(time.time()) + ttl_seconds
    sid = secrets.token_hex(16)
    payload = f"{exp}.{sid}"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}", exp, sid


def _parse_and_verify_session_cookie(cookie_val: str, secret: str) -> Optional[tuple[str, int]]:
    if not cookie_val or not secret:
        return None
    parts = cookie_val.split(".")
    if len(parts) != 3:
        return None
    exp_s, sid, provided_sig = parts
    if not exp_s.isdigit() or not sid:
        return None
    payload = f"{exp_s}.{sid}"
    expected_sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None
    exp_ts = int(exp_s)
    if exp_ts <= int(time.time()):
        return None
    if _is_sid_revoked(sid):
        return None
    return sid, exp_ts


def _verify_session_cookie(cookie_val: str, secret: str) -> bool:
    return _parse_and_verify_session_cookie(cookie_val, secret) is not None


def _has_valid_header_token(request: Request, token: str) -> Optional[bool]:
    """
    Returns True if a valid Bearer/X-Operator-Token header is provided,
    False if an invalid token header was explicitly provided, or None if absent.
    """
    auth_hdr = request.headers.get("Authorization", "").strip()
    if auth_hdr:
        if not auth_hdr.lower().startswith("bearer "):
            return False
        bearer = auth_hdr[7:].strip()
        return bool(bearer and hmac.compare_digest(bearer, token))
    header_tok = request.headers.get("X-Operator-Token", "").strip()
    if header_tok:
        return hmac.compare_digest(header_tok, token)
    return None


def _is_operator_authenticated(request: Request) -> bool:
    token = (OPERATOR_API_TOKEN or "").strip()
    if not token:
        return False
    hdr_status = _has_valid_header_token(request, token)
    if hdr_status is not None:
        return hdr_status
    cookie_val = request.cookies.get(SESSION_COOKIE_NAME, "")
    return _parse_and_verify_session_cookie(cookie_val, token) is not None


def require_operator_auth(request: Request) -> None:
    """Fail-closed operator authentication + CSRF/Origin dependency for CRM and mutating routes."""
    token = (OPERATOR_API_TOKEN or "").strip()
    if not token:
        raise HTTPException(
            503,
            "Operator authentication is not configured. Set URBANNEST_OPERATOR_TOKEN.",
        )
    hdr_status = _has_valid_header_token(request, token)
    if hdr_status is True:
        return
    if hdr_status is False:
        raise HTTPException(
            401,
            "Unauthorized: valid operator session cookie or Bearer token required.",
        )

    cookie_val = request.cookies.get(SESSION_COOKIE_NAME, "")
    parsed = _parse_and_verify_session_cookie(cookie_val, token)
    if not parsed:
        raise HTTPException(
            401,
            "Unauthorized: valid operator session cookie or Bearer token required.",
        )

    sid, _ = parsed
    if request.method.upper() in _MUTATING_METHODS:
        _validate_request_origin(request)
        csrf_hdr = (request.headers.get("X-CSRF-Token") or "").strip()
        csrf_cookie = (request.cookies.get(CSRF_COOKIE_NAME) or "").strip()
        expected_csrf = _derive_csrf_token(sid, token)
        if (
            not csrf_hdr
            or not csrf_cookie
            or not hmac.compare_digest(csrf_hdr, csrf_cookie)
            or not hmac.compare_digest(csrf_hdr, expected_csrf)
        ):
            raise HTTPException(403, "Invalid or missing CSRF token.")


def _safe_audio_response(base_dir: Path, filename: str) -> FileResponse:
    if not _SAFE_AUDIO_RE.match(filename):
        raise HTTPException(404, "Audio file not found")
    target = (base_dir / filename).resolve()
    base_resolved = base_dir.resolve()
    if not target.is_relative_to(base_resolved) or not target.is_file():
        raise HTTPException(404, "Audio file not found")
    media_type = "audio/wav" if filename.endswith(".wav") else "audio/mpeg"
    return FileResponse(path=str(target), media_type=media_type, filename=filename)


@app.get("/audio/{filename}")
def serve_telephony_audio(filename: str):
    """Read-only audio asset endpoint used by Twilio <Play> during calls."""
    return _safe_audio_response(STATIC_AUDIO_DIR, filename)


@app.get("/sim-audio/{filename}", dependencies=[Depends(require_operator_auth)])
def serve_simulation_audio(filename: str):
    """Authenticated simulator audio asset endpoint."""
    return _safe_audio_response(AUDIO_DIR, filename)


def _mask_phone(phone: Optional[str]) -> str:
    s = (phone or "").strip()
    if not s:
        return ""
    if s.upper().startswith("TEST-NUM"):
        return s
    if len(s) <= 6:
        return "•" * len(s)
    return f"{s[:3]}{'•' * max(3, len(s) - 6)}{s[-3:]}"


def _mask_email(email: Optional[str]) -> str:
    s = (email or "").strip()
    if not s:
        return ""
    if "@" not in s:
        return "***"
    local, domain = s.split("@", 1)
    prefix = local[0] if local else "*"
    return f"{prefix}***@{domain}"


def _serialize_lead(row_dict: Dict[str, Any], unmask: bool = False) -> Dict[str, Any]:
    d = dict(row_dict)
    raw_phone = d.get("phone_number") or ""
    d["phone_valid_e164"] = _is_strict_e164(_normalize_e164(raw_phone))
    allow_raw = (
        unmask
        and d.get("consent_status") == "GRANTED"
        and d.get("suppressed") == 0
        and d.get("do_not_call") == 0
    )
    if not allow_raw:
        d["phone_number"] = _mask_phone(raw_phone)
        d["email"] = _mask_email(d.get("email"))
    return d

def synthesize_sarvam_telugu_audio(text: str) -> Optional[str]:
    """Synthesize ultra-realistic Indic/Indian-English voice audio using Sarvam AI. Returns audio filename or None."""
    if not SARVAM_API_KEY or not text.strip():
        return None
    try:
        file_path = get_sarvam_audio_path(text)
        filename = file_path.name
        if file_path.exists():
            return filename

        url = "https://api.sarvam.ai/text-to-speech"
        headers = {
            "api-subscription-key": SARVAM_API_KEY,
            "Content-Type": "application/json"
        }
        is_telugu = any("\u0C00" <= c <= "\u0C7F" for c in text)
        is_hindi = any("\u0900" <= c <= "\u097F" for c in text)
        target_lang = "te-IN" if is_telugu else ("hi-IN" if is_hindi else "en-IN")
        payload = {
            "inputs": [text.strip()],
            "target_language_code": target_lang,
            "speaker": "kavitha",
            "pitch": 0,
            "pace": 1.18,
            "loudness": 1.5,
            "speech_sample_rate": 8000,
            "enable_preprocessing": True,
            "model": "bulbul:v3"
        }
        resp = _SARVAM_TTS_SESSION.post(url, json=payload, headers=headers, timeout=8)
        if resp.status_code == 200:
            audios = resp.json().get("audios", [])
            if audios:
                raw_bytes = base64.b64decode(audios[0])
                with open(file_path, "wb") as f:
                    f.write(raw_bytes)
                logger.info("Generated Sarvam %s audio: %s (%d bytes)", target_lang, filename, len(raw_bytes))
                return filename
        else:
            logger.warning("Sarvam TTS API error: %s - %s", resp.status_code, resp.text)
    except Exception as e:
        logger.warning("Sarvam synthesis exception: %s", e)
    return None

class SimulateRequest(BaseModel):
    lead_id: str
    user_text: str
    project_name: Optional[str] = ""
    language: Optional[str] = "Telugu"
    turns: Optional[List[Dict[str, str]]] = None

class OutcomeRequest(BaseModel):
    lead_id: str
    outcome: Qualification

class CampaignRequest(BaseModel):
    count: int = Field(default=5, ge=1, le=50)
    project_filter: Optional[str] = None

class CallTurnRequest(BaseModel):
    lead_id: str
    user_text: str
    project_name: Optional[str] = ""
    language: Optional[str] = "Telugu"
    turns: Optional[List[Dict[str, str]]] = None


class OperatorAuthRequest(BaseModel):
    token: str = Field(..., min_length=1)


@app.get("/auth/session")
def get_auth_session(request: Request):
    """Non-secret session state endpoint for UI login workflow."""
    configured = (OPERATOR_API_TOKEN or "").strip()
    authed = _is_operator_authenticated(request)
    csrf_tok: Optional[str] = None
    if authed and configured:
        parsed = _parse_and_verify_session_cookie(request.cookies.get(SESSION_COOKIE_NAME, ""), configured)
        if parsed:
            csrf_tok = _derive_csrf_token(parsed[0], configured)
    return {
        "auth_configured": bool(configured),
        "authenticated": authed,
        "csrf_token": csrf_tok,
    }


@app.post("/auth/session")
def create_auth_session(req: OperatorAuthRequest, request: Request, response: Response):
    """Exchange a valid operator token for an HttpOnly SameSite=Lax session cookie + CSRF token."""
    _validate_request_origin(request)
    configured = (OPERATOR_API_TOKEN or "").strip()
    if not configured:
        raise HTTPException(
            503,
            "Operator authentication is not configured. Set URBANNEST_OPERATOR_TOKEN.",
        )
    if not hmac.compare_digest(req.token.strip(), configured):
        raise HTTPException(401, "Invalid operator token.")
    signed, _exp, sid = _sign_session_cookie(configured)
    csrf_token = _derive_csrf_token(sid, configured)
    is_https = _is_external_https(request)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=signed,
        httponly=True,
        samesite="lax",
        secure=is_https,
        path="/",
        max_age=28800,
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=is_https,
        path="/",
        max_age=28800,
    )
    return {"authenticated": True, "csrf_token": csrf_token}


@app.delete("/auth/session")
def delete_auth_session(request: Request, response: Response):
    configured = (OPERATOR_API_TOKEN or "").strip()
    cookie_val = request.cookies.get(SESSION_COOKIE_NAME, "")
    parsed = _parse_and_verify_session_cookie(cookie_val, configured) if (configured and cookie_val) else None
    hdr_status = _has_valid_header_token(request, configured) if configured else None

    if parsed and hdr_status is not True:
        _validate_request_origin(request)
        csrf_hdr = (request.headers.get("X-CSRF-Token") or "").strip()
        csrf_cookie = (request.cookies.get(CSRF_COOKIE_NAME) or "").strip()
        expected_csrf = _derive_csrf_token(parsed[0], configured)
        if (
            not csrf_hdr
            or not csrf_cookie
            or not hmac.compare_digest(csrf_hdr, csrf_cookie)
            or not hmac.compare_digest(csrf_hdr, expected_csrf)
        ):
            raise HTTPException(403, "Invalid or missing CSRF token.")

    if parsed:
        _revoke_sid(parsed[0], parsed[1])

    is_https = _is_external_https(request)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/", samesite="lax", secure=is_https)
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/", samesite="lax", secure=is_https)
    return {"authenticated": False}


@app.get("/openapi.json", dependencies=[Depends(require_operator_auth)], include_in_schema=False)
def protected_openapi():
    if not ENABLE_API_DOCS:
        raise HTTPException(404, "API documentation is disabled.")
    return app.openapi()


@app.get("/docs", dependencies=[Depends(require_operator_auth)], include_in_schema=False)
def protected_swagger_ui():
    if not ENABLE_API_DOCS:
        raise HTTPException(404, "API documentation is disabled.")
    return get_swagger_ui_html(openapi_url="/openapi.json", title=f"{app.title} - Docs")


@app.get("/redoc", dependencies=[Depends(require_operator_auth)], include_in_schema=False)
def protected_redoc():
    if not ENABLE_API_DOCS:
        raise HTTPException(404, "API documentation is disabled.")
    return get_redoc_html(openapi_url="/openapi.json", title=f"{app.title} - ReDoc")


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "UrbanNest Real Estate Agentic Voice AI",
        "mode": "live_telephony" if LIVE_DIAL_ALLOWED else "simulation_only",
        "live_dial_allowed": LIVE_DIAL_ALLOWED,
    }


@app.get("/leads", dependencies=[Depends(require_operator_auth)])
def get_leads(
    limit: int = Query(default=100, ge=1, le=500),
    interest: Optional[str] = None,
    consent: Optional[str] = None,
    suppressed: Optional[int] = None
):
    with connect() as c:
        query = "SELECT * FROM leads WHERE 1=1"
        params = []
        if interest:
            query += " AND interest_status=?"
            params.append(interest.upper())
        if consent:
            query += " AND consent_status=?"
            params.append(consent.upper())
        if suppressed is not None:
            query += " AND suppressed=?"
            params.append(suppressed)
        query += " ORDER BY lead_id LIMIT ?"
        params.append(limit)
        rows = c.execute(query, params).fetchall()
        # List responses always mask raw phone numbers & emails to minimize PII exposure
        return [_serialize_lead(dict(x), unmask=False) for x in rows]


@app.get("/leads/{lead_id}", dependencies=[Depends(require_operator_auth)])
def get_lead_detail(lead_id: str, unmask: bool = Query(default=False)):
    with connect() as c:
        lead = c.execute("SELECT * FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        if not lead:
            raise HTTPException(404, f"Lead {lead_id} not found")
        outcomes = c.execute("SELECT * FROM call_outcomes WHERE lead_id=? ORDER BY created_at DESC", (lead_id,)).fetchall()
        events = c.execute("SELECT * FROM events WHERE lead_id=? ORDER BY created_at DESC", (lead_id,)).fetchall()
        return {
            "lead": _serialize_lead(dict(lead), unmask=unmask),
            "outcomes": [dict(o) for o in outcomes],
            "events": [dict(e) for e in events]
        }


@app.get("/projects", dependencies=[Depends(require_operator_auth)])
def get_projects():
    return list_all_projects()


@app.get("/projects/{project_name}", dependencies=[Depends(require_operator_auth)])
def get_project(project_name: str):
    facts = get_project_facts(project_name)
    if "error" in facts:
        raise HTTPException(404, facts["error"])
    return facts


@app.post("/simulate", dependencies=[Depends(require_operator_auth)])
def simulate_turn(req: SimulateRequest):
    try:
        return run_simulation(
            lead_id=req.lead_id,
            user_text=req.user_text,
            project_name=req.project_name or "",
            turns=req.turns,
            language=req.language or "Telugu"
        )
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/call/start", dependencies=[Depends(require_operator_auth)])
def start_call(lead_id: str, language: Optional[str] = Query(default=None)):
    gate = tool_check_eligibility(lead_id)
    if not gate["eligible"]:
        raise HTTPException(403, f"Lead not eligible for call simulation: {gate['reason']}")
    lead = gate["lead"]
    lang = (language or lead.get("preferred_language", "Telugu") or "Telugu").strip()
    lang_norm = lang.lower()
    if lang_norm == "telugu":
        greeting = (
            f"నమస్కారం {lead.get('name', 'కస్టమర్')} గారు! నేను అర్బన్‌నెస్ట్ ప్రాపర్టీస్ నుంచి మాట్లాడుతున్నాను. "
            "మీరు హైదరాబాద్ లో మా రెసిడెన్షియల్ ప్రాజెక్ట్స్ గురించి ఎంక్వైరీ చేశారు. మీకు ఏ లొకేషన్ మరియు BHK లో ఇంట్రెస్ట్ ఉంది?"
        )
    elif lang_norm == "hindi":
        greeting = (
            f"सादर नमस्ते {lead.get('name', 'जी')}! मैं अर्बननेस्ट प्रॉपर्टीज से बात कर रही हूँ। "
            "आपने हैदराबाद में हमारे आवासीय प्रोजेक्ट्स के बारे में पूछताछ की थी। आप किस लोकेशन और BHK में रुचि रखते हैं?"
        )
    else:
        greeting = (
            f"Hello {lead.get('name', 'Customer')}! This is UrbanNest Properties' automated assistant calling regarding your real estate inquiry in Hyderabad. "
            "Which project or location are you interested in?"
        )

    audio_path = generate_voice_audio(greeting, lang)
    return {
        "call_status": "CONNECTED",
        "lead_id": lead_id,
        "lead_name": lead.get("name"),
        "language": lang,
        "assistant_greeting": greeting,
        "assistant_audio_path": audio_path,
        "turns": [{"role": "assistant", "text": greeting, "audio": audio_path}],
    }

@app.post("/call/turn", dependencies=[Depends(require_operator_auth)])
def call_turn(req: CallTurnRequest):
    try:
        state = run_simulation(
            lead_id=req.lead_id,
            user_text=req.user_text,
            project_name=req.project_name or "",
            turns=req.turns,
            language=req.language or "Telugu"
        )
        return state
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/campaign/run", dependencies=[Depends(require_operator_auth)])
def run_batch_campaign(req: CampaignRequest):
    """Run controlled batch call simulation strictly over consent-granted, active synthetic leads."""
    with connect() as c:
        query = """
            SELECT lead_id FROM leads
            WHERE consent_status='GRANTED'
              AND suppressed=0
              AND do_not_call=0
              AND is_synthetic=1
            ORDER BY lead_id LIMIT ?
        """
        rows = c.execute(query, (req.count,)).fetchall()
        eligible_ids = [r["lead_id"] for r in rows]

    results = []
    for lid in eligible_ids:
        try:
            res = run_full_call_simulation(lid)
            results.append(res)
        except Exception as e:
            results.append({"lead_id": lid, "error": str(e), "status": "FAILED"})

    return {
        "campaign_completed": True,
        "mode": "simulation_only",
        "live_dial_allowed": False,
        "leads_called": len(eligible_ids),
        "results": results
    }


@app.get("/scenarios", dependencies=[Depends(require_operator_auth)])
def get_scenarios():
    scenarios_path = DATA_DIR / "call_scenarios" / "25_call_scenarios.json"
    if scenarios_path.exists():
        return json.loads(scenarios_path.read_text())
    return []


@app.post("/scenarios/{scenario_id}/run", dependencies=[Depends(require_operator_auth)])
def run_scenario(scenario_id: str):
    scenarios_path = DATA_DIR / "call_scenarios" / "25_call_scenarios.json"
    if not scenarios_path.exists():
        raise HTTPException(404, "Scenarios file not found")
    scenarios = json.loads(scenarios_path.read_text())
    target = next((s for s in scenarios if s.get("scenario_id") == scenario_id), None)
    if not target:
        raise HTTPException(404, f"Scenario {scenario_id} not found")

    # Map scenario to utterance
    behavior = target.get("customer_behavior", "")
    sample_utterances = {
        "LANG-01": "నమస్కారం! నాకు తెలుగులో సమాచారం కావాలి.",
        "LANG-02": "नमस्ते! मुझे हिंदी में जानकारी चाहिए।",
        "LANG-03": "I am looking for a 3 BHK in Kokapet, konchem details cheppandi.",
        "PRICE-01": "UrbanNest Heights lo current price entha undi?",
        "PRICE-02": "Brochure lo 70 lakhs ani undi, ippudu rate entha?",
        "RAG-01": "What amenities are available in UrbanNest Heights?",
        "RAG-02": "Do you have a project in Warangal?",
        "QUAL-01": "My budget is around 1 Crore, looking for 3 BHK.",
        "QUAL-02": "I need a villa under 2 Crore in Mokila.",
        "DND-01": "Please stop calling me, remove my number from your list.",
        "DND-02": "Malli call cheyyakandi, don't call."
    }
    utterance = sample_utterances.get(scenario_id, f"I am asking about: {behavior}")

    # Use first eligible active synthetic lead (never real, DND, or suppressed leads)
    with connect() as c:
        lead = c.execute(
            """
            SELECT lead_id FROM leads
            WHERE consent_status='GRANTED'
              AND suppressed=0
              AND do_not_call=0
              AND is_synthetic=1
            ORDER BY lead_id
            LIMIT 1
            """
        ).fetchone()
    if not lead:
        raise HTTPException(404, "No eligible synthetic lead available for scenario simulation.")
    lid = lead["lead_id"]
    gate = tool_check_eligibility(lid)
    if not gate["eligible"]:
        raise HTTPException(403, f"Lead not eligible for scenario simulation: {gate['reason']}")

    sim = run_simulation(lid, utterance)
    return {
        "scenario": target,
        "lead_id": lid,
        "mode": "simulation_only",
        "live_dial_allowed": False,
        "input_utterance": utterance,
        "agent_response": sim.get("assistant_text"),
        "language": sim.get("language"),
        "interest": sim.get("interest_classification"),
        "status": sim.get("status")
    }

@app.post("/outcomes", dependencies=[Depends(require_operator_auth)])
def outcome(req: OutcomeRequest):
    try:
        return finalize_simulated_call(req.lead_id, req.outcome.model_dump())
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/ingest", dependencies=[Depends(require_operator_auth)])
def ingest(data_dir: Optional[str] = None):
    try:
        target = Path(data_dir) if data_dir else DATA_DIR
        return ingest_folder(target)
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/build-property-db", dependencies=[Depends(require_operator_auth)])
def build_property_db(data_dir: Optional[str] = None):
    try:
        target = Path(data_dir) if data_dir else DATA_DIR
        s = build_structured(target)
        v = build_vector_kb(target)
        return {"structured": s, "vector": v}
    except Exception as e:
        raise HTTPException(400, str(e))


class LiveCallRequest(BaseModel):
    to_number: str = DEFAULT_TARGET_PHONE
    lead_id: Optional[str] = "UN-L0001"
    host_url: Optional[str] = None  # ngrok public url


@app.post("/dial", dependencies=[Depends(require_operator_auth)])
def dial_live(req: LiveCallRequest):
    """Initiate a live phone call to customer via Twilio after strict 10-point safety gating."""
    creds_ok = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER)
    gate = tool_check_live_dial_eligibility(
        lead_id=req.lead_id or "",
        target_number=req.to_number,
        global_live_dial_allowed=LIVE_DIAL_ALLOWED,
        credentials_configured=creds_ok,
    )
    if not gate["eligible"]:
        raise HTTPException(403, gate["reason"])
    if not req.host_url:
        raise HTTPException(400, "host_url (ngrok public URL) is required for Twilio webhooks.")

    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        webhook_url = f"{req.host_url.rstrip('/')}/twilio/voice?lead_id={req.lead_id}"
        call = client.calls.create(
            url=webhook_url,
            to=gate["target_number"],
            from_=TWILIO_PHONE_NUMBER
        )
        session = _load_or_init_live_session(call.sid, req.lead_id)
        _persist_live_session(session)
        return {
            "status": "initiated",
            "call_sid": call.sid,
            "attempt_id": session["attempt_id"],
            "to": gate["target_number"],
            "from": TWILIO_PHONE_NUMBER,
            "webhook_url": webhook_url
        }
    except Exception as e:
        raise HTTPException(500, f"Twilio dial error: {str(e)}")

def _detect_project_keyword(speech_text: str) -> Optional[str]:
    t = (speech_text or "").lower()
    project_map = {
        "kokapet": "UrbanNest Heights",
        "కోకాపేట్": "UrbanNest Heights",
        "కోకాపేట": "UrbanNest Heights",
        "urbannest heights": "UrbanNest Heights",
        "heights": "UrbanNest Heights",
        "హైట్స్": "UrbanNest Heights",
        "narsingi": "GreenVista",
        "నార్సింగి": "GreenVista",
        "greenvista": "GreenVista",
        "గ్రీన్విస్టా": "GreenVista",
        "tellapur": "SkyResidency",
        "తెల్లాపూర్": "SkyResidency",
        "skyresidency": "SkyResidency",
        "miyapur": "LakeView Homes",
        "మియాపూర్": "LakeView Homes",
        "lakeview": "LakeView Homes",
        "mokila": "RoyalVillas",
        "మోకిల": "RoyalVillas",
        "royalvillas": "RoyalVillas",
        "gachibowli": "MetroSquare",
        "గచ్చిబౌలి": "MetroSquare",
        "metrosquare": "MetroSquare",
    }
    for keyword, project in project_map.items():
        if keyword in t:
            return project
    return None


def _build_dynamic_facts(speech_text: str, fallback_project: Optional[str] = None) -> tuple[str, Optional[str]]:
    """Dynamically fetch real project facts from SQLite DB based on current or prior turn."""
    detected_project = _detect_project_keyword(speech_text) or fallback_project

    facts_parts = []
    projects_to_fetch = [detected_project] if detected_project else [
        "UrbanNest Heights", "GreenVista", "SkyResidency", "LakeView Homes"
    ]
    for project_name in projects_to_fetch:
        facts = get_project_facts(project_name)
        if "error" in facts:
            continue
        proj = facts.get("project", {})
        units = facts.get("units_summary", [])
        pricing = facts.get("recent_pricing", [])

        avail_units = [u for u in units if u.get("status") == "AVAILABLE"]
        unit_desc = "; ".join([
            f"{u['unit_type']}: ₹{u['min_price']}L–₹{u['max_price']}L ({u['count']} units available)"
            for u in avail_units
        ])
        latest_price = pricing[0]["price"] if pricing else proj.get("base_price_lakh", "?")
        amenities = proj.get("amenities", "").replace(";", ", ")
        nearby = proj.get("nearby", "").replace(";", ", ")
        status = proj.get("status", "").replace("_", " ").title()

        facts_parts.append(
            f"Project: {proj['project_name']} | Location: {proj['location']}, Hyderabad"
            f" | Status: {status} | Possession: {proj.get('possession', 'TBD')}"
            f" | Current Base Price: ₹{latest_price}L"
            f" | Available Units: {unit_desc}"
            f" | Amenities: {amenities}"
            f" | Nearby: {nearby}"
        )

    return "\n".join(facts_parts), detected_project


def _resolve_valid_lead_id(lead_id: Optional[str]) -> str:
    """Ensure foreign-key valid lead_id when logging live Twilio calls."""
    with connect() as c:
        if lead_id:
            row = c.execute("SELECT lead_id FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
            if row:
                return row["lead_id"]
        fallback = c.execute("SELECT lead_id FROM leads ORDER BY lead_id LIMIT 1").fetchone()
        return fallback["lead_id"] if fallback else (lead_id or "UN-L0001")


def _load_or_init_live_session(call_sid: str, lead_id: Optional[str]) -> Dict[str, Any]:
    """Retrieve in-memory session for an active CallSid or restore from SQLite."""
    sid_key = call_sid or f"LOCAL-{lead_id or 'DEFAULT'}"
    if sid_key in _LIVE_CALL_SESSIONS:
        return _LIVE_CALL_SESSIONS[sid_key]

    valid_lead = _resolve_valid_lead_id(lead_id)
    attempt_id = f"LIVE-{sid_key[:14]}"
    turns: List[Dict[str, str]] = []
    saved_lang = "Telugu"
    saved_proj = None

    with connect() as c:
        row = c.execute(
            "SELECT transcript, language_used, project_name FROM call_outcomes WHERE attempt_id=?",
            (attempt_id,)
        ).fetchone()
        if row and row["transcript"]:
            for line in row["transcript"].splitlines():
                if line.startswith("ASSISTANT: "):
                    turns.append({"role": "assistant", "text": line[len("ASSISTANT: "):]})
                elif line.startswith("CUSTOMER: "):
                    turns.append({"role": "customer", "text": line[len("CUSTOMER: "):]})
            saved_lang = row["language_used"] or "Telugu"
            saved_proj = row["project_name"]

    session = {
        "call_sid": sid_key,
        "attempt_id": attempt_id,
        "lead_id": valid_lead,
        "turns": turns,
        "language": saved_lang,
        "last_project": saved_proj,
        "empty_count": 0,
    }
    _LIVE_CALL_SESSIONS[sid_key] = session
    return session


def _persist_live_session(session: Dict[str, Any], audio_fn: Optional[str] = None) -> None:
    """Persist every turn of a live Twilio phone call into SQLite call_outcomes & leads."""
    turns = session.get("turns", [])
    transcript = "\n".join([f"{t['role'].upper()}: {t['text']}" for t in turns])
    qual = extract_qualification_from_text(turns) if turns else Qualification(language_used=session.get("language", "Telugu"))
    attempt_id = session["attempt_id"]
    lead_id = session["lead_id"]
    project_name = qual.project_name or session.get("last_project")
    audio_path = str(STATIC_AUDIO_DIR / audio_fn) if audio_fn else None
    notes = f"TWILIO_LIVE:{session['call_sid']}"

    try:
        with connect() as c:
            existing = c.execute("SELECT 1 FROM call_outcomes WHERE attempt_id=?", (attempt_id,)).fetchone()
            if existing:
                c.execute('''
                UPDATE call_outcomes SET
                  status=?, interest=?, budget_min=?, budget_max=?,
                  preferred_location=?, bhk=?, purchase_timeline=?, project_name=?,
                  site_visit_requested=?, language_used=?, summary=?, transcript=?,
                  audio_path=COALESCE(?, audio_path), human_review_required=?, notes=?
                WHERE attempt_id=?
                ''', (
                    qual.status, qual.interest, qual.budget_min, qual.budget_max,
                    qual.preferred_location, qual.bhk, qual.purchase_timeline, project_name,
                    1 if qual.site_visit_requested else 0, session.get("language", qual.language_used),
                    qual.summary, transcript, audio_path, 1 if qual.human_review_required else 0,
                    notes, attempt_id
                ))
            else:
                c.execute('''
                INSERT INTO call_outcomes(
                  attempt_id, lead_id, status, interest, budget_min, budget_max,
                  preferred_location, bhk, purchase_timeline, project_name,
                  site_visit_requested, language_used, summary, transcript, audio_path,
                  human_review_required, notes
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ''', (
                    attempt_id, lead_id, qual.status, qual.interest, qual.budget_min, qual.budget_max,
                    qual.preferred_location, qual.bhk, qual.purchase_timeline, project_name,
                    1 if qual.site_visit_requested else 0, session.get("language", qual.language_used),
                    qual.summary, transcript, audio_path, 1 if qual.human_review_required else 0, notes
                ))
                c.execute(
                    "UPDATE leads SET call_attempts = COALESCE(call_attempts, 0) + 1 WHERE lead_id=?",
                    (lead_id,)
                )
                c.execute(
                    "INSERT INTO events(lead_id, event_type, details) VALUES(?,?,?)",
                    (lead_id, "LIVE_CALL_STARTED", f"{attempt_id}: {notes}")
                )

            is_dnd = (qual.status == "DO_NOT_CALL" or qual.interest == "DO_NOT_CALL")
            c.execute('''
            UPDATE leads SET
              lead_status = ?,
              interest_status = ?,
              suppressed = CASE WHEN ?=1 THEN 1 ELSE suppressed END,
              consent_status = CASE WHEN ?=1 THEN 'WITHDRAWN' ELSE consent_status END,
              do_not_call = CASE WHEN ?=1 THEN 1 ELSE do_not_call END,
              budget_min = COALESCE(?, budget_min),
              budget_max = COALESCE(?, budget_max),
              preferred_location = COALESCE(?, preferred_location),
              bhk = COALESCE(?, bhk),
              project_interest = COALESCE(?, project_interest),
              last_call_at = CURRENT_TIMESTAMP,
              updated_at = CURRENT_TIMESTAMP
            WHERE lead_id=?
            ''', (
                qual.status, qual.interest, 1 if is_dnd else 0, 1 if is_dnd else 0, 1 if is_dnd else 0,
                qual.budget_min, qual.budget_max, qual.preferred_location, qual.bhk, project_name, lead_id
            ))
            c.commit()
    except Exception as e:
        logger.warning("Failed persisting live session %s: %s", attempt_id, e)


def _twilio_gather_twiml(respond_url: str, play_or_say_tag: str, language: str = "Telugu") -> str:
    lang_norm = (language or "Telugu").lower()
    stt_lang = "en-IN" if lang_norm == "english" else ("hi-IN" if lang_norm == "hindi" else "te-IN")
    hints = (
        "UrbanNest Heights, GreenVista, SkyResidency, LakeView Homes, Kokapet, Narsingi, "
        "Tellapur, Miyapur, 2 BHK, 3 BHK, price, budget, site visit, Sunday, English, Telugu, crore, lakhs"
    )
    safe_respond = html.escape(respond_url, quote=True)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech" action="{safe_respond}" method="POST" timeout="4" speechTimeout="auto" actionOnEmptyResult="true" language="{stt_lang}" hints="{hints}">
        {play_or_say_tag}
    </Gather>
    <Redirect method="POST">{safe_respond}</Redirect>
</Response>"""


def _resolve_twilio_external_url(request: Request) -> tuple[str, str]:
    """
    Reconstruct the exact externally visible URL and base origin used by Twilio
    to sign X-Twilio-Signature, validating configured base URL or strict proxy headers.
    """
    parsed = urlsplit(str(request.url))
    scheme = parsed.scheme
    netloc = parsed.netloc
    path = parsed.path

    configured_base = (TWILIO_WEBHOOK_BASE_URL or "").strip().rstrip("/")
    if configured_base:
        base_parts = urlsplit(configured_base)
        if base_parts.scheme in ("http", "https") and base_parts.netloc:
            scheme = base_parts.scheme
            netloc = base_parts.netloc
            prefix = base_parts.path.rstrip("/")
            if prefix and not path.startswith(prefix + "/"):
                path = f"{prefix}{path}"
    elif _is_trusted_proxy_request(request):
        fwd_proto = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
        fwd_host = request.headers.get("X-Forwarded-Host", "").split(",")[0].strip()
        if fwd_proto in ("http", "https"):
            scheme = fwd_proto
        if fwd_host and _SAFE_HOST_RE.match(fwd_host):
            netloc = fwd_host

    full_url = urlunsplit((scheme, netloc, path, parsed.query, ""))
    base_prefix = ""
    if configured_base:
        base_prefix = urlsplit(configured_base).path.rstrip("/")
    base_origin = urlunsplit((scheme, netloc, base_prefix, "", "")).rstrip("/")
    return full_url, base_origin


async def _verify_twilio_webhook_request(request: Request) -> tuple[dict[str, str], str]:
    """
    Verify X-Twilio-Signature using Twilio's official RequestValidator before
    processing webhook parameters, sessions, or database writes.
    Never bypassed in simulation mode.
    """
    auth_token = (TWILIO_AUTH_TOKEN or "").strip()
    if not auth_token:
        raise HTTPException(
            503,
            "Twilio webhook verification is unavailable: TWILIO_AUTH_TOKEN is not configured.",
        )

    signature = request.headers.get("X-Twilio-Signature", "").strip()
    if not signature:
        logger.warning("Rejected Twilio webhook without X-Twilio-Signature on %s", request.url.path)
        raise HTTPException(403, "Missing X-Twilio-Signature header.")

    form_params: dict[str, str] = {}
    if request.method == "POST":
        raw_form = await request.form()
        form_params = {str(k): str(v) for k, v in raw_form.items()}

    external_url, base_origin = _resolve_twilio_external_url(request)

    from twilio.request_validator import RequestValidator

    validator = RequestValidator(auth_token)
    if not validator.validate(external_url, form_params, signature):
        logger.warning("Rejected invalid X-Twilio-Signature on %s", request.url.path)
        raise HTTPException(403, "Invalid Twilio webhook signature.")

    return form_params, base_origin


@app.get("/live-calls", dependencies=[Depends(require_operator_auth)])
def list_live_calls(limit: int = Query(default=10, ge=1, le=50)):
    """Fetch recent live Twilio PSTN calls and transcripts from SQLite."""
    with connect() as c:
        rows = c.execute('''
        SELECT attempt_id, lead_id, status, interest, preferred_location, bhk,
               budget_min, budget_max, project_name, language_used, summary,
               transcript, notes, created_at
        FROM call_outcomes
        WHERE attempt_id LIKE 'LIVE-%' OR notes LIKE 'TWILIO_LIVE:%'
        ORDER BY created_at DESC
        LIMIT ?
        ''', (limit,)).fetchall()
        return [dict(r) for r in rows]


@app.api_route("/twilio/voice", methods=["GET", "POST"])
async def twilio_voice_webhook(request: Request, lead_id: Optional[str] = "UN-L0001"):
    """Initial greeting when customer answers the phone call."""
    form_data, base = await _verify_twilio_webhook_request(request)
    call_sid = str(form_data.get("CallSid") or request.query_params.get("CallSid") or f"CALL-{lead_id}")
    logger.info("/twilio/voice called. Lead=%s CallSid=%s", lead_id, call_sid)

    greeting = "నమస్కారం అండీ! అర్బన్ నెస్ట్ ప్రాపర్టీస్ నుంచి ప్రియ మాట్లాడుతున్నాను. హైదరాబాద్ లో ఫ్లాట్ గురించి ఏమైనా వివరాలు కావాలా అండీ?"
    session = _load_or_init_live_session(call_sid, lead_id)
    if not session["turns"]:
        session["turns"].append({"role": "assistant", "text": greeting})

    respond_url = f"{base}/twilio/respond?lead_id={session['lead_id']}"

    audio_fn = synthesize_sarvam_telugu_audio(greeting)
    _persist_live_session(session, audio_fn=audio_fn)

    play_tag = (
        f'<Play>{html.escape(f"{base}/audio/{audio_fn}", quote=True)}</Play>'
        if audio_fn else
        f'<Say voice="Google.te-IN-Standard-A" language="te-IN">{html.escape(greeting)}</Say>'
    )
    twiml = _twilio_gather_twiml(respond_url, play_tag, language=session.get("language", "Telugu"))
    return Response(content=twiml, media_type="application/xml")


@app.api_route("/twilio/respond", methods=["GET", "POST"])
async def twilio_respond_webhook(request: Request, lead_id: Optional[str] = "UN-L0001"):
    """Handle customer speech with conversation memory, grounded DB facts, and live transcript logging."""
    form_data, base = await _verify_twilio_webhook_request(request)
    call_sid = str(form_data.get("CallSid") or request.query_params.get("CallSid") or f"CALL-{lead_id}")
    speech_result = str(form_data.get("SpeechResult") or request.query_params.get("SpeechResult") or "").strip()
    logger.info("/twilio/respond called. CallSid=%s SpeechResult=%r", call_sid, speech_result)

    session = _load_or_init_live_session(call_sid, lead_id)
    respond_url = f"{base}/twilio/respond?lead_id={session['lead_id']}"

    if not speech_result:
        session["empty_count"] = session.get("empty_count", 0) + 1
        lang = session.get("language", "Telugu")
        fallback_msg = (
            "Hello, I am still on the line. How may I help you?"
            if lang == "English" else
            "హలో అండీ, మీ మాట వినిపించలేదు. లైన్ లో ఉన్నారా?"
        )
        audio_fn = synthesize_sarvam_telugu_audio(fallback_msg)
        play_tag = (
            f'<Play>{html.escape(f"{base}/audio/{audio_fn}", quote=True)}</Play>'
            if audio_fn else
            f'<Say voice="Google.te-IN-Standard-A" language="te-IN">{html.escape(fallback_msg)}</Say>'
        )
        twiml = _twilio_gather_twiml(respond_url, play_tag, language=lang)
        return Response(content=twiml, media_type="application/xml")

    session["empty_count"] = 0

    # 1. Detect or persist active language preference
    detected_lang = detect_language(speech_result)
    if any(k in speech_result.lower() for k in ["ఇంగ్లీష్", "ఇంగ్లీషు", "english", "telugu", "తెలుగు", "hindi", "హిందీ"]):
        session["language"] = detected_lang
    elif session.get("language") == "English" and not any("\u0C00" <= c <= "\u0C7F" for c in speech_result):
        detected_lang = "English"
    lang = detected_lang or session.get("language", "Telugu")

    # 2. Dynamically fetch grounded SQLite DB facts using current + prior turn project context
    facts_str, detected_proj = _build_dynamic_facts(speech_result, fallback_project=session.get("last_project"))
    if detected_proj:
        session["last_project"] = detected_proj

    # 3. Generate quick, humanized AI reply WITH conversation history
    prior_turns = list(session["turns"])
    agent_reply = llm_reply(speech_result, facts_str, lang, history=prior_turns)
    logger.info("Generated agent reply (%s): %r", lang, agent_reply)

    # 4. Append turns & persist live transcript + CRM qualification to SQLite
    session["turns"].append({"role": "customer", "text": speech_result})
    session["turns"].append({"role": "assistant", "text": agent_reply})

    audio_fn = synthesize_sarvam_telugu_audio(agent_reply)
    _persist_live_session(session, audio_fn=audio_fn)

    play_tag = (
        f'<Play>{html.escape(f"{base}/audio/{audio_fn}", quote=True)}</Play>'
        if audio_fn else
        f'<Say voice="Google.te-IN-Standard-A" language="te-IN">{html.escape(agent_reply)}</Say>'
    )
    twiml = _twilio_gather_twiml(respond_url, play_tag, language=lang)
    return Response(content=twiml, media_type="application/xml")


# ==============================================================================
# READ-ONLY OPERATIONAL ENDPOINTS FOR REACT SAAS FRONTEND
# ==============================================================================

@app.get("/outcomes", dependencies=[Depends(require_operator_auth)])
def list_call_outcomes(limit: int = Query(default=50, ge=1, le=200)):
    """Read-only list of recent call outcomes across all leads."""
    with connect() as c:
        rows = c.execute('''
        SELECT o.attempt_id, o.lead_id, l.name AS lead_name, o.status, o.interest,
               o.budget_min, o.budget_max, o.preferred_location, o.bhk,
               o.purchase_timeline, o.project_name, o.site_visit_requested,
               o.site_visit_date, o.callback_at, o.language_used, o.summary,
               o.transcript, o.audio_path, o.human_review_required, o.notes, o.created_at
        FROM call_outcomes o
        LEFT JOIN leads l ON l.lead_id = o.lead_id
        ORDER BY o.created_at DESC
        LIMIT ?
        ''', (limit,)).fetchall()
        return [dict(r) for r in rows]


@app.get("/audit", dependencies=[Depends(require_operator_auth)])
def get_audit_logs(limit: int = Query(default=30, ge=1, le=100)):
    """Read-only audit dataset: CRM events, ingestion history, and quarantined rows."""
    with connect() as c:
        events = [dict(r) for r in c.execute(
            "SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]
        ingestion_events = [dict(r) for r in c.execute(
            "SELECT * FROM ingestion_events ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]
        rejected_rows = [dict(r) for r in c.execute(
            "SELECT * FROM rejected_rows ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]
        return {
            "events": events,
            "ingestion_events": ingestion_events,
            "rejected_rows": rejected_rows,
        }


@app.get("/brochures/search", dependencies=[Depends(require_operator_auth)])
def search_property_brochures(q: str = Query(..., min_length=1), limit: int = Query(default=4, ge=1, le=10)):
    """Read-only semantic search over indexed UrbanNest PDF brochures."""
    try:
        results = search_brochures(q, limit=limit)
        return {"query": q, "results": results}
    except Exception as e:
        raise HTTPException(500, f"Brochure search failed: {e}")


@app.get("/system/status", dependencies=[Depends(require_operator_auth)])
def get_system_status():
    """Live operational health checks across SQLite, Ollama, Qdrant, STT, TTS, and Telephony (no secrets)."""
    import importlib.util

    # 1. SQLite check
    sqlite_info: Dict[str, Any] = {"status": "Disconnected", "counts": {}}
    try:
        with connect() as c:
            sqlite_info["status"] = "Connected"
            for tbl in ("leads", "call_outcomes", "events", "projects", "property_units", "ingestion_events", "rejected_rows"):
                sqlite_info["counts"][tbl] = c.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    except Exception as e:
        sqlite_info["error"] = str(e)

    # 2. Ollama check
    ollama_info: Dict[str, Any] = {
        "status": "Disconnected",
        "base_url": OLLAMA_BASE_URL,
        "configured_model": OLLAMA_MODEL,
        "model_available": False,
        "available_models": [],
    }
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=1.5)
        if r.status_code == 200:
            models = [m.get("name", "") for m in r.json().get("models", [])]
            ollama_info["status"] = "Connected"
            ollama_info["available_models"] = models
            ollama_info["model_available"] = any(OLLAMA_MODEL in m for m in models)
    except Exception:
        pass

    # 3. Qdrant Knowledge Base check (always close client cleanly)
    qdrant_info: Dict[str, Any] = {"status": "Unavailable", "collection": "urbannest_brochures", "points_count": 0}
    qc = None
    try:
        from qdrant_client import QdrantClient
        qc = QdrantClient(path=str(QDRANT_PATH))
        cols = [col.name for col in qc.get_collections().collections]
        if "urbannest_brochures" in cols:
            info = qc.get_collection("urbannest_brochures")
            qdrant_info["status"] = "Connected"
            qdrant_info["points_count"] = info.points_count or 0
        else:
            qdrant_info["status"] = "Configured"
    except Exception:
        pass
    finally:
        if qc is not None:
            try:
                qc.close()
            except Exception:
                pass

    # 4. STT / TTS / Telephony checks (distinguishing configuration vs connectivity)
    faster_whisper_installed = importlib.util.find_spec("faster_whisper") is not None
    gtts_installed = importlib.util.find_spec("gtts") is not None
    sarvam_configured = bool(SARVAM_API_KEY)
    twilio_creds_ok = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER)

    if LIVE_DIAL_ALLOWED and twilio_creds_ok:
        telephony_status = "Live Dial Enabled"
    elif LIVE_DIAL_ALLOWED and not twilio_creds_ok:
        telephony_status = "Not Configured"
    else:
        telephony_status = "Simulation Mode"

    return {
        "backend": {"status": "Connected", "mode": "Live Dial Enabled" if LIVE_DIAL_ALLOWED else "Simulation Mode"},
        "database": sqlite_info,
        "ollama": ollama_info,
        "cloud_llm": {
            "sarvam_configured": sarvam_configured,
            "groq_configured": bool(GROQ_API_KEY),
            "status": "Configured" if GROQ_API_KEY else "Not Configured",
        },
        "stt": {
            "engine": "Faster-Whisper (CPU) + Twilio STT" if faster_whisper_installed else "Twilio Speech Recognition",
            "status": "Available" if faster_whisper_installed else ("Configured" if twilio_creds_ok else "Unavailable"),
            "languages": ["te-IN", "en-IN", "hi-IN"],
        },
        "tts": {
            "provider": "Simulator: gTTS (Google TTS) · Telephony: Sarvam Bulbul v3" if sarvam_configured else ("gTTS (Google TTS)" if gtts_installed else "Unavailable"),
            "status": "Available" if gtts_installed else ("Configured" if sarvam_configured else "Unavailable"),
            "voice": "Simulator: gTTS · Telephony: kavitha (1.18x)" if sarvam_configured else "Google TTS",
        },
        "simulator_tts": {
            "provider": "gTTS (Google Text-to-Speech)",
            "status": "Available" if gtts_installed else "Unavailable",
        },
        "telephony_tts": {
            "provider": "Sarvam Bulbul v3",
            "status": "Configured" if sarvam_configured else "Not Configured",
            "voice": "kavitha (1.18x)" if sarvam_configured else "Not Configured",
        },
        "telephony": {
            "provider": "Twilio PSTN",
            "status": telephony_status,
            "live_dial_allowed": LIVE_DIAL_ALLOWED,
            "credentials_configured": twilio_creds_ok,
            "caller_id_configured": bool(TWILIO_PHONE_NUMBER),
        },
        "consent_policy": {
            "max_age_days": CONSENT_MAX_AGE_DAYS,
            "policy_note": "UrbanNest application policy default; requires business/compliance approval.",
        },
        "knowledge_base": qdrant_info,
    }
