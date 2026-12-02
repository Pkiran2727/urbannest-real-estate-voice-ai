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
