from typing import Dict, Any, Optional
from datetime import datetime
from .db import connect
from .property import get_project_facts, search_brochures, check_property_availability
from .config import DB_PATH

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
