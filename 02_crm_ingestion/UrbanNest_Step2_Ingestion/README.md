# UrbanNest Step 2 — CRM ingestion

Local-only pipeline for the synthetic Step 1 dataset.

## Run
1. Extract `UrbanNest_Synthetic_Data_Step1.zip`.
2. Install: `pip install -r requirements.txt`
3. Run:
   `python main.py --data-dir path/to/UrbanNest_Synthetic_Data`

Creates `database/urbannest.db` and `reports/ingestion_report.json`.

Safety: no dialer or telephony code is included. Imported leads are always stored with
`is_synthetic=1` and `live_dial_allowed=0`. Only explicit GRANTED consent is marked
eligible for local simulation; UNKNOWN/WITHDRAWN are suppressed. Source files are not modified.
