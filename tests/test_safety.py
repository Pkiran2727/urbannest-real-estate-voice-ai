import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.db import init_db, connect
from app.tools import tool_check_eligibility, tool_get_property_details
from app.qualification import Qualification, save_outcome, extract_qualification_from_text
from app.api import app
from app import config

@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    test_db = tmp_path / "test_urbannest.db"
    monkeypatch.setattr(config, "DB_PATH", test_db)
    init_db(test_db)
    with connect(test_db) as c:
        c.execute("DELETE FROM call_outcomes")
        c.execute("DELETE FROM leads")
        c.execute("INSERT INTO leads(lead_id, name, phone_number, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call) VALUES('T1', 'Test Allowed', 'TEST-NUM-001', 'GRANTED', 1, 0, 0, 0)")
        c.execute("INSERT INTO leads(lead_id, name, phone_number, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call) VALUES('T2', 'Test Unknown', 'TEST-NUM-002', 'UNKNOWN', 1, 0, 1, 0)")
        c.execute("INSERT INTO leads(lead_id, name, phone_number, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call) VALUES('T3', 'Test Real blocked', '+919876543210', 'GRANTED', 0, 0, 0, 0)")
        c.commit()
    yield test_db

def test_only_granted_unsuppressed_synthetic_lead_passes():
    assert tool_check_eligibility("T1")["eligible"] is True
    assert tool_check_eligibility("T2")["eligible"] is False
    assert tool_check_eligibility("T3")["eligible"] is False

def test_do_not_call_suppresses_future_eligibility():
    save_outcome("T1", Qualification(status="DO_NOT_CALL", interest="DO_NOT_CALL"))
    assert tool_check_eligibility("T1")["eligible"] is False

def test_unknown_lead_blocked():
    assert tool_check_eligibility("MISSING")["eligible"] is False

def test_api_health_and_dial_prohibited(monkeypatch):
    import app.api as api_mod
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", False)
    client = TestClient(app)
    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.json()["live_dial_allowed"] is False

    res_dial = client.post("/dial", json={"to_number": "+910000000000"})
    assert res_dial.status_code == 403
    assert "disabled" in res_dial.json()["detail"].lower() or "prohibited" in res_dial.json()["detail"].lower()

def test_live_dial_strict_10_point_safety_gates(monkeypatch):
    import app.api as api_mod
    from app import tools as tools_mod

    # Add a real-looking non-synthetic test lead, a revoked-consent lead, and a DND lead in temp DB
    with connect(config.DB_PATH) as c:
        c.execute("""
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call, preferred_language
            ) VALUES(
                'REAL-OK', 'Real Consented', '+919876543211', 'GRANTED', 'Web Form', '2026-12-01', 'Property Sales Call',
                0, 1, 0, 0, 'Telugu'
            )
        """)
        c.execute("""
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(
                'REAL-NOEVID', 'Real No Evidence', '+919876543212', 'GRANTED', '', '', '',
                0, 1, 0, 0
            )
        """)
        c.execute("""
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(
                'REAL-DND', 'Real DND', '+919876543213', 'GRANTED', 'Web Form', '2026-12-01', 'Sales',
                0, 1, 1, 1
            )
        """)
        c.commit()

    client = TestClient(app)

    # 1. Global LIVE_DIAL_ALLOWED=false rejects even eligible real lead
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", False)
    r_disabled = client.post("/dial", json={"to_number": "+919876543211", "lead_id": "REAL-OK", "host_url": "https://example.com"})
    assert r_disabled.status_code == 403

    # Enable global flag & fake creds strictly in memory to test per-lead gates
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", True)
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "AC_TEST")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "TOK_TEST")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "+15005550006")

    # 2. Synthetic lead (T1) must be rejected from live dial
    r_synth = client.post("/dial", json={"to_number": "+919876543211", "lead_id": "T1", "host_url": "https://example.com"})
    assert r_synth.status_code == 403
    assert "synthetic" in r_synth.json()["detail"].lower()

    # 3. Consent-revoked / unknown lead (T2) must be rejected
    r_consent = client.post("/dial", json={"to_number": "+919876543212", "lead_id": "T2", "host_url": "https://example.com"})
    assert r_consent.status_code == 403

    # 4. Missing consent evidence must be rejected
    r_evid = client.post("/dial", json={"to_number": "+919876543212", "lead_id": "REAL-NOEVID", "host_url": "https://example.com"})
    assert r_evid.status_code == 403
    assert "evidence" in r_evid.json()["detail"].lower()

    # 5. DND / suppressed lead must be rejected
    r_dnd = client.post("/dial", json={"to_number": "+919876543213", "lead_id": "REAL-DND", "host_url": "https://example.com"})
    assert r_dnd.status_code == 403
    assert "dnd" in r_dnd.json()["detail"].lower() or "suppressed" in r_dnd.json()["detail"].lower()

    # 6. Dedicated helper passes ONLY when all 10 criteria are met
    gate_ok = tools_mod.tool_check_live_dial_eligibility(
        "REAL-OK",
        target_number="+919876543211",
        global_live_dial_allowed=True,
        credentials_configured=True,
    )
    assert gate_ok["eligible"] is True
    assert gate_ok["status_label"] == "Eligible for Live Calling"


def test_read_only_endpoints_and_simulator_language_override():
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/leads").status_code == 200
    assert client.get("/leads/T1").status_code == 200
    assert client.get("/projects").status_code == 200
    assert client.get("/outcomes").status_code == 200
    assert client.get("/audit").status_code == 200
    sys_res = client.get("/system/status")
    assert sys_res.status_code == 200
    assert "database" in sys_res.json() and "telephony" in sys_res.json()

    # Simulator language override returns greeting + audio without mutating lead's stored preferred_language
    start_res = client.post("/call/start?lead_id=T1&language=English")
    assert start_res.status_code == 200
    body = start_res.json()
    assert body["language"] == "English"
    assert "UrbanNest Properties" in body["assistant_greeting"]
    assert "assistant_audio_path" in body
    assert body["turns"][0]["audio"] == body["assistant_audio_path"]

    # Confirm stored preferred_language on T1 was NOT mutated to English
    with connect(config.DB_PATH) as c:
        pref = c.execute("SELECT preferred_language FROM leads WHERE lead_id='T1'").fetchone()[0]
    assert pref == "Telugu"


def test_qualification_extraction_heuristics():
    # Test DND detection in Telugu and English
    q1 = extract_qualification_from_text("నాకు కాల్స్ చేయకండి, నా నంబర్ తీసేయండి.")
    assert q1.status == "DO_NOT_CALL"
    assert q1.interest == "DO_NOT_CALL"

    # Test Hot lead detection with Telugu location, BHK, budget, site visit
    q_te = extract_qualification_from_text("కోకాపేట్ లో 3 BHK కావాలి, బడ్జెట్ 1 కోటి, ఈ ఆదివారం సైట్ విజిట్ వస్తాను")
    assert q_te.preferred_location == "Kokapet"
    assert q_te.bhk == "3 BHK"
    assert q_te.site_visit_requested is True
    assert q_te.interest == "HOT"

    # Test Hot lead detection in English
    q2 = extract_qualification_from_text("Looking for 3 BHK in Kokapet with budget around 1 Crore. Can I do site visit on Sunday?")
    assert q2.preferred_location == "Kokapet"
    assert q2.bhk == "3 BHK"
    assert q2.site_visit_requested is True
    assert q2.interest == "HOT"

    # Test Customer rental inquiry is NOT misclassified by assistant's reply about Kokapet 3 BHK
    rental_turns = [
        {"role": "customer", "text": "లాక్ కోసం కాదు రెంట్ కోసం ఏదైనా చూస్తున్నారు"},
        {"role": "assistant", "text": "కోకాపేట్ అర్బన్ నెస్ట్ హైట్స్ లో 3 బీహెచ్ కే ధర 108.9 లక్షలు అండీ."}
    ]
    q_rent = extract_qualification_from_text(rental_turns)
    assert q_rent.preferred_location is None
    assert q_rent.bhk is None
    assert q_rent.interest != "HOT"
