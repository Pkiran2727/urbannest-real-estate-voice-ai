import json
import re
from pathlib import Path
from typing import Optional, Dict, Any, List
import pandas as pd
from .db import connect, init_db
from .config import DB_PATH, DATA_DIR

ALIASES = {
    "lead_id": ["lead_id", "Lead ID", "Lead_ID", "Customer ID", "customer_id"],
    "name": ["customer_name", "name", "Name", "Customer Name", "Full Name"],
    "phone_number": ["phone_number", "Phone Number", "Mobile", "Phone"],
    "phone_type": ["phone_type", "Phone Type"],
    "email": ["email", "Email"],
    "project_interest": ["preferred_project", "project_interest", "Project Interest", "Project", "Interested Project"],
    "preferred_location": ["preferred_location", "Preferred Location", "Location"],
    "budget_range": ["budget_range", "Budget Range"],
    "budget_min": ["budget_min", "Budget Min", "Min Budget"],
    "budget_max": ["budget_max", "Budget Max", "Max Budget"],
    "bhk": ["property_type", "bhk", "BHK", "Configuration"],
    "preferred_language": ["preferred_language", "Preferred Language", "Language"],
    "purchase_timeline": ["purchase_timeline", "Purchase Timeline", "Timeline"],
    "lead_source": ["lead_source", "Lead Source", "Source"],
    "enquiry_date": ["enquiry_date", "Enquiry Date"],
    "consent_status": ["consent_status", "Consent Status", "Consent"],
    "consent_source": ["consent_source", "Consent Source"],
    "consent_timestamp": ["consent_timestamp", "Consent Timestamp"],
    "consent_purpose": ["consent_purpose", "Consent Purpose"],
    "do_not_call": ["do_not_call", "Do Not Call", "DND"],
    "is_synthetic": ["is_synthetic", "Is Synthetic"],
    "live_dial_allowed": ["live_dial_allowed", "Live Dial Allowed"],
    "call_status": ["call_status", "Call Status"],
    "call_attempts": ["call_attempts", "Call Attempts"],
    "interest_status": ["interest_status", "Interest Status"]
}

def norm_str(v: Any) -> str:
    s = str(v or "").strip()
    return s

def norm_upper(v: Any) -> str:
    s = str(v or "").strip().upper()
    return s

def parse_budget_lakhs(val: Any) -> Optional[float]:
    if val is None or pd.isna(val):
        return None
    s = str(val).strip().replace(",", "").replace("₹", "").lower()
    if not s or s == "nan":
        return None
    try:
        return float(s)
    except Exception:
        pass
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if nums:
        n = float(nums[0])
        if "crore" in s or "cr" in s:
            return n * 100.0
        return n
    return None

def parse_budget_range(range_str: str) -> tuple[Optional[float], Optional[float]]:
    if not range_str or pd.isna(range_str):
        return None, None
    s = str(range_str).strip().replace(",", "").replace("₹", "").lower()
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if not nums:
        return None, None
    is_crore = "crore" in s or "cr" in s
    mult = 100.0 if is_crore else 1.0
    if len(nums) == 1:
        val = float(nums[0]) * mult
        return val, val
    val1 = float(nums[0]) * mult
    val2 = float(nums[1]) * mult
    return min(val1, val2), max(val1, val2)

def ingest_file(path: Path, db_path: Optional[Path] = None) -> Dict[str, Any]:
    if db_path is None:
        db_path = DB_PATH
    db_path = Path(db_path)
    init_db(db_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str).fillna("")
    else:
        df = pd.read_csv(path, dtype=str).fillna("")

    mapped = {}
    for target, aliases in ALIASES.items():
        for a in aliases:
            if a in df.columns:
                mapped[target] = a
                break

    if "lead_id" not in mapped:
        raise ValueError(f"No lead_id column found in {path.name}. Available columns: {list(df.columns)}")

    inserted = 0
    updated = 0
    rejected = 0

    with connect(db_path) as c:
        for idx, row in df.iterrows():
            raw_dict = {k: str(row[v]).strip() for k, v in mapped.items()}
            lid = raw_dict.get("lead_id", "")
            if not lid:
                rejected += 1
                c.execute('''
                INSERT INTO rejected_rows(source_file, lead_id, rejection_reason, raw_data)
                VALUES(?,?,?,?)
                ''', (path.name, f"ROW_{idx}", "Missing lead_id", json.dumps(dict(row.fillna("")))))
                continue

            phone = raw_dict.get("phone_number", "")
            name = raw_dict.get("name", "")

            # Check existing lead
            old = c.execute("SELECT consent_status, suppressed, lead_status, interest_status FROM leads WHERE lead_id=?", (lid,)).fetchone()

            consent_in = norm_upper(raw_dict.get("consent_status", "UNKNOWN")) or "UNKNOWN"
            dnd_flag = norm_upper(raw_dict.get("do_not_call", "FALSE")) in ("TRUE", "YES", "1")

            # Opt-out / suppression logic:
            # Opt-out history is authoritative. Do not allow subsequent spreadsheet to overwrite WITHDRAWN/REVOKED/DO_NOT_CALL.
            if old and (old["suppressed"] == 1 or old["consent_status"] in ("WITHDRAWN", "REVOKED", "DO_NOT_CALL", "OPTED_OUT")):
                consent = old["consent_status"]
                suppressed = 1
            else:
                if dnd_flag or consent_in in ("WITHDRAWN", "REVOKED", "DO_NOT_CALL", "OPTED_OUT"):
                    consent = "DO_NOT_CALL" if dnd_flag else consent_in
                    suppressed = 1
                elif consent_in == "GRANTED":
                    consent = "GRANTED"
                    suppressed = 0
                else:
                    consent = "UNKNOWN"
                    suppressed = 1  # Suppress if consent is not explicitly granted

            # Budget calculation
            b_range = raw_dict.get("budget_range", "")
            b_min = parse_budget_lakhs(raw_dict.get("budget_min"))
            b_max = parse_budget_lakhs(raw_dict.get("budget_max"))
            if (b_min is None or b_max is None) and b_range:
                rmin, rmax = parse_budget_range(b_range)
                b_min = b_min or rmin
                b_max = b_max or rmax

            # Language
            lang = raw_dict.get("preferred_language", "")
            if not lang:
                lang = "Telugu"

            lead_status = old["lead_status"] if old else "NEW"
            interest = old["interest_status"] if old else (raw_dict.get("interest_status", "NOT_ASSESSED") or "NOT_ASSESSED")

            c.execute('''
            INSERT INTO leads(
              lead_id, name, phone_number, phone_type, email,
              project_interest, budget_min, budget_max, budget_range,
              preferred_location, bhk, purchase_timeline, preferred_language,
              lead_source, enquiry_date, consent_status, consent_source,
              consent_timestamp, consent_purpose, do_not_call, is_synthetic,
              live_dial_allowed, suppressed, lead_status, interest_status
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(lead_id) DO UPDATE SET
              name=excluded.name,
              phone_number=excluded.phone_number,
              phone_type=excluded.phone_type,
              email=excluded.email,
              project_interest=excluded.project_interest,
              budget_min=COALESCE(excluded.budget_min, leads.budget_min),
              budget_max=COALESCE(excluded.budget_max, leads.budget_max),
              budget_range=COALESCE(excluded.budget_range, leads.budget_range),
              preferred_location=COALESCE(excluded.preferred_location, leads.preferred_location),
              bhk=COALESCE(excluded.bhk, leads.bhk),
              purchase_timeline=COALESCE(excluded.purchase_timeline, leads.purchase_timeline),
              preferred_language=COALESCE(excluded.preferred_language, leads.preferred_language),
              lead_source=excluded.lead_source,
              enquiry_date=excluded.enquiry_date,
              consent_status=CASE WHEN leads.suppressed=1 THEN leads.consent_status ELSE excluded.consent_status END,
              consent_source=excluded.consent_source,
              consent_timestamp=excluded.consent_timestamp,
              consent_purpose=excluded.consent_purpose,
              do_not_call=MAX(leads.do_not_call, excluded.do_not_call),
              is_synthetic=1,
              live_dial_allowed=0,
              suppressed=MAX(leads.suppressed, excluded.suppressed)
            ''', (
                lid, name, phone, raw_dict.get("phone_type", "NON_DIALABLE_SYNTHETIC_IDENTIFIER"),
                raw_dict.get("email", ""), raw_dict.get("project_interest", ""),
                b_min, b_max, b_range, raw_dict.get("preferred_location", ""),
                raw_dict.get("bhk", ""), raw_dict.get("purchase_timeline", ""),
                lang, raw_dict.get("lead_source", ""), raw_dict.get("enquiry_date", ""),
                consent, raw_dict.get("consent_source", ""), raw_dict.get("consent_timestamp", ""),
                raw_dict.get("consent_purpose", ""), 1 if dnd_flag else 0,
                1, 0, suppressed, lead_status, interest
            ))

            if old:
                updated += 1
            else:
                inserted += 1

        # Record ingestion event
        c.execute('''
        INSERT INTO ingestion_events(source_file, total_rows, inserted, updated, rejected, status, details)
        VALUES(?,?,?,?,?,?,?)
        ''', (path.name, len(df), inserted, updated, rejected, "SUCCESS", f"Processed {len(df)} rows"))
        c.commit()

    return {
        "file": path.name,
        "rows": len(df),
        "inserted": inserted,
        "updated": updated,
        "rejected": rejected,
        "status": "SUCCESS"
    }

def apply_update_events(path: Path, db_path: Optional[Path] = None) -> Dict[str, Any]:
    if db_path is None:
        db_path = DB_PATH
    db_path = Path(db_path)
    init_db(db_path)

    if not path.exists():
        return {"file": path.name, "error": "File does not exist"}

    df = pd.read_csv(path, dtype=str).fillna("")
    applied = 0

    with connect(db_path) as c:
        for _, r in df.iterrows():
            lead_id = str(r.get("lead_id", "")).strip()
            field = str(r.get("field", "")).strip()
            value = str(r.get("new_value", "")).strip()
            if not lead_id or not field:
                continue

            if field == "consent_status":
                consent = norm_upper(value)
                if consent in ("WITHDRAWN", "REVOKED", "DO_NOT_CALL", "OPTED_OUT", "UNKNOWN"):
                    c.execute("UPDATE leads SET consent_status=?, suppressed=1, do_not_call=1 WHERE lead_id=?", (consent, lead_id))
                elif consent == "GRANTED":
                    # Unverified grant in update file is suppressed for safety
                    c.execute("UPDATE leads SET consent_status='UNKNOWN', suppressed=1 WHERE lead_id=?", (lead_id,))
            elif field == "preferred_location":
                c.execute("UPDATE leads SET preferred_location=? WHERE lead_id=? AND suppressed=0", (value, lead_id))
            elif field == "budget_range":
                rmin, rmax = parse_budget_range(value)
                c.execute("UPDATE leads SET budget_range=?, budget_min=?, budget_max=? WHERE lead_id=?", (value, rmin, rmax, lead_id))
            elif field == "preferred_project":
                c.execute("UPDATE leads SET project_interest=? WHERE lead_id=?", (value, lead_id))

            c.execute("INSERT INTO events(lead_id, event_type, details) VALUES(?,?,?)",
                      (lead_id, "CRM_UPDATE", f"{field} -> {value}"))
            applied += 1
        c.commit()

    return {"file": path.name, "updates_applied": applied, "status": "SUCCESS"}

def ingest_folder(data_dir: Optional[Path] = None, db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    if data_dir is None:
        data_dir = DATA_DIR
    data_dir = Path(data_dir)
    inbox = data_dir / "crm" / "inbox"
    if not inbox.exists():
        raise FileNotFoundError(f"CRM inbox not found: {inbox}")

    reports = []
    # Prioritize xlsx over duplicate csv if both Day1 exists
    files = sorted(inbox.glob("*"))
    processed_stems = set()

    for p in files:
        if p.name == "CRM_Day2_Updates.csv":
            continue
        if p.stem in processed_stems and p.suffix.lower() == ".csv":
            # If xlsx already processed for this stem, skip duplicate csv
            continue
        if p.suffix.lower() in (".xlsx", ".xls", ".csv"):
            try:
                rep = ingest_file(p, db_path)
                reports.append(rep)
                processed_stems.add(p.stem)
            except Exception as e:
                reports.append({"file": p.name, "error": str(e), "status": "FAILED"})

    update_file = inbox / "CRM_Day2_Updates.csv"
    if update_file.exists():
        try:
            reports.append(apply_update_events(update_file, db_path))
        except Exception as e:
            reports.append({"file": update_file.name, "error": str(e), "status": "FAILED"})

    return reports
