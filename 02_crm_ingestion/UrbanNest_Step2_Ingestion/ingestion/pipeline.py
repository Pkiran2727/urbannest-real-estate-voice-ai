import json
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

def read_file(path):
    return (pd.read_excel(path, dtype=str).fillna("") if path.suffix.lower()==".xlsx"
            else pd.read_csv(path, dtype=str).fillna(""))

def canonicalize(df):
    aliases = {
      "lead_id":["lead_id","Lead ID","Lead_ID"], "name":["name","Name","customer_name"],
      "phone_number":["phone_number","Phone Number","phone","Mobile"],
      "email":["email","Email"], "project_interest":["project_interest","Project Interest","project"],
      "consent_status":["consent_status","Consent Status","consent"],
      "consent_source":["consent_source","Consent Source"],
      "consent_timestamp":["consent_timestamp","Consent Timestamp"],
      "budget_min":["budget_min","Budget Min"], "budget_max":["budget_max","Budget Max"],
      "preferred_location":["preferred_location","Preferred Location"],
      "bhk_preference":["bhk_preference","BHK Preference"],
      "purchase_timeline":["purchase_timeline","Purchase Timeline"],
      "language_preference":["language_preference","Language Preference"]
    }
    rename={}
    for target, candidates in aliases.items():
        for c in candidates:
            if c in df.columns:
                rename[c]=target
                break
    return df.rename(columns=rename)

def num(v):
    try:
        return float(str(v).replace(",","").replace("₹","").strip()) if str(v).strip() else None
    except ValueError:
        return None

def run(data_dir: Path, db_path: Path, report_dir: Path):
    if not data_dir.exists():
        raise FileNotFoundError(data_dir)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    engine=create_engine(f"sqlite:///{db_path.as_posix()}")
    with engine.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS leads(
          lead_id TEXT PRIMARY KEY, name TEXT, phone_number TEXT, email TEXT,
          project_interest TEXT, budget_min REAL, budget_max REAL,
          preferred_location TEXT, bhk_preference TEXT, purchase_timeline TEXT,
          language_preference TEXT, consent_status TEXT NOT NULL,
          consent_source TEXT, consent_timestamp TEXT,
          is_synthetic INTEGER NOT NULL DEFAULT 1,
          live_dial_allowed INTEGER NOT NULL DEFAULT 0,
          outreach_suppressed INTEGER NOT NULL DEFAULT 1,
          source_file TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS rejected_rows(
          id INTEGER PRIMARY KEY AUTOINCREMENT, source_file TEXT, row_number INTEGER,
          reason TEXT, row_json TEXT)"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS ingestion_events(
          event_key TEXT PRIMARY KEY, lead_id TEXT, event_type TEXT, event_value TEXT)"""))

    inbox=data_dir/"crm"/"inbox"
    stems=["UrbanNest_CRM_Day1","UrbanNest_CRM_Day2_New_Leads","UrbanNest_CRM_Day3_New_Leads"]
    report={"files_found":0,"rows_seen":0,"accepted":0,"rejected":0,
            "duplicates_in_input":0,"updates_applied":0,"warnings":[]}
    rejected=[]
    seen=set()
    with engine.begin() as c:
        for stem in stems:
            path=next((inbox/(stem+s) for s in (".xlsx",".csv") if (inbox/(stem+s)).exists()),None)
            if path is None:
                report["warnings"].append(f"Missing {stem}")
                continue
            report["files_found"]+=1
            df=canonicalize(read_file(path))
            report["rows_seen"]+=len(df)
            for idx,row in df.iterrows():
                d=row.to_dict()
                missing=[k for k in ("lead_id","name","consent_status") if not str(d.get(k,"")).strip()]
                consent=str(d.get("consent_status","")).strip().upper()
                if missing or consent not in ("GRANTED","UNKNOWN","WITHDRAWN"):
                    reason=("Missing: "+",".join(missing)) if missing else "Invalid consent_status"
                    rejected.append({"source_file":path.name,"row_number":idx+2,"reason":reason,"row_json":json.dumps(d,default=str)})
                    report["rejected"]+=1
                    continue
                lid=str(d["lead_id"]).strip()
                if lid in seen: report["duplicates_in_input"]+=1
                seen.add(lid)
                bmin,bmax=num(d.get("budget_min")),num(d.get("budget_max"))
                if bmin is not None and bmax is not None and bmin>bmax:
                    rejected.append({"source_file":path.name,"row_number":idx+2,"reason":"budget_min exceeds budget_max","row_json":json.dumps(d,default=str)})
                    report["rejected"]+=1
                    continue
                suppressed=0 if consent=="GRANTED" else 1
                params={k:d.get(k) or None for k in (
                  "name","phone_number","email","project_interest","preferred_location",
                  "bhk_preference","purchase_timeline","language_preference","consent_source","consent_timestamp")}
                params.update(lead_id=lid,budget_min=bmin,budget_max=bmax,consent_status=consent,
                              suppressed=suppressed,source_file=path.name)
                c.execute(text("""INSERT INTO leads(lead_id,name,phone_number,email,project_interest,
                  budget_min,budget_max,preferred_location,bhk_preference,purchase_timeline,
                  language_preference,consent_status,consent_source,consent_timestamp,
                  is_synthetic,live_dial_allowed,outreach_suppressed,source_file,updated_at)
                  VALUES(:lead_id,:name,:phone_number,:email,:project_interest,:budget_min,:budget_max,
                  :preferred_location,:bhk_preference,:purchase_timeline,:language_preference,
                  :consent_status,:consent_source,:consent_timestamp,1,0,:suppressed,:source_file,CURRENT_TIMESTAMP)
                  ON CONFLICT(lead_id) DO UPDATE SET name=excluded.name,
                  phone_number=excluded.phone_number,email=excluded.email,
                  project_interest=excluded.project_interest,budget_min=excluded.budget_min,
                  budget_max=excluded.budget_max,preferred_location=excluded.preferred_location,
                  bhk_preference=excluded.bhk_preference,purchase_timeline=excluded.purchase_timeline,
                  language_preference=excluded.language_preference,consent_status=excluded.consent_status,
                  consent_source=excluded.consent_source,consent_timestamp=excluded.consent_timestamp,
                  is_synthetic=1,live_dial_allowed=0,outreach_suppressed=excluded.outreach_suppressed,
                  source_file=excluded.source_file,updated_at=CURRENT_TIMESTAMP"""),params)
                report["accepted"]+=1

        # Explicit opt-out/withdrawal updates override any earlier consent grant.
        update_path=inbox/"CRM_Day2_Updates.csv"
        if update_path.exists():
            updates=canonicalize(read_file(update_path))
            for i,row in updates.iterrows():
                d=row.to_dict()
                lid=d.get("lead_id")
                event_type=str(d.get("event_type",d.get("update_type",""))).lower()
                value=str(d.get("event_value",d.get("new_value",d.get("value","")))).upper()
                if not lid: continue
                key=f"{lid}|{event_type}|{value}|{i}"
                c.execute(text("INSERT OR IGNORE INTO ingestion_events VALUES(:k,:l,:t,:v)"),
                          {"k":key,"l":lid,"t":event_type,"v":value})
                if "consent" in event_type and value in ("WITHDRAWN","REVOKED","OPTED_OUT"):
                    c.execute(text("""UPDATE leads SET consent_status='WITHDRAWN',
                      outreach_suppressed=1,live_dial_allowed=0 WHERE lead_id=:l"""),{"l":lid})
                    report["updates_applied"]+=1
        for r in rejected:
            c.execute(text("""INSERT INTO rejected_rows(source_file,row_number,reason,row_json)
              VALUES(:source_file,:row_number,:reason,:row_json)"""),r)
        report["database_leads"]=c.execute(text("SELECT COUNT(*) FROM leads")).scalar()
        report["simulation_eligible"]=c.execute(text("""SELECT COUNT(*) FROM leads
          WHERE consent_status='GRANTED' AND outreach_suppressed=0 AND live_dial_allowed=0""")).scalar()
        report["suppressed"]=c.execute(text("SELECT COUNT(*) FROM leads WHERE outreach_suppressed=1")).scalar()
        report["live_dial_allowed"]=c.execute(text("SELECT COUNT(*) FROM leads WHERE live_dial_allowed=1")).scalar()
    (report_dir/"ingestion_report.json").write_text(json.dumps(report,indent=2))
    pd.DataFrame(rejected,columns=["source_file","row_number","reason","row_json"]).to_csv(report_dir/"rejected_rows.csv",index=False)
    return report
