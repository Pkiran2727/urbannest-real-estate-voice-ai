# UrbanNest Properties – Synthetic Demo Dataset (Step 1)

This package contains fictional, synthetic real-estate data for a local AI calling + RAG + CRM demo.

## Safety
- UrbanNest Properties and all projects are fictional.
- All customer records are synthetic.
- Phone identifiers use `TEST-NUM-###`; they are NOT telephone numbers.
- Every CRM row has `is_synthetic=true` and `live_dial_allowed=false`.
- Do not substitute real phone numbers or connect this dataset to a live dialer.
- All prices, availability, dates and project details are illustrative only, not market data or offers.

## Contents
- `properties/projects.csv`: 6 fictional projects.
- `properties/property_units.csv`: 60 fictional unit records.
- `pricing/pricing_history.csv`: synthetic pricing history.
- `crm/inbox/UrbanNest_CRM_Day1.xlsx`: initial 100-lead CRM.
- `crm/inbox/UrbanNest_CRM_Day1.csv`: same data as CSV.
- `crm/inbox/UrbanNest_CRM_Day2_New_Leads.xlsx`: 10 new synthetic leads.
- `crm/inbox/UrbanNest_CRM_Day3_New_Leads.xlsx`: 8 new synthetic leads.
- `crm/inbox/CRM_Day2_Updates.csv`: update events including consent withdrawal.
- `personas/20_customer_personas.json`: customer personas.
- `call_scenarios/25_call_scenarios.json`: expected agent behaviours.
- `consent_tests/consent_test_cases.csv`: consent and suppression test cases.
- `data_quality/quarantine/`: deliberately bad records for validation tests.
- `documents/brochures/`: six fictional project brochures (PDF).

## Important data modelling guidance
1. Use `lead_id` as the stable primary key. Do not use S.No as a primary key.
2. Treat `phone_number` as a non-dialable synthetic identifier.
3. Store structured current prices and availability in SQLite; use Qdrant for brochure text, amenities, FAQs and other unstructured content.
4. Do not let vector similarity search be the authority for current price or availability.
5. Treat `UNKNOWN` and `WITHDRAWN` consent as ineligible for outbound promotional calls.
6. Keep CRM ingestion idempotent and retain source-file hashes / import timestamps.
7. Do not overwrite the source Excel. Maintain operational state in SQLite and export updated CRM separately.

## Suggested first checks
- Count 100 initial leads.
- Confirm no duplicate `lead_id` values.
- Confirm no `live_dial_allowed=true` values.
- Confirm withdrawn/unknown consent records are suppressed.
- Import Day 2 and Day 3 deltas and verify only new Lead IDs are inserted.
- Confirm all 60 units reference one of the 6 project IDs.
