import re
import uuid
from typing import Optional, Literal, Dict, Any, List
from pydantic import BaseModel, Field
from .db import connect

class Qualification(BaseModel):
    status: Literal["COMPLETED", "CALLBACK", "NOT_INTERESTED", "DO_NOT_CALL", "HUMAN_HANDOFF", "NO_ANSWER", "FAILED"] = "COMPLETED"
    interest: Literal["HOT", "WARM", "COLD", "CALLBACK", "NOT_INTERESTED", "DO_NOT_CALL", "HUMAN_HANDOFF", "UNKNOWN"] = "UNKNOWN"
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_location: Optional[str] = None
    bhk: Optional[str] = None
    purchase_timeline: Optional[str] = None
    project_name: Optional[str] = None
    site_visit_requested: bool = False
    site_visit_date: Optional[str] = None
    callback_at: Optional[str] = None
    language_used: Optional[str] = "Telugu"
    summary: str = ""
    transcript: str = ""
    audio_path: Optional[str] = None
    human_review_required: bool = False
    notes: Optional[str] = ""

def _extract_customer_text(transcript_or_turns: Any) -> tuple[str, str]:
    """Return (full_transcript, customer_only_text) so AI replies don't pollute customer intent."""
    if isinstance(transcript_or_turns, list):
        full_text = "\n".join([f"{t.get('role', 'user')}: {t.get('text', '')}" for t in transcript_or_turns])
        cust_lines = [t.get("text", "") for t in transcript_or_turns if (t.get("role") or "").lower() in ("customer", "user")]
        cust_text = "\n".join(cust_lines) if cust_lines else full_text
        return full_text, cust_text

    full_text = str(transcript_or_turns)
    cust_lines = [
        line.split(":", 1)[1].strip()
        for line in full_text.splitlines()
        if line.strip().lower().startswith(("customer:", "user:"))
    ]
    cust_text = "\n".join(cust_lines) if cust_lines else full_text
    return full_text, cust_text


def extract_qualification_from_text(transcript_or_turns: Any) -> Qualification:
    """Analyze customer utterances to extract structured requirements and qualify lead."""
    text, cust_text = _extract_customer_text(transcript_or_turns)
    t = cust_text.lower()

    # DND Check (highest priority — English, Telugu, Hindi)
    dnd_signals = [
        "stop calling", "don't call", "do not call", "remove my number",
        "call cheyyakandi", "malli call cheyoddu", "disconnect", "block", "never call",
        "కాల్స్ చేయకండి", "కాల్ చేయకండి", "కాల్ చేయొద్దు", "కాల్స్ చేయవద్దు",
        "ఫోన్ చేయొద్దు", "నంబర్ తీసేయండి", "నంబర్ డిలీట్", "డీఎన్డీ", "మళ్ళీ కాల్ చేయకండి",
        "फोन मत करो", "कॉल मत करना", "नंबर हटाओ"
    ]
    if any(s in t for s in dnd_signals):
        return Qualification(
            status="DO_NOT_CALL",
            interest="DO_NOT_CALL",
            summary="Customer requested Do Not Call (opted out). Immediate suppression applied.",
            transcript=text,
            human_review_required=False
        )

    # Callback Check (English, Telugu, Hindi)
    callback_signals = [
        "call later", "call me later", "busy now", "malli call cheyyandi",
        "tarvatha matladatha", "call back", "call at", "ping me later",
        "తర్వాత కాల్", "మళ్ళీ కాల్", "బిజీగా ఉన్నాను", "మీటింగ్‌లో", "రేపు కాల్",
        "बाद में कॉल", "कल कॉल"
    ]
    is_callback = any(s in t for s in callback_signals)

    # Rental-only detection (UrbanNest only sells flats/villas)
    is_rental_only = any(s in t for s in ["rent", "rental", "రెంట్", "అద్దె", "किराया"]) and not any(
        b in t for b in ["buy", "purchase", "కొనుక్కో", "కొనాలి", "flat", "villa", "3 bhk", "2 bhk"]
    )

    # Not interested
    not_interested_signals = [
        "not interested", "vaddu", "avasaram ledu", "no interest",
        "drop it", "not looking", "ఆసక్తి లేదు", "అవసరం లేదు", "వద్దు"
    ]
    is_not_interested = (any(s in t for s in not_interested_signals) or is_rental_only) and not is_callback

    # Location extraction (uniform mapping across English + Telugu + Hindi)
    location_aliases = {
        "Kokapet": ["kokapet", "కోకాపేట్", "కోకాపేట", "कोकापेट"],
        "Narsingi": ["narsingi", "నార్సింగి", "నార్సింగీ", "नारसिंगी"],
        "Tellapur": ["tellapur", "తెల్లాపూర్", "తెల్లపూర్", "तेल्लापुर"],
        "Miyapur": ["miyapur", "మియాపూర్", "मियापुर"],
        "Mokila": ["mokila", "మోకిల", "మోకిలా", "मोकिला"],
        "Gachibowli": ["gachibowli", "గచ్చిబౌలి", "गच्चीबौली"],
        "Hitec City": ["hitec city", "హైటెక్ సిటీ"],
        "Financial District": ["financial district", "ఫైనాన్షియల్ డిస్ట్రిక్ట్"],
    }
    pref_loc = None
    for canonical_loc, aliases in location_aliases.items():
        if any(alias in t for alias in aliases):
            pref_loc = canonical_loc
            break

    # BHK extraction
    bhk = None
    if any(k in t for k in ["3 bhk", "3bhk", "three bhk", "3 బిహెచ్", "3 బీహెచ్", "3bhk"]):
        bhk = "3 BHK"
    elif any(k in t for k in ["2 bhk", "2bhk", "two bhk", "2 బిహెచ్", "2 బీహెచ్"]):
        bhk = "2 BHK"
    elif any(k in t for k in ["villa", "villas", "విల్లా", "విల్లాస్"]):
        bhk = "Villa"

    # Project extraction
    project_aliases = {
        "UrbanNest Heights": ["urbannest heights", "urban nest heights", "అర్బన్ నెస్ట్ హైట్స్", "అర్బన్‌నెస్ట్ హైట్స్"],
        "GreenVista": ["greenvista", "green vista", "గ్రీన్ విస్టా", "గ్రీన్విస్టా"],
        "SkyResidency": ["skyresidency", "sky residency", "స్కై రెసిడెన్సీ"],
        "LakeView Homes": ["lakeview homes", "lake view homes", "లేక్ వ్యూ"],
        "RoyalVillas": ["royalvillas", "royal villas", "రాయల్ విల్లాస్"],
        "MetroSquare": ["metrosquare", "metro square", "మెట్రో స్క్వేర్"],
    }
    project_name = None
    for canonical_proj, aliases in project_aliases.items():
        if any(alias in t for alias in aliases):
            project_name = canonical_proj
            break

    # Budget extraction (supports '1 కోటి', '80 లక్షలు', '1 Cr', '80L')
    budget_min = None
    budget_max = None
    cr_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:cr|crore|crores|కోటి|కోట్లు|करोड़)", t)
    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|lacs|లక్షలు|లక్షల|లాక్స్|लाख|l\b)", t)
    if cr_match:
        val = float(cr_match.group(1)) * 100.0
        budget_min = val * 0.9
        budget_max = val * 1.1
    elif lakh_match:
        val = float(lakh_match.group(1))
        budget_min = val * 0.95
        budget_max = val * 1.15

    # Site visit
    site_visit = any(s in t for s in [
        "site visit", "visit", "choostham", "weekend", "sunday", "saturday", "tomorrow", "ravalanukuntunna",
        "సైట్ విజిట్", "విజిట్", "ఆదివారం", "శనివారం", "వారాంతంలో", "వస్తాను", "చూస్తాను", "साइट विजिट"
    ])

    # Timeline
    timeline = None
    if any(s in t for s in ["immediate", "ready to move", "this month", "ventane", "వెంటనే", "రెడీ టు మూవ్", "ఈ నెలలో"]):
        timeline = "Immediate (Ready to move)"
    elif any(s in t for s in ["3 months", "6 months", "next year", "2027", "2028", "వచ్చే ఏడాది", "ఆరు నెలల్లో"]):
        timeline = "3 to 6 months"

    # Human Handoff
    human_signals = [
        "speak to manager", "human agent", "sales person", "legal dispute", "loan problem", "discount negotiate",
        "మేనేజర్‌తో", "మేనేజర్", "మనిషితో మాట్లాడాలి", "సీనియర్ అడ్వైజర్"
    ]
    is_human = any(s in t for s in human_signals)

    # Determine Interest
    if is_human:
        status = "HUMAN_HANDOFF"
        interest = "HUMAN_HANDOFF"
    elif is_callback:
        status = "CALLBACK"
        interest = "CALLBACK"
    elif is_not_interested:
        status = "NOT_INTERESTED"
        interest = "NOT_INTERESTED"
    elif site_visit or (pref_loc and bhk and (budget_min or timeline)):
        status = "COMPLETED"
        interest = "HOT"
    elif pref_loc or bhk or budget_min or project_name:
        status = "COMPLETED"
        interest = "WARM"
    else:
        status = "COMPLETED"
        interest = "COLD"

    # Language detection
    lang = "Telugu"
    if any(c in text for c in "అఆఇఈఉఊఋఎఏఐఒఓఔకఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరలవశషసహళక్షఱ") or "telugu" in t:
        lang = "Telugu"
    elif "hindi" in t or any(c in text for c in "अआइईउऊऋएऐओऔकखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"):
        lang = "Hindi"
    else:
        lang = "English"

    summary = f"Identified interest: {interest}. Location: {pref_loc or 'Open'}, BHK: {bhk or 'Open'}, Budget: {f'{budget_min:.0f}-{budget_max:.0f}L' if budget_min else 'Not shared'}."
    if is_rental_only:
        summary += " Customer is looking for rental properties (Sales inventory only)."
    if site_visit:
        summary += " Requested site visit."

    return Qualification(
        status=status,
        interest=interest,
        budget_min=budget_min,
        budget_max=budget_max,
        preferred_location=pref_loc,
        bhk=bhk,
        purchase_timeline=timeline,
        project_name=project_name,
        site_visit_requested=site_visit,
        language_used=lang,
        summary=summary,
        transcript=text,
        human_review_required=(status in ("HUMAN_HANDOFF", "DO_NOT_CALL"))
    )

def save_outcome(lead_id: str, result: Qualification, db_path=None) -> Dict[str, Any]:
    attempt_id = f"CALL-{uuid.uuid4().hex[:8].upper()}"
    data = result.model_dump()
    with connect(db_path) as c:
        lead = c.execute("SELECT lead_id, consent_status, call_attempts FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        if not lead:
            raise ValueError(f"Unknown lead_id: {lead_id}")

        c.execute('''
        INSERT INTO call_outcomes(
          attempt_id, lead_id, status, interest, budget_min, budget_max,
          preferred_location, bhk, purchase_timeline, project_name,
          site_visit_requested, site_visit_date, callback_at, language_used,
          summary, transcript, audio_path, human_review_required, notes
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            attempt_id, lead_id, data["status"], data["interest"],
            data["budget_min"], data["budget_max"], data["preferred_location"],
            data["bhk"], data["purchase_timeline"], data["project_name"],
            1 if data["site_visit_requested"] else 0, data["site_visit_date"],
            data["callback_at"], data["language_used"], data["summary"],
            data["transcript"], data["audio_path"], 1 if data["human_review_required"] else 0,
            data["notes"]
        ))

        # Update lead
        is_dnd = (data["status"] == "DO_NOT_CALL" or data["interest"] == "DO_NOT_CALL")
        attempts = (lead["call_attempts"] or 0) + 1
        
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
          call_attempts = ?,
          last_call_at = CURRENT_TIMESTAMP,
          updated_at = CURRENT_TIMESTAMP
        WHERE lead_id=?
        ''', (
            data["status"], data["interest"], 1 if is_dnd else 0, 1 if is_dnd else 0, 1 if is_dnd else 0,
            data["budget_min"], data["budget_max"], data["preferred_location"], data["bhk"],
            data["project_name"], attempts, lead_id
        ))

        c.execute('''
        INSERT INTO events(lead_id, event_type, details)
        VALUES(?,?,?)
        ''', (lead_id, "CALL_OUTCOME", f"{attempt_id}: {data['status']} ({data['interest']})"))
        c.commit()

    return {
        "attempt_id": attempt_id,
        "lead_id": lead_id,
        "status": data["status"],
        "interest": data["interest"],
        "saved": True
    }
