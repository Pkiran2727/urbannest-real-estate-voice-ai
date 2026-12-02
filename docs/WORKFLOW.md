# UrbanNest Properties — Agentic AI Workflow and Architecture

## 11-Node LangGraph Agent Execution Flow
The agent orchestrator implements the complete stateful graph:

```
                  [ load_lead ]
                        │
                        ▼
                [ validate_lead ]
                        │
                        ▼
                [ consent_check ] ──(Ineligible / Suppressed)──► [ blocked ] ──► [ END ]
                        │
                  (Eligible Lead)
                        ▼
               [ select_property ]
                        │
                        ▼
                [ property_rag ]
              (SQLite + Qdrant)
                        │
                        ▼
             [ customer_interaction ]
              (Telugu/English Voice)
                        │
                        ▼
                 [ qualify_lead ]
             (BHK, Budget, Timeline)
                        │
                        ▼
               [ classify_interest ]
            (Hot / Warm / Cold / DND)
                        │
                        ▼
                [ human_handoff ]
            (Flag complex / grievance)
                        │
                        ▼
                 [ update_crm ]
              (SQLite Lead & Outcome)
                        │
                        ▼
                [ complete_call ]
                        │
                        ▼
                     [ END ]
```

## Key Business & Governance Rules
1. **Consent & Suppression Gate (Deterministic):**
   - Only synthetic leads with `consent_status == 'GRANTED'`, `suppressed == 0`, and `do_not_call == 0` can enter live conversation.
   - Any Do-Not-Call (DND) or opt-out signal in Telugu or English immediately triggers `suppressed = 1`, `consent_status = 'WITHDRAWN'`, and `do_not_call = 1`.
   - Update logs or subsequent spreadsheets cannot override an established opt-out without valid verified re-consent.

2. **Price Ground Truth (SQLite Strict Guarantee):**
   - The AI NEVER infers or hallucinates property prices from vector similarity.
   - All base prices, available units, configurations, and historical rates are retrieved strictly from SQLite (`projects`, `property_units`, `pricing_history`).

3. **Multilingual Spoken Conversation:**
   - Supports Telugu, English, Hindi, and Telugu-English code-switching ("Kokapet lo 3 BHK kavali", "Mee budget entha?").
   - Speech synthesis generates natural spoken audio for browser playback during client demos.
