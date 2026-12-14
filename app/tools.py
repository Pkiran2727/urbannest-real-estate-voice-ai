import re
from typing import Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from .db import connect
from .property import get_project_facts, search_brochures, check_property_availability
from . import config

STRICT_E164_RE = re.compile(r"^\+[1-9]\d{7,14}$")

APPROVED_VOICE_CONSENT_PURPOSES = frozenset({
    "property_sales_call",
    "real_estate_enquiry_callback",
    "real_estate_sales_call",
    "property_enquiry_follow_up",
    "property_consultation_call",
    "voice_sales_follow_up",
    "outbound_voice_enquiry",
})

# Unambiguous full ISO-8601 timestamp with explicit timezone designator (Z or +/-HH:MM / +/-HHMM).
# Rejects date-only strings and naive timestamps without an explicit timezone offset.
ISO_TZ_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):?[0-5]\d)$"
)


def _normalize_e164(phone: Optional[str]) -> str:
    """Strip formatting characters while preserving leading '+' for strict E.164 validation."""
    if not phone:
        return ""
    return re.sub(r"[\s\-()]+", "", str(phone).strip())


def _is_strict_e164(phone: str) -> bool:
    return bool(phone) and not phone.upper().startswith("TEST-NUM") and bool(STRICT_E164_RE.match(phone))


def _parse_consent_timestamp(raw_ts: str) -> Optional[datetime]:
    """
    Parse a full ISO-8601 timestamp with an explicit timezone designator
    (Z or +/-HH:MM / +/-HHMM) into a UTC-aware datetime.
    Returns None for date-only, naive, or malformed timestamps.
    """
    s = (raw_ts or "").strip()
    if not s or not ISO_TZ_TIMESTAMP_RE.match(s):
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)

def tool_get_property_details(project_name: str) -> Dict[str, Any]:
    """Retrieve verified project facts, floor plans, and prices from SQLite."""
    return get_project_facts(project_name)

def tool_search_property_documents(query: str, limit: int = 3) -> list[Dict[str, Any]]:
    """Search unstructured project brochures and PDF amenities from Qdrant vector store."""
    return search_brochures(query, limit=limit)

def tool_check_property_availability(project_name: str, bhk: Optional[str] = None) -> Dict[str, Any]:
    """Check unit availability for a project and configuration from SQLite ground truth."""
    return check_property_availability(project_name, bhk)

def tool_check_eligibility(lead_id: str, db_path: Optional[str] = None) -> Dict[str, Any]:
    """Deterministic gate checking consent status, suppression flag, and synthetic status."""
    with connect(db_path) as c:
        row = c.execute('''
        SELECT lead_id, name, phone_number, consent_status, suppressed, is_synthetic, live_dial_allowed, do_not_call
        FROM leads WHERE lead_id=?
        ''', (lead_id,)).fetchone()
        if not row:
            return {"eligible": False, "reason": "lead_not_found", "live_dial_allowed": False}
        d = dict(row)
        is_ok = (d["consent_status"] == "GRANTED" and d["suppressed"] == 0 and d["do_not_call"] == 0 and d["is_synthetic"] == 1)
        reason = "simulation_permitted" if is_ok else "consent_or_suppression_gate"
        if d["suppressed"] == 1 or d["do_not_call"] == 1:
            reason = "suppressed_or_dnd"
        elif d["consent_status"] != "GRANTED":
            reason = f"consent_{d['consent_status'].lower()}"
        return {
            "eligible": is_ok,
            "reason": reason,
            "lead": d,
            "live_dial_allowed": False
        }


def tool_check_live_dial_eligibility(
    lead_id: str,
    target_number: Optional[str] = None,
    db_path: Optional[str] = None,
    global_live_dial_allowed: Optional[bool] = None,
    credentials_configured: Optional[bool] = None,
    consent_max_age_days: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Strict fail-closed server-side safety gate for live PSTN dialing.
    Enforces: global flag, telecom creds, non-synthetic lead, DND/suppression,
    GRANTED consent with valid non-future timestamp & approved voice purpose,
    lead-level live_dial_allowed=1, strict E.164, and exact DB phone number match.
    """
    live_global = config.LIVE_DIAL_ALLOWED if global_live_dial_allowed is None else bool(global_live_dial_allowed)
    if not live_global:
        return {"eligible": False, "status_label": "Blocked — Live Dial Disabled", "reason": "Live dialing is disabled globally (LIVE_DIAL_ALLOWED=false)."}

    creds_ok = (
        bool(config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and config.TWILIO_PHONE_NUMBER)
        if credentials_configured is None else bool(credentials_configured)
    )
    if not creds_ok:
        return {"eligible": False, "status_label": "Blocked — Telecom Credentials Missing", "reason": "Required Twilio credentials are not configured."}

    with connect(db_path) as c:
        row = c.execute('''
        SELECT lead_id, name, phone_number, consent_status, consent_source,
               consent_timestamp, consent_purpose, suppressed, is_synthetic,
               live_dial_allowed, do_not_call
        FROM leads WHERE lead_id=?
        ''', (lead_id,)).fetchone()
        if not row:
            return {"eligible": False, "status_label": "Blocked — Unknown Lead", "reason": f"Lead '{lead_id}' not found."}
        d = dict(row)

    if d.get("is_synthetic") != 0:
        return {"eligible": False, "status_label": "Blocked — Synthetic Record", "reason": "Synthetic records (is_synthetic=1) are strictly prohibited from live dialing.", "lead": d}

    if d.get("suppressed") == 1 or d.get("do_not_call") == 1:
        return {"eligible": False, "status_label": "Blocked — DND", "reason": "Lead is suppressed or marked Do-Not-Call (DND).", "lead": d}

    if d.get("consent_status") != "GRANTED":
        return {"eligible": False, "status_label": "Blocked — Consent", "reason": f"Explicit consent not granted (consent_status={d.get('consent_status')}).", "lead": d}

    c_src = (d.get("consent_source") or "").strip()
    c_ts_raw = (d.get("consent_timestamp") or "").strip()
    c_purp_raw = (d.get("consent_purpose") or "").strip()
    if not c_src or not c_ts_raw or not c_purp_raw:
        return {"eligible": False, "status_label": "Blocked — Consent", "reason": "Consent evidence fields (source, timestamp, purpose) are missing.", "lead": d}

    parsed_ts = _parse_consent_timestamp(c_ts_raw)
    now_utc = datetime.now(timezone.utc)
    max_age_days = config.CONSENT_MAX_AGE_DAYS if consent_max_age_days is None else int(consent_max_age_days)
    if parsed_ts is None:
        return {"eligible": False, "status_label": "Blocked — Consent", "reason": "Consent timestamp must be a full ISO-8601 timestamp with explicit timezone (e.g. Z or +05:30).", "lead": d}
    if parsed_ts > now_utc + timedelta(minutes=1):
        return {"eligible": False, "status_label": "Blocked — Consent", "reason": "Consent timestamp cannot be in the future.", "lead": d}
    if max_age_days <= 0 or (now_utc - parsed_ts) > timedelta(days=max_age_days):
        return {"eligible": False, "status_label": "Blocked — Consent", "reason": f"Consent timestamp is older than the configured {max_age_days}-day UrbanNest policy window.", "lead": d}

    norm_purpose = re.sub(r"[\s\-]+", "_", c_purp_raw.lower())
    if norm_purpose not in APPROVED_VOICE_CONSENT_PURPOSES:
        return {
            "eligible": False,
            "status_label": "Blocked — Consent",
            "reason": f"Consent purpose '{c_purp_raw}' does not explicitly authorize outbound voice calling.",
            "lead": d,
        }

    if d.get("live_dial_allowed") != 1:
        return {"eligible": False, "status_label": "Blocked — Live Dial Disabled", "reason": "Lead-level live_dial_allowed flag is not enabled (live_dial_allowed != 1).", "lead": d}

    stored_phone = _normalize_e164(d.get("phone_number"))
    if not _is_strict_e164(stored_phone):
        return {"eligible": False, "status_label": "Blocked — Invalid Phone", "reason": "Stored lead phone number is not a valid strict E.164 number (+ followed by 8-15 digits).", "lead": d}

    if target_number is not None and str(target_number).strip() != "":
        req_phone = _normalize_e164(target_number)
        if not _is_strict_e164(req_phone):
            return {"eligible": False, "status_label": "Blocked — Invalid Phone", "reason": "Target phone number must be strict E.164 (+ followed by 8-15 digits).", "lead": d}
        if req_phone != stored_phone:
            return {"eligible": False, "status_label": "Blocked — Number Mismatch", "reason": "Requested target number does not match the selected lead's verified phone number.", "lead": d}

    return {"eligible": True, "status_label": "Eligible for Live Calling", "reason": "All live-dial safety gates passed.", "lead": d, "target_number": stored_phone}

def tool_save_customer_requirements(lead_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    """Save customer preferences and requirements into CRM."""
    allowed = {
        "budget_min", "budget_max", "budget_range", "preferred_location",
        "bhk", "purchase_timeline", "project_interest", "preferred_language"
    }
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        return {"updated": False, "reason": "no_valid_fields"}
    with connect() as c:
        if not c.execute("SELECT 1 FROM leads WHERE lead_id=?", (lead_id,)).fetchone():
            return {"updated": False, "reason": "lead_not_found"}
        set_clauses = [f"{k}=?" for k in updates.keys()]
        sql = f"UPDATE leads SET {', '.join(set_clauses)} WHERE lead_id=?"
        c.execute(sql, [*updates.values(), lead_id])
        c.execute("INSERT INTO events(lead_id, event_type, details) VALUES(?,?,?)",
                  (lead_id, "REQUIREMENTS_SAVED", str(list(updates.keys()))))
        c.commit()
    return {"updated": True, "fields": list(updates.keys())}

def tool_schedule_callback(lead_id: str, callback_time: str, notes: str = "") -> Dict[str, Any]:
    """Schedule a callback for a lead."""
    with connect() as c:
        c.execute("UPDATE leads SET lead_status='CALLBACK', follow_up_date=?, notes=? WHERE lead_id=?",
                  (callback_time, f"Callback scheduled: {notes}", lead_id))
        c.execute("INSERT INTO events(lead_id, event_type, details) VALUES(?,?,?)",
                  (lead_id, "CALLBACK_SCHEDULED", f"Time: {callback_time}"))
        c.commit()
    return {"scheduled": True, "lead_id": lead_id, "callback_time": callback_time}

def tool_request_human_handoff(lead_id: str, reason: str) -> Dict[str, Any]:
    """Escalate lead to human sales specialist."""
    with connect() as c:
        c.execute("UPDATE leads SET lead_status='HUMAN_HANDOFF', notes=? WHERE lead_id=?",
                  (f"Human handoff: {reason}", lead_id))
        c.execute("INSERT INTO events(lead_id, event_type, details) VALUES(?,?,?)",
                  (lead_id, "HUMAN_HANDOFF", reason))
        c.commit()
    return {"escalated": True, "lead_id": lead_id, "reason": reason}
