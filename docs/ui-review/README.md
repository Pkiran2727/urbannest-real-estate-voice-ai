# UrbanNest Properties — Visual Review Gallery

This gallery documents the complete frontend redesign on branch `feature/urbannest-premium-react-ui`, replacing the generic admin-template layout with a calm, data-backed **Real Estate Sales & Voice Operations** workspace.

All screenshots were captured directly from the running React + FastAPI application using synthetic/masked CRM records with `LIVE_DIAL_ALLOWED=false`.

---

## Before vs. After Comparisons

### 1. Overview (`/` · `1440×900` Desktop)
- **Before:** Generic 6-card grid, clipped `Recent Call Activity` table (`Actior` cut off on the right), overflowing `TWILIO_LIVE:...` strings in `Recent Activity`, decorative non-functional `"Demo Operator"` button in top bar, and no property portfolio summary.
- **After:** Unified 6-column tabular-nums metric strip, live `Active Property Portfolio (6)` strip from SQLite, unclipped `Recent Call Activity` table with responsive columns, wrapped `Audit Activity` feed, and a restrained warm-ivory (`#FAF9F6`) + forest-green (`#0F5C4D`) palette.

| Before (`1440×900`) | After (`1440×900`) |
| --- | --- |
| ![Overview Before](./before/overview.png) | ![Overview After](./after/desktop/overview.png) |

### 2. Leads & CRM (`/leads` · `1440×900` Desktop)
- **Before:** 11 cramped columns forcing multi-line wrapping on every row, redundant KPI cards, and no column sorting.
- **After:** Clean 7-column layout grouping `Customer` (with `Synthetic` / `Real` record tag and masked phone), `Requirement & Budget`, `Language`, `Consent & Record` (with DND indicator), `Interest`, `Last Activity`, and `Profile`, plus sortable headers and stacked mobile cards.

| Before (`1440×900`) | After (`1440×900`) |
| --- | --- |
| ![Leads Before](./before/leads.png) | ![Leads After](./after/desktop/leads.png) |

### 3. Call Studio (`/call-studio` · `1440×900` Desktop)
- **Before:** Clipped top transcript turn, unseparated engine status, and disabled phone input displaying raw unmasked digits.
- **After:** Explicit 5-part engine & eligibility strip separating Browser Simulation, TTS Engines (`gTTS` / `Sarvam Bulbul v3`), LLM (`llama3.2:1b`), Telephony Config, and Real PSTN Dialing (`Blocked — Live Dial Disabled`), plus masked target number notice and unclipped transcript view.

| Before (`1440×900`) | After (`1440×900`) |
| --- | --- |
| ![Call Studio Before](./before/call-studio.png) | ![Call Studio After](./after/desktop/call-studio.png) |

---

## Redesigned Desktop Gallery (`1440×900`)

### Overview (`/`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Accurate KPI semantics (`Total Leads: 119`, `Consent Granted: 90` excluding `do_not_call=1`, `Live PSTN Dialing: Disabled`, `Synthetic Preview: 119`), pipeline distribution chart, system readiness, 6-project portfolio summary, and recent call outcomes with redacted provider CallSids.

![Overview Desktop](./after/desktop/overview.png)

### Leads & CRM (`/leads`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Search, multi-facet filtering (Interest, Consent, Location, Language, Source), sortable columns, synthetic vs. real identification, and pagination.

![Leads Desktop](./after/desktop/leads.png)

### Lead Detail (`/leads/UN-L0001`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Individual customer profile, consent & suppression metadata, property requirements, and recorded call history for synthetic record `UN-L0001`.

![Lead Detail Desktop](./after/desktop/lead-detail.png)

### Call Studio (`/call-studio?leadId=UN-L0001`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Clear separation between Browser Simulation, TTS/LLM/Telephony status, and fail-closed PSTN dialing restrictions (`LIVE_DIAL_ALLOWED=false`).

![Call Studio Desktop](./after/desktop/call-studio.png)

### Campaigns (`/campaigns`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Honest empty state explaining that live PSTN bulk dialing is disabled (`LIVE_DIAL_ALLOWED=false`), while controlled simulation batches over consent-granted synthetic leads are supported.

![Campaigns Desktop](./after/desktop/campaigns.png)

### Properties & Knowledge Base (`/properties`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Live portfolio of all 6 registered UrbanNest projects from SQLite with INR pricing (`₹69 Lakhs` – `₹175 Lakhs`), configurations, possession timelines, and Qdrant semantic brochure search.

![Properties Desktop](./after/desktop/properties.png)

### Testing & Audit (`/testing`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Session scenario counters (Passing, Not Run, Failed, Quarantined Rows), 25 synthetic compliance scenarios, and historical audit/ingestion logs.

![Testing Desktop](./after/desktop/testing.png)

### Settings & System Configuration (`/settings`)
- **Viewport:** `1440×900` (After Redesign)
- **Demonstrates:** Live LLM, STT, Simulator TTS (`gTTS`), Telephony TTS (`Sarvam Bulbul v3`), Telephony credential availability (boolean only, no secrets), SQLite counts, Qdrant chunks, and configurable `365 days` consent policy.

![Settings Desktop](./after/desktop/settings.png)

---

## Mobile Responsive Gallery (`390×844`)

All pages were verified at `390×844` (Mobile) and `768×1024` (Tablet) with zero horizontal page overflow (`scrollWidth <= innerWidth`), compact horizontal pipeline bars on mobile Overview (preventing X-axis label collisions), and stacked call outcome cards (preventing badge/text clipping).

| Overview (`390×844`) | Leads (`390×844`) | Call Studio (`390×844`) |
| --- | --- | --- |
| ![Overview Mobile](./after/mobile/overview.png) | ![Leads Mobile](./after/mobile/leads.png) | ![Call Studio Mobile](./after/mobile/call-studio.png) |
