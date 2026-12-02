import os
import json
import time
from pathlib import Path
import streamlit as st
import pandas as pd

from datetime import datetime, timedelta
from app.db import init_db, connect
from app.workflow import run_simulation, run_full_call_simulation
from app.qualification import Qualification, save_outcome
from app.property import list_all_projects, get_project_facts, search_brochures
from app.tools import tool_check_eligibility
from app.config import DATA_DIR, AUDIO_DIR, DEFAULT_TARGET_PHONE, DEFAULT_WEBHOOK_URL, TWILIO_PHONE_NUMBER
from app.voice import get_sarvam_audio_path

def _format_ist(utc_ts: str) -> str:
    """Convert SQLite UTC timestamp ('YYYY-MM-DD HH:MM:SS') to readable IST ('DD Mon, HH:MM PM IST')."""
    if not utc_ts:
        return ""
    try:
        dt = datetime.strptime(str(utc_ts)[:19], "%Y-%m-%d %H:%M:%S") + timedelta(hours=5, minutes=30)
        return dt.strftime("%d %b %I:%M %p IST")
    except Exception:
        return str(utc_ts)

st.set_page_config(
    page_title="UrbanNest Properties — AI Voice Calling System",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

# --- Custom Styling & Theme ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
    }
    
    .badge-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    .badge-sim { background: #064E3B; color: #34D399; border: 1px solid #059669; }
    .badge-hot { background: #7F1D1D; color: #FCA5A5; border: 1px solid #DC2626; }
    .badge-warm { background: #78350F; color: #FCD34D; border: 1px solid #D97706; }
    .badge-cold { background: #1E293B; color: #94A3B8; border: 1px solid #475569; }
    .badge-dnd { background: #374151; color: #E5E7EB; border: 1px solid #9CA3AF; }
    
    .phone-container {
        background: #0F172A;
        border: 2px solid #334155;
        border-radius: 24px;
        padding: 20px;
        box-shadow: 0 20px 30px -10px rgba(0,0,0,0.5);
    }
    
    .call-bubble-user {
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 16px 16px 4px 16px;
        padding: 12px 18px;
        margin: 8px 0;
        color: #F8FAFC;
    }
    
    .call-bubble-ai {
        background: linear-gradient(135deg, #1E1B4B 0%, #312E81 100%);
        border: 1px solid #4F46E5;
        border-radius: 16px 16px 16px 4px;
        padding: 12px 18px;
        margin: 8px 0;
        color: #EEF2FF;
    }
    
    .metric-card {
        background: #1E293B;
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        padding: 16px 20px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# --- Top Header ---
st.markdown("""
<div class="main-header">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1 style="color: #F8FAFC; margin: 0; font-size: 1.85rem; font-weight: 800;">
                🏢 UrbanNest Properties
            </h1>
            <p style="color: #94A3B8; margin: 6px 0 0 0; font-size: 0.95rem;">
                Agentic AI Voice Calling & CRM Lead Qualification System • Hyderabad
            </p>
        </div>
        <div>
            <span class="badge-pill badge-sim">Live Telephony Active</span>
            <span class="badge-pill" style="background: #1E1B4B; color: #A5B4FC; border: 1px solid #6366F1; margin-left: 8px;">⚡ Sarvam AI 105B Indic Voice</span>
            <span class="badge-pill badge-warm" style="margin-left: 8px;">Twilio PSTN Gateway</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- Compute Engine Sidebar ---
with st.sidebar:
    st.markdown("### 🖥️ AI Compute Engine")
    st.success("● Sarvam AI 105B Voice Engine Active")
    st.markdown("""
    **Hardware & Engine Configuration:**
    - **LLM**: Sarvam 105B Indic Conversational Model
    - **Voice TTS**: Sarvam Bulbul V3 (1.18x Pace)
    - **Telephony**: Twilio Outbound PSTN Gateway
    - **Tunnel**: Ngrok Public Secure Tunnel
    - **Language Support**: Telugu, English, Hindi
    - **Database**: SQLite Live Ground Truth
    """)
    st.divider()
    st.markdown("### 🛡️ Safety & Compliance")
    st.markdown(f"""
    - **PSTN Live Dialing**: Enabled for Verified Numbers
    - **Caller ID**: {TWILIO_PHONE_NUMBER or 'Configured via .env'}
    - **DND / Suppression**: Immediate Opt-Out
    - **Pricing Authority**: SQLite Ground Truth
    """)

# --- Fetch Global Metrics ---

with connect() as c:
    total_leads = c.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    granted_leads = c.execute("SELECT COUNT(*) FROM leads WHERE consent_status='GRANTED' AND suppressed=0").fetchone()[0]
    suppressed_leads = c.execute("SELECT COUNT(*) FROM leads WHERE suppressed=1").fetchone()[0]
    hot_leads = c.execute("SELECT COUNT(*) FROM leads WHERE interest_status='HOT'").fetchone()[0]
    warm_leads = c.execute("SELECT COUNT(*) FROM leads WHERE interest_status='WARM'").fetchone()[0]
    callbacks = c.execute("SELECT COUNT(*) FROM leads WHERE interest_status='CALLBACK' OR lead_status='CALLBACK'").fetchone()[0]
    outcomes_count = c.execute("SELECT COUNT(*) FROM call_outcomes").fetchone()[0]

col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    st.metric("Total Leads", total_leads)
with col2:
    st.metric("Eligible Calls", granted_leads, delta=f"{granted_leads} Ready")
with col3:
    st.metric("Hot Qualified", hot_leads, delta="High Intent", delta_color="normal")
with col4:
    st.metric("Warm Interested", warm_leads)
with col5:
    st.metric("Callback Requests", callbacks)
with col6:
    st.metric("Suppressed (DND)", suppressed_leads, delta="-Opted Out", delta_color="inverse")

# --- Tabs Navigation ---
tab_call, tab_campaign, tab_leads, tab_properties, tab_scenarios = st.tabs([
    "📞 Live AI Call Console",
    "🚀 Batch Outbound Campaign",
    "📋 CRM Pipeline & Call Logs",
    "🏢 Property KB & RAG",
    "🧪 25 Call Scenarios & Audit"
])

# ==============================================================================
# TAB 1: LIVE AI CALL CONSOLE
# ==============================================================================
with tab_call:
    st.subheader("Live Voice Calling & Real-Time Transcript Console")
    st.caption("Place real outbound Twilio PSTN phone calls in Telugu, English, or Hindi and watch live AI transcription, audio, and CRM qualification update in real time.")

    col_setup, col_phone = st.columns([1, 2])

    with col_setup:
        st.markdown("#### 1. Dial Live Phone Call (Twilio)")
        with connect() as c:
            leads = c.execute('''
            SELECT lead_id, name, phone_number, project_interest, preferred_location, budget_range, preferred_language, consent_status, suppressed
            FROM leads ORDER BY lead_id
            ''').fetchall()

        lead_options = {}
        for l in leads:
            status_tag = " [DND/Suppressed]" if l["suppressed"] == 1 else " [Eligible]"
            lead_options[f"{l['lead_id']} — {l['name']} ({l['preferred_location'] or 'Hyd'}){status_tag}"] = l["lead_id"]

        selected_lead_label = st.selectbox("Customer Lead", list(lead_options.keys()))
        selected_lead_id = lead_options[selected_lead_label]

        # Lead details card
        gate = tool_check_eligibility(selected_lead_id)
        curr_lead = gate.get("lead", {})
        
        st.markdown(f"""
        <div style="background: #1E293B; padding: 14px 18px; border-radius: 12px; border: 1px solid #334155; margin-top: 10px;">
            <div style="font-weight: 700; color: #F8FAFC; font-size: 1.05rem;">{curr_lead.get('name', 'Unknown')}</div>
            <div style="color: #94A3B8; font-size: 0.85rem; margin: 4px 0;">📞 {curr_lead.get('phone_number', 'TEST-NUM')}</div>
            <div style="color: #CBD5E1; font-size: 0.85rem;">Project Interest: <b>{curr_lead.get('project_interest') or 'Open'}</b></div>
            <div style="color: #CBD5E1; font-size: 0.85rem;">Budget Range: <b>{curr_lead.get('budget_range') or 'Not set'}</b></div>
            <div style="color: #CBD5E1; font-size: 0.85rem;">Language: <b>{curr_lead.get('preferred_language', 'Telugu')}</b></div>
            <div style="margin-top: 8px;">
                {'<span class="badge-pill badge-sim">Consent Granted</span>' if gate['eligible'] else '<span class="badge-pill badge-dnd">Suppressed / DND</span>'}
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("##### 📱 Real Live Phone Call (Twilio PSTN)")
        target_phone = st.text_input("Customer Phone Number", value=DEFAULT_TARGET_PHONE, key="live_dial_number")
        target_host = st.text_input("Ngrok Webhook URL", value=DEFAULT_WEBHOOK_URL, key="live_webhook_host")

        c_dial, c_check = st.columns([1, 1])
        with c_dial:
            dial_live_btn = st.button("📞 Dial Real Phone Now", type="primary", use_container_width=True)
        with c_check:
            refresh_status_btn = st.button("🔄 Refresh Transcript", use_container_width=True)

        if dial_live_btn:
            import requests
            try:
                with st.spinner("Connecting to Twilio and dialing " + target_phone + "..."):
                    dial_res = requests.post(
                        "http://127.0.0.1:8005/dial",
                        json={
                            "to_number": target_phone.strip(),
                            "lead_id": selected_lead_id,
                            "host_url": target_host.strip()
                        },
                        timeout=10
                    )
                if dial_res.status_code == 200:
                    d = dial_res.json()
                    st.session_state["live_call_sid"] = d.get("call_sid")
                    st.session_state["live_attempt_id"] = d.get("attempt_id") or f"LIVE-{str(d.get('call_sid', ''))[:14]}"
                    st.session_state["live_call_to"] = target_phone.strip()
                    st.session_state["live_call_lead_id"] = selected_lead_id
                    st.session_state["live_call_active"] = True
                    st.session_state["call_active"] = False
                    st.success(f"🎉 Phone is ringing! Call SID: {d.get('call_sid')}")
                    st.rerun()
                else:
                    st.error(f"Dial Error: {dial_res.text}")
            except Exception as e:
                st.error(f"Connection error: {e}")

        if refresh_status_btn:
            st.rerun()

        st.markdown("---")
        with st.expander("💻 Optional: Browser Test Simulator", expanded=False):
            lang_override = st.selectbox("Simulator Language", ["Telugu", "English", "Hindi"], index=0)
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                start_call_clicked = st.button("▶️ Simulate in Browser", use_container_width=True)
            with col_btn2:
                reset_call_clicked = st.button("🔄 Reset Simulator", use_container_width=True)

            if reset_call_clicked:
                st.session_state["call_active"] = False
                st.session_state["call_turns"] = []
                st.session_state["last_state"] = None
                st.rerun()

            if start_call_clicked:
                if not gate["eligible"]:
                    st.error(f"Cannot place call: Lead is blocked by safety gate ({gate['reason']}).")
                else:
                    st.session_state["live_call_active"] = False
                    st.session_state["call_active"] = True
                    greeting = (
                        f"నమస్కారం {curr_lead.get('name', '')} గారు! నేను అర్బన్‌నెస్ట్ ప్రాపర్టీస్ నుంచి మాట్లాడుతున్నాను. "
                        "మీరు హైదరాబాద్ లో మా రెసిడెన్షియల్ ప్రాజెక్ట్స్ గురించి ఎంక్వైరీ చేశారు. మీకు ఏ లొకేషన్ మరియు BHK లో ఇంట్రెస్ట్ ఉంది?"
                        if lang_override == "Telugu" else
                        f"Hello {curr_lead.get('name', 'there')}! I am UrbanNest Properties' automated voice assistant. Which project or location in Hyderabad are you interested in?"
                    )
                    from app.voice import generate_voice_audio
                    audio_file = generate_voice_audio(greeting, lang_override)
                    st.session_state["call_turns"] = [
                        {"role": "assistant", "text": greeting, "audio": audio_file}
                    ]
                    st.session_state["active_lead_id"] = selected_lead_id
                    st.rerun()

    with col_phone:
        st.markdown("#### 2. Live Call Transcript & Conversation")

        def _parse_transcript_turns(transcript_str: str):
            parsed = []
            for line in (transcript_str or "").splitlines():
                if line.startswith("ASSISTANT: "):
                    parsed.append({"role": "assistant", "text": line[len("ASSISTANT: "):]})
                elif line.startswith("CUSTOMER: "):
                    parsed.append({"role": "customer", "text": line[len("CUSTOMER: "):]})
            return parsed

        def _render_conversation_bubbles(turns_list, customer_name: str, play_sarvam_audio: bool = True):
            for turn in turns_list:
                if turn["role"] == "assistant":
                    st.markdown(f"""
                    <div class="call-bubble-ai">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #818CF8; margin-bottom: 4px;">🤖 PRIYA (URBANNEST AI)</div>
                        <div style="font-size: 0.95rem; line-height: 1.5;">{turn['text']}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    if turn.get("audio") and os.path.exists(turn["audio"]):
                        st.audio(turn["audio"])
                    elif play_sarvam_audio:
                        sarvam_wav = get_sarvam_audio_path(turn["text"])
                        if sarvam_wav.exists():
                            st.audio(str(sarvam_wav), format="audio/wav")
                else:
                    st.markdown(f"""
                    <div class="call-bubble-user">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #38BDF8; margin-bottom: 4px;">👤 CUSTOMER ({customer_name})</div>
                        <div style="font-size: 0.95rem; line-height: 1.5;">{turn['text']}</div>
                    </div>
                    """, unsafe_allow_html=True)

        if st.session_state.get("call_active"):
            # Active Browser Simulator View
            st.markdown(f"""
            <div style="background: #022C22; border: 1px solid #059669; border-radius: 12px; padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="display: inline-block; width: 12px; height: 12px; background: #10B981; border-radius: 50%;"></span>
                    <span style="font-weight: 700; color: #A7F3D0;">SIMULATOR IN PROGRESS: {curr_lead.get('name')}</span>
                </div>
                <div style="color: #6EE7B7; font-size: 0.85rem; font-family: monospace;">Browser Simulation Mode</div>
            </div>
            """, unsafe_allow_html=True)

            turns = st.session_state.get("call_turns", [])
            _render_conversation_bubbles(turns, curr_lead.get("name", "Lead"), play_sarvam_audio=False)
        else:
            # Default: Real Live Twilio PSTN Call Monitor & Transcript Viewer
            with connect() as c:
                live_rows = c.execute('''
                SELECT * FROM call_outcomes
                WHERE attempt_id LIKE 'LIVE-%' OR notes LIKE 'TWILIO_LIVE:%'
                ORDER BY created_at DESC LIMIT 15
                ''').fetchall()

            if live_rows:
                # Prefer currently dialed call_sid if active, else newest call with actual conversation
                target_sid = st.session_state.get("live_call_sid") if st.session_state.get("live_call_active") else None
                live_map = {}
                default_idx = 0
                for idx, lr in enumerate(live_rows):
                    turn_count = len([ln for ln in (lr["transcript"] or "").splitlines() if ln.strip()])
                    ist_label = _format_ist(lr["created_at"])
                    label = f"📱 {lr['attempt_id']} • {ist_label} ({turn_count} msgs • {lr['interest']})"
                    live_map[label] = lr
                    if target_sid and target_sid in str(lr["notes"] or ""):
                        default_idx = idx
                    elif not target_sid and default_idx == 0 and turn_count > 0:
                        default_idx = idx

                sel_col, btn_col = st.columns([3, 1])
                with sel_col:
                    chosen_label = st.selectbox(
                        "Select Live Phone Call Recording / Transcript:",
                        list(live_map.keys()),
                        index=default_idx,
                        key="live_call_selector"
                    )
                with btn_col:
                    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                    if st.button("🔄 Refresh Now", key="btn_refresh_live_top", use_container_width=True):
                        st.rerun()

                auto_poll = st.checkbox("⚡ Live Auto-Refresh every 3 seconds during active phone call", value=False, key="live_auto_poll")
                live_row = live_map[chosen_label]
                call_sid_note = str(live_row["notes"] or "").replace("TWILIO_LIVE:", "")

                st.markdown(f"""
                <div style="background: #3B0764; border: 1px solid #9333EA; border-radius: 12px; padding: 12px 16px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span style="font-weight: 700; color: #F3E8FF;">📱 REAL PHONE TRANSCRIPT • {live_row['lead_id']}</span>
                        <div style="color: #D8B4FE; font-size: 0.8rem; font-family: monospace;">Call SID: {call_sid_note} • {_format_ist(live_row['created_at'])}</div>
                    </div>
                    <span class="badge-pill badge-sim">{live_row['language_used'] or 'Telugu'}</span>
                </div>
                """, unsafe_allow_html=True)

                live_turns = _parse_transcript_turns(live_row["transcript"])
                if live_turns:
                    _render_conversation_bubbles(live_turns, live_row["lead_id"], play_sarvam_audio=True)
                else:
                    st.info("📞 Call is dialing or unanswered yet. Once answered, speak and click **Refresh Now**.")

                st.markdown("---")
                st.markdown("##### 🎯 Real-Time Call Qualification")
                lq1, lq2, lq3, lq4, lq5 = st.columns(5)
                lq1.metric("Location", live_row["preferred_location"] or "Open")
                lq2.metric("Config", live_row["bhk"] or "Open")
                lb_min, lb_max = live_row["budget_min"], live_row["budget_max"]
                lq3.metric("Budget", f"₹{lb_min:.0f}-{lb_max:.0f}L" if lb_min else "Not shared")
                lq4.metric("Site Visit", "✅ Yes" if live_row["site_visit_requested"] else "No")
                lq5.metric("Interest", live_row["interest"] or "UNKNOWN")

                if auto_poll:
                    time.sleep(3)
                    st.rerun()
            else:
                st.info("👈 Enter your phone number and click **Dial Real Phone Now** to talk to Priya and view live transcripts here.")

            # Customer Input Section
            st.markdown("##### Customer Response (Speak or Choose):")
            
            # Quick Response Chips
            quick_cols = st.columns(4)
            quick_text = None
            if lang_override == "Telugu":
                if quick_cols[0].button("📍 కోకాపేట్ లో 3 BHK కావాలి", use_container_width=True):
                    quick_text = "కోకాపేట్ లో 3 BHK అపార్ట్మెంట్ కావాలి, డీటెయిల్స్ చెప్పండి."
                if quick_cols[1].button("💰 నా బడ్జెట్ ₹1 కోటి", use_container_width=True):
                    quick_text = "నా బడ్జెట్ సుమారు ₹1 కోటి వరకు ఉంది."
                if quick_cols[2].button("📅 ఈ ఆదివారం సైట్ విజిట్", use_container_width=True):
                    quick_text = "ఈ ఆదివారం సైట్ విజిట్ ప్లాన్ చేయగలరా?"
                if quick_cols[3].button("🚫 కాల్స్ చేయకండి (DND)", use_container_width=True):
                    quick_text = "నాకు కాల్స్ చేయకండి, నా నంబర్ లిస్ట్ నుంచి తీసేయండి."
            else:
                if quick_cols[0].button("📍 Need 3 BHK in Kokapet", use_container_width=True):
                    quick_text = "I am looking for a 3 BHK in Kokapet, please share details."
                if quick_cols[1].button("💰 Budget ~₹1 Crore", use_container_width=True):
                    quick_text = "My budget is around 1 Crore."
                if quick_cols[2].button("📅 Schedule Sunday Visit", use_container_width=True):
                    quick_text = "Can I schedule a site visit this Sunday?"
                if quick_cols[3].button("🚫 Do Not Call (DND)", use_container_width=True):
                    quick_text = "Please stop calling me, remove my number."

            custom_input = st.text_input("Or Type Custom Customer Reply:", placeholder="Customer utterance...")
            send_btn = st.button("💬 Send Customer Utterance", type="primary")

            user_msg = quick_text or (custom_input if send_btn else None)

            if user_msg:
                # Run turn through 11-node LangGraph
                with st.spinner("AI Agent analyzing utterance, consulting SQLite/Qdrant, and generating speech..."):
                    res = run_simulation(
                        lead_id=selected_lead_id,
                        user_text=user_msg,
                        turns=turns,
                        language=lang_override
                    )
                    st.session_state["call_turns"] = res.get("turns", [])
                    st.session_state["last_state"] = res
                    st.rerun()

            # Live Qualification Radar
            if st.session_state.get("last_state"):
                last_st = st.session_state["last_state"]
                reqs = last_st.get("extracted_requirements", {})
                st.markdown("---")
                st.markdown("##### 🎯 Real-Time Agent Qualification")
                q_c1, q_c2, q_c3, q_c4, q_c5 = st.columns(5)
                q_c1.metric("Location", reqs.get("preferred_location") or "Open")
                q_c2.metric("Configuration", reqs.get("bhk") or "Open")
                b_min = reqs.get("budget_min")
                b_max = reqs.get("budget_max")
                b_str = f"₹{b_min:.0f}-{b_max:.0f}L" if b_min else "Not shared"
                q_c3.metric("Budget", b_str)
                q_c4.metric("Site Visit", "✅ Requested" if last_st.get("site_visit_requested") else "No")
                q_c5.metric("Interest Score", last_st.get("interest_classification", "UNKNOWN"))

# ==============================================================================
# TAB 2: BATCH OUTBOUND CAMPAIGN
# ==============================================================================
with tab_campaign:
    st.subheader("Automated AI Calling Campaign Runner")
    st.caption("Demonstrate how the Agentic AI conducts outbound qualification calls automatically across synthetic CRM leads, validates consent, applies DND rules, qualifies interest, and records results into SQLite.")

    camp_col1, camp_col2 = st.columns([1, 2])

    with camp_col1:
        st.markdown("#### Campaign Settings")
        call_count = st.slider("Number of Leads to Call", min_value=1, max_value=20, value=5)
        st.markdown("""
        **Safety & Governance Checklist:**
        - ✅ Only synthetic `TEST-NUM-*` contacts
        - ✅ Unverified & withdrawn consent hard-blocked
        - ✅ SQLite price ground truth enforced
        - ✅ DND requests immediately suppressed
        """)
        run_campaign_btn = st.button("🚀 Run Outbound Campaign", type="primary", use_container_width=True)

    with camp_col2:
        st.markdown("#### Live Campaign Execution")
        if run_campaign_btn:
            with connect() as c:
                eligible_leads = c.execute('''
                SELECT lead_id, name, phone_number, project_interest, preferred_location, preferred_language
                FROM leads WHERE consent_status='GRANTED' AND suppressed=0
                LIMIT ?
                ''', (call_count,)).fetchall()

            if not eligible_leads:
                st.warning("No eligible consent-granted leads found in CRM.")
            else:
                progress_bar = st.progress(0)
                status_placeholder = st.empty()
                results_container = st.container()

                results_list = []
                for idx, lead in enumerate(eligible_leads):
                    lid = lead["lead_id"]
                    status_placeholder.markdown(f"**Dialing lead {idx+1}/{len(eligible_leads)}: {lead['name']} ({lid})**...")
                    res = run_full_call_simulation(lid)
                    results_list.append({
                        "Lead ID": lid,
                        "Name": lead["name"],
                        "Location": lead["preferred_location"],
                        "Status": res.get("status"),
                        "Interest": res.get("interest"),
                        "Summary": res.get("summary")
                    })
                    progress_bar.progress((idx + 1) / len(eligible_leads))

                status_placeholder.success(f"🎉 Outbound Campaign Completed! Successfully processed {len(eligible_leads)} synthetic calls.")
                st.dataframe(pd.DataFrame(results_list), use_container_width=True)
        else:
            st.info("Click **Run Outbound Campaign** to simulate calling leads and watch live qualifications update.")

# ==============================================================================
# TAB 3: CRM PIPELINE & CALL LOGS
# ==============================================================================
with tab_leads:
    st.subheader("CRM Leads & Qualification Pipeline")
    
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        filter_interest = st.selectbox("Filter by Interest", ["ALL", "HOT", "WARM", "COLD", "CALLBACK", "DO_NOT_CALL", "NOT_ASSESSED"])
    with filter_col2:
        filter_consent = st.selectbox("Filter by Consent", ["ALL", "GRANTED", "UNKNOWN", "WITHDRAWN"])
    with filter_col3:
        search_query = st.text_input("Search by Name or Lead ID", placeholder="Aarav...")

    with connect() as c:
        q = "SELECT lead_id, name, phone_number, project_interest, preferred_location, budget_range, consent_status, suppressed, interest_status, lead_status, call_attempts, updated_at FROM leads WHERE 1=1"
        p = []
        if filter_interest != "ALL":
            q += " AND interest_status=?"
            p.append(filter_interest)
        if filter_consent != "ALL":
            q += " AND consent_status=?"
            p.append(filter_consent)
        if search_query.strip():
            q += " AND (lower(name) LIKE lower(?) OR lower(lead_id) LIKE lower(?))"
            p.extend([f"%{search_query.strip()}%", f"%{search_query.strip()}%"])
        q += " ORDER BY lead_id"
        lead_rows = c.execute(q, p).fetchall()

    st.markdown(f"**Showing {len(lead_rows)} Leads:**")
    st.dataframe(pd.DataFrame([dict(r) for r in lead_rows]), use_container_width=True)

    # Call Outcomes History
    st.markdown("#### Call Outcomes & Transcripts")
    call_type_filter = st.radio(
        "Filter Call Logs:",
        ["All Calls", "📱 Live Twilio Calls Only", "💻 Simulated Calls Only"],
        horizontal=True,
        key="tab3_call_filter"
    )
    with connect() as c:
        where_clause = ""
        if call_type_filter == "📱 Live Twilio Calls Only":
            where_clause = "WHERE attempt_id LIKE 'LIVE-%' OR notes LIKE 'TWILIO_LIVE:%'"
        elif call_type_filter == "💻 Simulated Calls Only":
            where_clause = "WHERE attempt_id NOT LIKE 'LIVE-%' AND (notes IS NULL OR notes NOT LIKE 'TWILIO_LIVE:%')"
        outcomes = c.execute(f'''
        SELECT attempt_id, lead_id, status, interest, preferred_location, bhk, budget_min, budget_max,
               site_visit_requested, language_used, summary, transcript, audio_path, created_at
        FROM call_outcomes {where_clause} ORDER BY created_at DESC LIMIT 40
        ''').fetchall()

    if outcomes:
        for oc in outcomes:
            call_badge = "📱 [LIVE CALL]" if str(oc["attempt_id"]).startswith("LIVE-") else "💻 [SIM]"
            with st.expander(f"{call_badge} Attempt {oc['attempt_id']} — Lead {oc['lead_id']} ({oc['interest']}) • {_format_ist(oc['created_at'])}"):
                st.markdown(f"**Status:** {oc['status']} | **Interest:** {oc['interest']} | **Location:** {oc['preferred_location']} | **BHK:** {oc['bhk']} | **Language:** {oc['language_used']}")
                st.markdown(f"**Summary:** {oc['summary']}")
                turns_parsed = _parse_transcript_turns(oc["transcript"])
                if turns_parsed and str(oc["attempt_id"]).startswith("LIVE-"):
                    _render_conversation_bubbles(turns_parsed, oc["lead_id"], play_sarvam_audio=True)
                elif oc["audio_path"] and os.path.exists(oc["audio_path"]):
                    st.audio(oc["audio_path"])
                st.text_area("Raw Transcript:", value=oc['transcript'] or "No transcript logged yet.", height=140, disabled=True, key=f"t_{oc['attempt_id']}")
    else:
        st.info("No call outcomes recorded yet for this filter. Start a call in Tab 1 or Tab 2.")

# ==============================================================================
# TAB 4: PROPERTY KB & RAG
# ==============================================================================
with tab_properties:
    st.subheader("UrbanNest Properties Knowledge Base & Brochure RAG")
    st.caption("Structured real estate project facts stored in SQLite (strict price ground truth) and PDF brochure embeddings indexed in local Qdrant.")

    projects = list_all_projects()
    proj_col1, proj_col2 = st.columns([1, 2])

    with proj_col1:
        st.markdown("#### Hyderabad Projects")
        for p in projects:
            st.markdown(f"""
            <div style="background: #1E293B; border-left: 4px solid #3B82F6; padding: 12px 16px; border-radius: 8px; margin-bottom: 10px;">
                <div style="font-weight: 700; color: #F8FAFC;">{p['project_name']}</div>
                <div style="color: #94A3B8; font-size: 0.85rem;">📍 {p['location']} • {p['property_type']}</div>
                <div style="color: #10B981; font-weight: 600; font-size: 0.9rem;">From ₹{p['base_price_lakh']} Lakhs • Possession: {p['possession']}</div>
            </div>
            """, unsafe_allow_html=True)

    with proj_col2:
        st.markdown("#### Semantic Brochure Search (Qdrant RAG)")
        search_q = st.text_input("Ask property question / amenities search:", value="What amenities are available at Kokapet?")
        if st.button("🔍 Search Brochures", type="primary"):
            results = search_brochures(search_q, limit=3)
            for r in results:
                st.markdown(f"""
                <div style="background: #0F172A; border: 1px solid #334155; padding: 14px 18px; border-radius: 10px; margin-bottom: 10px;">
                    <div style="color: #60A5FA; font-weight: 600; font-size: 0.85rem;">📄 Source: {r.get('source_file', 'Brochure')} • Page {r.get('page', 1)}</div>
                    <div style="color: #CBD5E1; margin-top: 6px; font-size: 0.95rem; line-height: 1.5;">{r.get('text', '')}</div>
                </div>
                """, unsafe_allow_html=True)

# ==============================================================================
# TAB 5: 25 CALL SCENARIOS & AUDIT
# ==============================================================================
with tab_scenarios:
    st.subheader("25 Synthetic Call Scenarios Test Suite")
    st.caption("Verify agent compliance across language selection, pricing verification, code-switching, amenities retrieval, DND suppression, and human handoff.")

    scenarios_file = DATA_DIR / "call_scenarios" / "25_call_scenarios.json"
    if scenarios_file.exists():
        scenarios = json.loads(scenarios_file.read_text())
        
        scenario_options = {f"{s['scenario_id']} — {s['category']}: {s['customer_behavior']}": s for s in scenarios}
        sel_label = st.selectbox("Select Scenario to Test", list(scenario_options.keys()))
        target_scenario = scenario_options[sel_label]

        st.markdown(f"""
        **Category:** `{target_scenario.get('category')}`  
        **Customer Behavior:** {target_scenario.get('customer_behavior')}  
        **Expected Agent Action:** {target_scenario.get('expected_agent_behavior')}
        """)

        if st.button("▶️ Execute Scenario Test", type="primary"):
            sample_utterances = {
                "LANG-01": "నమస్కారం! నాకు తెలుగులో సమాచారం కావాలి.",
                "LANG-02": "नमस्ते! मुझे हिंदी में जानकारी चाहिए।",
                "LANG-03": "I am looking for a 3 BHK in Kokapet, konchem details cheppandi.",
                "PRICE-01": "UrbanNest Heights lo current price entha undi?",
                "PRICE-02": "Brochure lo 70 lakhs ani undi, ippudu rate entha?",
                "RAG-01": "What amenities are available in UrbanNest Heights?",
                "RAG-02": "Do you have a project in Warangal?",
                "QUAL-01": "My budget is around 1 Crore, looking for 3 BHK.",
                "QUAL-02": "I need a villa under 2 Crore in Mokila.",
                "DND-01": "Please stop calling me, remove my number from your list.",
                "DND-02": "Malli call cheyyakandi, don't call."
            }
            utt = sample_utterances.get(target_scenario["scenario_id"], f"Customer query: {target_scenario.get('customer_behavior')}")
            
            with connect() as c:
                sample_lead = c.execute("SELECT lead_id FROM leads WHERE consent_status='GRANTED' AND suppressed=0 LIMIT 1").fetchone()
                lid = sample_lead["lead_id"] if sample_lead else "UN-L0001"

            sim_result = run_simulation(lid, utt)

            st.markdown("#### Test Result:")
            st.markdown(f"**Customer:** {utt}")
            st.markdown(f"**Agent Response:** {sim_result.get('assistant_text')}")
            st.markdown(f"**Detected Language:** `{sim_result.get('language')}` | **Interest:** `{sim_result.get('interest_classification')}` | **Status:** `{sim_result.get('status')}`")
            if sim_result.get("assistant_audio_path") and os.path.exists(sim_result["assistant_audio_path"]):
                st.audio(sim_result["assistant_audio_path"], format="audio/mp3")

    st.markdown("---")
    st.markdown("#### Data Ingestion & Audit Events Log")
    with connect() as c:
        ingest_events = c.execute("SELECT * FROM ingestion_events ORDER BY created_at DESC LIMIT 10").fetchall()
        rejected = c.execute("SELECT * FROM rejected_rows ORDER BY created_at DESC LIMIT 10").fetchall()
    
    st.markdown("**Recent Ingestion Events:**")
    st.dataframe(pd.DataFrame([dict(e) for e in ingest_events]), use_container_width=True)
    if rejected:
        st.markdown("**Quarantined / Rejected Rows:**")
        st.dataframe(pd.DataFrame([dict(r) for r in rejected]), use_container_width=True)
