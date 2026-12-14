import sqlite3
from pathlib import Path
from typing import Optional
from . import config

def connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    if db_path is None:
        db_path = config.DB_PATH
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(db_path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db(db_path: Optional[Path] = None):
    if db_path is None:
        db_path = config.DB_PATH
    db_path = Path(db_path)
    with connect(db_path) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS leads(
          lead_id TEXT PRIMARY KEY,
          name TEXT,
          phone_number TEXT,
          phone_type TEXT,
          email TEXT,
          project_interest TEXT,
          budget_min REAL,
          budget_max REAL,
          budget_range TEXT,
          preferred_location TEXT,
          bhk TEXT,
          purchase_timeline TEXT,
          preferred_language TEXT DEFAULT 'Telugu',
          lead_source TEXT,
          enquiry_date TEXT,
          consent_status TEXT NOT NULL DEFAULT 'UNKNOWN',
          consent_source TEXT,
          consent_timestamp TEXT,
          consent_purpose TEXT,
          do_not_call INTEGER NOT NULL DEFAULT 0,
          is_synthetic INTEGER NOT NULL DEFAULT 1,
          live_dial_allowed INTEGER NOT NULL DEFAULT 0,
          suppressed INTEGER NOT NULL DEFAULT 0,
          lead_status TEXT DEFAULT 'NEW',
          call_attempts INTEGER DEFAULT 0,
          last_call_at TEXT,
          interest_status TEXT DEFAULT 'NOT_ASSESSED',
          follow_up_date TEXT,
          notes TEXT,
          updated_at TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS call_outcomes(
          attempt_id TEXT PRIMARY KEY,
          lead_id TEXT NOT NULL,
          status TEXT,
          interest TEXT,
          budget_min REAL,
          budget_max REAL,
          preferred_location TEXT,
          bhk TEXT,
          purchase_timeline TEXT,
          project_name TEXT,
          site_visit_requested INTEGER DEFAULT 0,
          site_visit_date TEXT,
          callback_at TEXT,
          language_used TEXT,
          summary TEXT,
          transcript TEXT,
          audio_path TEXT,
          human_review_required INTEGER DEFAULT 0,
          notes TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(lead_id) REFERENCES leads(lead_id)
        );

        CREATE TABLE IF NOT EXISTS projects(
          project_id TEXT PRIMARY KEY,
          project_name TEXT,
          location TEXT,
          city TEXT DEFAULT 'Hyderabad',
          property_type TEXT,
          configurations TEXT,
          possession TEXT,
          status TEXT,
          base_price_lakh REAL,
          amenities TEXT,
          nearby TEXT,
          description TEXT
        );

        CREATE TABLE IF NOT EXISTS property_units(
          unit_id TEXT PRIMARY KEY,
          project_id TEXT,
          unit_type TEXT,
          floor TEXT,
          area_sqft REAL,
          base_price REAL,
          status TEXT,
          FOREIGN KEY(project_id) REFERENCES projects(project_id)
        );

        CREATE TABLE IF NOT EXISTS pricing_history(
          pricing_id TEXT PRIMARY KEY,
          project_id TEXT,
          unit_type TEXT,
          effective_date TEXT,
          price REAL,
          currency TEXT DEFAULT 'INR (Lakhs)',
          FOREIGN KEY(project_id) REFERENCES projects(project_id)
        );

        CREATE TABLE IF NOT EXISTS events(
          event_id INTEGER PRIMARY KEY AUTOINCREMENT,
          lead_id TEXT,
          event_type TEXT,
          details TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS rejected_rows(
          row_id INTEGER PRIMARY KEY AUTOINCREMENT,
          source_file TEXT,
          lead_id TEXT,
          rejection_reason TEXT,
          raw_data TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ingestion_events(
          event_id INTEGER PRIMARY KEY AUTOINCREMENT,
          source_file TEXT,
          total_rows INTEGER,
          inserted INTEGER,
          updated INTEGER,
          rejected INTEGER,
          status TEXT,
          details TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS revoked_sessions(
          sid_hash TEXT PRIMARY KEY,
          expires_at INTEGER NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_leads_consent ON leads(consent_status, suppressed);
        CREATE INDEX IF NOT EXISTS idx_outcomes_lead ON call_outcomes(lead_id);
        CREATE INDEX IF NOT EXISTS idx_units_project ON property_units(project_id);
        CREATE INDEX IF NOT EXISTS idx_prices_project ON pricing_history(project_id, effective_date);
        CREATE INDEX IF NOT EXISTS idx_revoked_sessions_exp ON revoked_sessions(expires_at);
        ''')
        # Ensure column migrations for leads and projects tables
        leads_cols = {col[1] for col in c.execute("PRAGMA table_info(leads)").fetchall()}
        required_leads_cols = {
            "phone_type": "TEXT", "budget_range": "TEXT", "preferred_language": "TEXT DEFAULT 'Telugu'",
            "lead_source": "TEXT", "enquiry_date": "TEXT", "do_not_call": "INTEGER NOT NULL DEFAULT 0",
            "call_attempts": "INTEGER DEFAULT 0", "last_call_at": "TEXT", "interest_status": "TEXT DEFAULT 'NOT_ASSESSED'",
            "follow_up_date": "TEXT", "notes": "TEXT", "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP"
        }
        for col, col_type in required_leads_cols.items():
            if col not in leads_cols:
                try:
                    c.execute(f"ALTER TABLE leads ADD COLUMN {col} {col_type}")
                except Exception:
                    pass

        projects_cols = {col[1] for col in c.execute("PRAGMA table_info(projects)").fetchall()}
        required_projects_cols = {
            "city": "TEXT DEFAULT 'Hyderabad'", "possession": "TEXT", "status": "TEXT",
            "base_price_lakh": "REAL", "amenities": "TEXT", "nearby": "TEXT"
        }
        for col, col_type in required_projects_cols.items():
            if col not in projects_cols:
                try:
                    c.execute(f"ALTER TABLE projects ADD COLUMN {col} {col_type}")
                except Exception:
                    pass

        outcomes_cols = {col[1] for col in c.execute("PRAGMA table_info(call_outcomes)").fetchall()}
        required_outcomes_cols = {
            "site_visit_date": "TEXT", "language_used": "TEXT DEFAULT 'Telugu'",
            "audio_path": "TEXT", "notes": "TEXT"
        }
        for col, col_type in required_outcomes_cols.items():
            if col not in outcomes_cols:
                try:
                    c.execute(f"ALTER TABLE call_outcomes ADD COLUMN {col} {col_type}")
                except Exception:
                    pass

        try:
            c.execute("CREATE INDEX IF NOT EXISTS idx_leads_interest ON leads(interest_status)")
        except Exception:
            pass
