import argparse
import json
from pathlib import Path
from .db import init_db, connect
from .ingestion import ingest_folder
from .property import build_structured, build_vector_kb, list_all_projects
from .workflow import run_full_call_simulation
from .config import DB_PATH, DATA_DIR

def main():
    p = argparse.ArgumentParser(description="UrbanNest Properties Agentic AI Voice & CRM CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name in ("init", "ingest", "build-kb", "build-vector"):
        x = sub.add_parser(name)
        x.add_argument("--data-dir", default=str(DATA_DIR), help="Path to synthetic dataset directory")

    call_p = sub.add_parser("simulate-call")
    call_p.add_argument("--lead-id", required=True, help="Synthetic lead ID to simulate call for")

    leads_p = sub.add_parser("list-leads")
    leads_p.add_argument("--limit", type=int, default=10, help="Number of leads to display")

    args = p.parse_args()
    data = Path(getattr(args, "data_dir", DATA_DIR))
    init_db()

    if args.cmd == "init":
        print(f"Initialized SQLite database at: {DB_PATH}")
    elif args.cmd == "ingest":
        reports = ingest_folder(data)
        print(json.dumps(reports, indent=2))
    elif args.cmd == "build-kb":
        s = build_structured(data)
        print("Structured Property DB Build:", json.dumps(s, indent=2))
        v = build_vector_kb(data)
        print("Vector Qdrant Brochure Index Build:", json.dumps(v, indent=2))
    elif args.cmd == "build-vector":
        v = build_vector_kb(data)
        print(json.dumps(v, indent=2))
    elif args.cmd == "simulate-call":
        result = run_full_call_simulation(args.lead_id)
        print(json.dumps(result, indent=2))
    elif args.cmd == "list-leads":
        with connect() as c:
            rows = c.execute("SELECT lead_id, name, phone_number, project_interest, preferred_location, consent_status, interest_status FROM leads LIMIT ?", (args.limit,)).fetchall()
            print(json.dumps([dict(r) for r in rows], indent=2))

if __name__ == "__main__":
    main()
