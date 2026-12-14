import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.db import init_db, connect
from app.tools import tool_check_eligibility, tool_get_property_details
from app.qualification import Qualification, save_outcome, extract_qualification_from_text
from app.api import app
from app import config

TEST_OPERATOR_TOKEN = "test-operator-token-secret"


def _authed_client():
    import app.api as api_mod
    return TestClient(api_mod.app, headers={"Authorization": f"Bearer {TEST_OPERATOR_TOKEN}"})


@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    import app.api as api_mod
    test_db = tmp_path / "test_urbannest.db"
    monkeypatch.setattr(config, "DB_PATH", test_db)
    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)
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
    client = _authed_client()
    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.json()["live_dial_allowed"] is False
    assert "database" not in res_health.json()

    res_dial = client.post("/dial", json={"to_number": "+910000000000"})
    assert res_dial.status_code == 403
    assert "disabled" in res_dial.json()["detail"].lower() or "prohibited" in res_dial.json()["detail"].lower()

def test_live_dial_strict_10_point_safety_gates(monkeypatch):
    import sys, types
    from datetime import datetime, timedelta, timezone
    import app.api as api_mod
    from app import tools as tools_mod

    now_iso = datetime.now(timezone.utc).isoformat()
    future_iso = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()

    # Seed comprehensive non-synthetic & edge-case leads in isolated temp DB
    with connect(config.DB_PATH) as c:
        rows = [
            ("REAL-OK", "Real Consented", "+919876543211", "GRANTED", "Web Form", now_iso, "Property Sales Call", 0, 1, 0, 0),
            ("REAL-NOEVID", "Real No Evidence", "+919876543212", "GRANTED", "", "", "", 0, 1, 0, 0),
            ("REAL-BADTS", "Real Bad Timestamp", "+919876543213", "GRANTED", "Web Form", "not-a-timestamp", "Property Sales Call", 0, 1, 0, 0),
            ("REAL-FUTTS", "Real Future Timestamp", "+919876543214", "GRANTED", "Web Form", future_iso, "Property Sales Call", 0, 1, 0, 0),
            ("REAL-BADPURP", "Real Wrong Purpose", "+919876543215", "GRANTED", "Web Form", now_iso, "Newsletter Marketing Only", 0, 1, 0, 0),
            ("REAL-DND", "Real DND", "+919876543216", "GRANTED", "Web Form", now_iso, "Property Sales Call", 0, 1, 1, 1),
            ("REAL-NOLIVE", "Real Lead Live Disabled", "+919876543217", "GRANTED", "Web Form", now_iso, "Property Sales Call", 0, 0, 0, 0),
            ("REAL-NOPLUS", "Real No Plus", "919876543218", "GRANTED", "Web Form", now_iso, "Property Sales Call", 0, 1, 0, 0),
            ("REAL-TESTNUM", "Real TestNum", "TEST-NUM-999", "GRANTED", "Web Form", now_iso, "Property Sales Call", 0, 1, 0, 0),
        ]
        c.executemany("""
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
        """, rows)
        c.commit()

    # Mock Twilio SDK completely so ZERO real network/PSTN calls can occur
    twilio_calls_created = []

    class FakeCall:
        sid = "CA_MOCK_SAFE_001"

    class FakeCallsResource:
        def create(self, **kwargs):
            twilio_calls_created.append(kwargs)
            return FakeCall()

    class FakeClient:
        def __init__(self, sid, token):
            self.calls = FakeCallsResource()

    fake_twilio_rest = types.ModuleType("twilio.rest")
    fake_twilio_rest.Client = FakeClient
    fake_twilio_pkg = types.ModuleType("twilio")
    fake_twilio_pkg.rest = fake_twilio_rest
    monkeypatch.setitem(sys.modules, "twilio", fake_twilio_pkg)
    monkeypatch.setitem(sys.modules, "twilio.rest", fake_twilio_rest)

    client = _authed_client()

    # 1. Global live dialing disabled
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", False)
    r1 = client.post("/dial", json={"to_number": "+919876543211", "lead_id": "REAL-OK", "host_url": "https://example.com"})
    assert r1.status_code == 403
    assert len(twilio_calls_created) == 0

    # 2. Missing Twilio credentials
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", True)
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "")
    r2 = client.post("/dial", json={"to_number": "+919876543211", "lead_id": "REAL-OK", "host_url": "https://example.com"})
    assert r2.status_code == 403
    assert len(twilio_calls_created) == 0

    # Configure fake creds in memory
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "AC_MOCK")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "TOK_MOCK")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "+15005550006")

    # 3. Unknown lead ID
    assert client.post("/dial", json={"to_number": "+919876543211", "lead_id": "UNKNOWN-999", "host_url": "https://example.com"}).status_code == 403

    # 4. Synthetic lead
    r4 = client.post("/dial", json={"to_number": "+919876543211", "lead_id": "T1", "host_url": "https://example.com"})
    assert r4.status_code == 403 and "synthetic" in r4.json()["detail"].lower()

    # 5. DND / suppressed lead
    r5 = client.post("/dial", json={"to_number": "+919876543216", "lead_id": "REAL-DND", "host_url": "https://example.com"})
    assert r5.status_code == 403 and "dnd" in r5.json()["detail"].lower()

    # 6. Consent not granted
    assert client.post("/dial", json={"to_number": "+919876543211", "lead_id": "T2", "host_url": "https://example.com"}).status_code == 403

    # 7. Missing consent evidence
    r7 = client.post("/dial", json={"to_number": "+919876543212", "lead_id": "REAL-NOEVID", "host_url": "https://example.com"})
    assert r7.status_code == 403 and "missing" in r7.json()["detail"].lower()

    # 8. Invalid / future consent timestamp
    assert client.post("/dial", json={"to_number": "+919876543213", "lead_id": "REAL-BADTS", "host_url": "https://example.com"}).status_code == 403
    assert client.post("/dial", json={"to_number": "+919876543214", "lead_id": "REAL-FUTTS", "host_url": "https://example.com"}).status_code == 403

    # 9. Invalid or unapproved consent purpose
    r9 = client.post("/dial", json={"to_number": "+919876543215", "lead_id": "REAL-BADPURP", "host_url": "https://example.com"})
    assert r9.status_code == 403 and "purpose" in r9.json()["detail"].lower()

    # 10. Lead-level live_dial_allowed=0
    assert client.post("/dial", json={"to_number": "+919876543217", "lead_id": "REAL-NOLIVE", "host_url": "https://example.com"}).status_code == 403

    # 11. Target number different from stored lead number
    r11 = client.post("/dial", json={"to_number": "+919999999999", "lead_id": "REAL-OK", "host_url": "https://example.com"})
    assert r11.status_code == 403 and "match" in r11.json()["detail"].lower()

    # 12. Phone number without '+'
    assert client.post("/dial", json={"to_number": "919876543211", "lead_id": "REAL-OK", "host_url": "https://example.com"}).status_code == 403
    assert client.post("/dial", json={"to_number": "919876543218", "lead_id": "REAL-NOPLUS", "host_url": "https://example.com"}).status_code == 403

    # 13. TEST-NUM target
    assert client.post("/dial", json={"to_number": "TEST-NUM-999", "lead_id": "REAL-TESTNUM", "host_url": "https://example.com"}).status_code == 403

    # Confirm NO rejected request ever invoked Twilio
    assert len(twilio_calls_created) == 0

    # 14. Valid E.164 phone number matching stored DB lead with all checks satisfied
    r14 = client.post("/dial", json={"to_number": "+91 98765-43211", "lead_id": "REAL-OK", "host_url": "https://example.com"})
    assert r14.status_code == 200
    assert r14.json()["to"] == "+919876543211"
    assert len(twilio_calls_created) == 1
    assert twilio_calls_created[0]["to"] == "+919876543211"


def test_read_only_endpoints_and_simulator_language_override(monkeypatch):
    import app.api as api_mod

    # Mock TTS so tests never depend on internet connectivity
    tts_calls = []

    def fake_generate_voice_audio(text: str, language: str = "Telugu") -> str:
        tts_calls.append((text, language))
        return f"/tmp/mock_{language.lower()}.mp3"

    monkeypatch.setattr(api_mod, "generate_voice_audio", fake_generate_voice_audio)

    client = _authed_client()

    assert client.get("/health").status_code == 200
    assert client.get("/leads").status_code == 200
    assert client.get("/leads/T1").status_code == 200
    assert client.get("/projects").status_code == 200
    assert client.get("/outcomes").status_code == 200
    assert client.get("/audit").status_code == 200
    sys_res = client.get("/system/status")
    assert sys_res.status_code == 200
    sys_json = sys_res.json()
    assert "simulator_tts" in sys_json and "gTTS" in sys_json["simulator_tts"]["provider"]

    # Test Telugu, English, and Hindi simulator greeting behavior
    for lang, marker in [("Telugu", "నమస్కారం"), ("English", "UrbanNest Properties"), ("Hindi", "नमस्ते")]:
        start_res = client.post(f"/call/start?lead_id=T1&language={lang}")
        assert start_res.status_code == 200
        body = start_res.json()
        assert body["language"] == lang
        assert marker in body["assistant_greeting"]
        assert body["assistant_audio_path"] == f"/tmp/mock_{lang.lower()}.mp3"
        assert body["turns"][0]["audio"] == body["assistant_audio_path"]

    assert len(tts_calls) == 3

    # Confirm stored preferred_language on T1 was NOT mutated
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


def test_consent_timestamp_and_expiry_policy_consistency(tmp_path, monkeypatch):
    import json
    import subprocess
    from datetime import datetime, timedelta, timezone
    from app.tools import tool_check_live_dial_eligibility

    now_utc = datetime.now(timezone.utc)
    ts_utc_z = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_pos_offset = now_utc.astimezone(timezone(timedelta(hours=5, minutes=30))).isoformat()
    ts_neg_offset = now_utc.astimezone(timezone(timedelta(hours=-5))).isoformat()
    ts_naive = now_utc.strftime("%Y-%m-%dT%H:%M:%S")
    ts_date_only = now_utc.strftime("%Y-%m-%d")
    ts_45d_old = (now_utc - timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_400d_old = (now_utc - timedelta(days=400)).strftime("%Y-%m-%dT%H:%M:%SZ")

    with connect(config.DB_PATH) as c:
        rows = [
            ("TS-Z", "TS Z", "+919876500001", "GRANTED", "Web Form", ts_utc_z, "Property Sales Call", 0, 1, 0, 0),
            ("TS-POS", "TS Pos", "+919876500002", "GRANTED", "Web Form", ts_pos_offset, "Property Sales Call", 0, 1, 0, 0),
            ("TS-NEG", "TS Neg", "+919876500003", "GRANTED", "Web Form", ts_neg_offset, "Property Sales Call", 0, 1, 0, 0),
            ("TS-NAIVE", "TS Naive", "+919876500004", "GRANTED", "Web Form", ts_naive, "Property Sales Call", 0, 1, 0, 0),
            ("TS-DATE", "TS Date", "+919876500005", "GRANTED", "Web Form", ts_date_only, "Property Sales Call", 0, 1, 0, 0),
            ("TS-45D", "TS 45d", "+919876500006", "GRANTED", "Web Form", ts_45d_old, "Property Sales Call", 0, 1, 0, 0),
            ("TS-400D", "TS 400d", "+919876500007", "GRANTED", "Web Form", ts_400d_old, "Property Sales Call", 0, 1, 0, 0),
            ("FMT-PHONE", "Formatted Phone", "+91 98765-00008", "GRANTED", "Web Form", ts_utc_z, "Property Sales Call", 0, 1, 0, 0),
        ]
        c.executemany("""
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
        """, rows)
        c.commit()

    # Backend checks
    assert tool_check_live_dial_eligibility("TS-Z", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is True
    assert tool_check_live_dial_eligibility("TS-POS", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is True
    assert tool_check_live_dial_eligibility("TS-NEG", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is True

    naive_res = tool_check_live_dial_eligibility("TS-NAIVE", global_live_dial_allowed=True, credentials_configured=True)
    assert naive_res["eligible"] is False and naive_res["status_label"] == "Blocked — Consent"

    date_res = tool_check_live_dial_eligibility("TS-DATE", global_live_dial_allowed=True, credentials_configured=True)
    assert date_res["eligible"] is False and date_res["status_label"] == "Blocked — Consent"

    expired_res = tool_check_live_dial_eligibility("TS-400D", global_live_dial_allowed=True, credentials_configured=True)
    assert expired_res["eligible"] is False and expired_res["status_label"] == "Blocked — Consent"

    # Configurable expiry via config.CONSENT_MAX_AGE_DAYS
    monkeypatch.setattr(config, "CONSENT_MAX_AGE_DAYS", 90)
    assert tool_check_live_dial_eligibility("TS-45D", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is True
    monkeypatch.setattr(config, "CONSENT_MAX_AGE_DAYS", 30)
    assert tool_check_live_dial_eligibility("TS-45D", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is False
    monkeypatch.setattr(config, "CONSENT_MAX_AGE_DAYS", 0)
    assert tool_check_live_dial_eligibility("TS-Z", global_live_dial_allowed=True, credentials_configured=True)["eligible"] is False
    monkeypatch.setattr(config, "CONSENT_MAX_AGE_DAYS", 365)

    # Formatted stored phone number normalization & matching
    fmt_ok = tool_check_live_dial_eligibility(
        "FMT-PHONE", target_number="+919876500008", global_live_dial_allowed=True, credentials_configured=True
    )
    assert fmt_ok["eligible"] is True and fmt_ok["target_number"] == "+919876500008"

    # Frontend parity check: transpile eligibility.ts with esbuild (Node 20+ compatible)
    root_dir = Path(__file__).resolve().parents[1]
    elig_path = root_dir / "frontend" / "src" / "lib" / "eligibility.ts"
    esbuild_bin = root_dir / "frontend" / "node_modules" / ".bin" / "esbuild"
    if not esbuild_bin.exists():
        raise RuntimeError(
            f"Missing frontend test prerequisite: {esbuild_bin}. "
            "Run 'cd frontend && npm ci' before running pytest."
        )
    compiled_js = tmp_path / "eligibility.mjs"
    subprocess.run(
        [str(esbuild_bin), str(elig_path), "--format=esm", f"--outfile={compiled_js}"],
        check=True,
        capture_output=True,
        text=True,
    )
    node_script = f"""
import {{ evaluateLiveEligibility, normalizeE164, isStrictE164 }} from {json.dumps(compiled_js.as_uri())};

const baseLead = (overrides) => ({{
  lead_id: "L1",
  name: "Test",
  phone_number: "+919876500001",
  consent_status: "GRANTED",
  consent_source: "Web Form",
  consent_timestamp: {json.dumps(ts_utc_z)},
  consent_purpose: "Property Sales Call",
  is_synthetic: 0,
  live_dial_allowed: 1,
  suppressed: 0,
  do_not_call: 0,
  ...overrides,
}});

const checks = {{
  posOffset: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ consent_timestamp: {json.dumps(ts_pos_offset)} }}) }}),
  negOffset: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ consent_timestamp: {json.dumps(ts_neg_offset)} }}) }}),
  naive: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ consent_timestamp: {json.dumps(ts_naive)} }}) }}),
  dateOnly: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ consent_timestamp: {json.dumps(ts_date_only)} }}) }}),
  expiredDefault: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ consent_timestamp: {json.dumps(ts_400d_old)} }}) }}),
  config90: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, consentMaxAgeDays: 90, lead: baseLead({{ consent_timestamp: {json.dumps(ts_45d_old)} }}) }}),
  config30: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, consentMaxAgeDays: 30, lead: baseLead({{ consent_timestamp: {json.dumps(ts_45d_old)} }}) }}),
  formattedPhone: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ phone_number: "+91 98765-00008" }}), targetNumberInput: "+919876500008" }}),
  normalizedStr: normalizeE164("+91 (987) 650-0008"),
  strictOk: isStrictE164(normalizeE164("+91 98765-00008")),
  missingCreds: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: false, lead: baseLead({{}}) }}),
  synNull: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ is_synthetic: null }}) }}),
  synUndef: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ is_synthetic: undefined }}) }}),
  synStrZero: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ is_synthetic: "0" }}) }}),
  synTwo: evaluateLiveEligibility({{ liveDialAllowed: true, credentialsConfigured: true, lead: baseLead({{ is_synthetic: 2 }}) }}),
}};
console.log(JSON.stringify(checks));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    fe = json.loads(proc.stdout.strip())
    assert fe["posOffset"]["eligible"] is True
    assert fe["negOffset"]["eligible"] is True
    assert fe["naive"] == {"eligible": False, "label": "Blocked — Consent"}
    assert fe["dateOnly"] == {"eligible": False, "label": "Blocked — Consent"}
    assert fe["expiredDefault"] == {"eligible": False, "label": "Blocked — Consent"}
    assert fe["config90"]["eligible"] is True
    assert fe["config30"] == {"eligible": False, "label": "Blocked — Consent"}
    assert fe["formattedPhone"]["eligible"] is True
    assert fe["normalizedStr"] == "+919876500008" and fe["strictOk"] is True
    assert fe["missingCreds"] == {"eligible": False, "label": "Blocked — Telecom Credentials Missing"}
    for key in ("synNull", "synUndef", "synStrZero", "synTwo"):
        assert fe[key] == {"eligible": False, "label": "Blocked — Synthetic Record"}


def test_system_status_twilio_credentials_indicator(monkeypatch):
    import app.api as api_mod

    client = _authed_client()

    # Missing Twilio credentials reflected safely as boolean without leaking secrets
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", True)
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "")
    res_missing = client.get("/system/status")
    assert res_missing.status_code == 200
    body_missing = res_missing.json()
    assert body_missing["telephony"]["credentials_configured"] is False
    assert body_missing["telephony"]["status"] == "Not Configured"
    assert body_missing["consent_policy"]["max_age_days"] == api_mod.CONSENT_MAX_AGE_DAYS

    # Configured Twilio credentials reflected as True
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "AC_MOCK_123")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "TOK_MOCK_456")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "+15005550006")
    res_ok = client.get("/system/status")
    assert res_ok.status_code == 200
    body_ok = res_ok.json()
    assert body_ok["telephony"]["credentials_configured"] is True
    assert body_ok["telephony"]["status"] == "Live Dial Enabled"
    assert "AC_MOCK_123" not in res_ok.text and "TOK_MOCK_456" not in res_ok.text


def test_api_import_does_not_initialize_db_until_lifespan(tmp_path, monkeypatch):
    import importlib
    import app.api as api_mod

    isolated_db = tmp_path / "lifespan_only.db"
    monkeypatch.setattr(config, "DB_PATH", isolated_db)
    assert not isolated_db.exists()

    # Re-importing app.api must NOT create or initialize isolated_db
    importlib.reload(api_mod)
    assert not isolated_db.exists()

    # FastAPI lifespan startup initializes isolated_db cleanly
    with TestClient(api_mod.app) as client:
        res = client.get("/health")
        assert res.status_code == 200
    assert isolated_db.exists()


def test_strict_calendar_and_timezone_timestamp_parity(tmp_path):
    """Shared test vectors confirming identical calendar, leap-year, time, and TZ parsing in Python and TypeScript."""
    import json
    import subprocess
    from app.tools import _parse_consent_timestamp

    vectors = [
        # Must reject
        ("0000-01-01T00:00:00Z", False),
        ("2026-02-30T10:00:00Z", False),
        ("2026-02-29T10:00:00Z", False),
        ("2026-04-31T10:00:00Z", False),
        ("2026-06-31T10:00:00Z", False),
        ("2026-12-01T25:00:00Z", False),
        ("2026-12-01T10:60:00Z", False),
        ("2026-12-01T10:00:60Z", False),
        ("2026-12-01T10:00:00", False),
        ("2026-12-01T10:00:00+25:00", False),
        ("2026-12-01T10:00:00+10:60", False),
        ("2026-12-01", False),
        ("2026-12-01T10:00:00.1234567Z", False),
        ("not-a-timestamp", False),
        ("", False),
        # Must accept (valid ISO-8601 + explicit TZ + years 0001..9999 + leap-year + fractional seconds)
        ("0001-01-01T00:00:00Z", True),
        ("0099-12-31T23:59:59Z", True),
        ("2024-02-29T10:00:00Z", True),
        ("2026-12-01T10:00:00Z", True),
        ("2026-12-01T10:00:00+05:30", True),
        ("2026-12-01T10:00:00-05:00", True),
        ("2026-12-01T10:00:00+0530", True),
        ("2026-12-01 10:00:00.1Z", True),
        ("2026-12-01 10:00:00.123456Z", True),
        ("2026-12-01T10:00:00.999999Z", True),
    ]

    root_dir = Path(__file__).resolve().parents[1]
    elig_path = root_dir / "frontend" / "src" / "lib" / "eligibility.ts"
    esbuild_bin = root_dir / "frontend" / "node_modules" / ".bin" / "esbuild"
    if not esbuild_bin.exists():
        raise RuntimeError(
            f"Missing frontend test prerequisite: {esbuild_bin}. "
            "Run 'cd frontend && npm ci' before running pytest."
        )

    compiled_js = tmp_path / "eligibility_parity.mjs"
    subprocess.run(
        [str(esbuild_bin), str(elig_path), "--format=esm", f"--outfile={compiled_js}"],
        check=True,
        capture_output=True,
        text=True,
    )

    raw_inputs = [v[0] for v in vectors]
    node_script = f"""
import {{ parseConsentTimestamp }} from {json.dumps(compiled_js.as_uri())};
const inputs = {json.dumps(raw_inputs)};
const results = inputs.map((s) => {{
  const dt = parseConsentTimestamp(s);
  return dt ? dt.getTime() : null;
}});
console.log(JSON.stringify(results));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    fe_results = json.loads(proc.stdout.strip())

    for (ts_str, expected_valid), fe_ms in zip(vectors, fe_results):
        py_dt = _parse_consent_timestamp(ts_str)
        py_valid = py_dt is not None
        fe_valid = fe_ms is not None
        assert py_valid is expected_valid, f"Python mismatch for {ts_str!r}: got {py_valid}"
        assert fe_valid is expected_valid, f"Frontend mismatch for {ts_str!r}: got {fe_valid}"
        assert py_valid == fe_valid, f"Parity mismatch for {ts_str!r}: py={py_valid}, fe={fe_valid}"
        if expected_valid:
            # Verify UTC epoch milliseconds agree (within 1ms for microsecond truncation)
            py_ms = int(py_dt.timestamp() * 1000)
            assert abs(py_ms - fe_ms) <= 1, f"Epoch ms mismatch for {ts_str!r}: py={py_ms}, fe={fe_ms}"


def test_frontend_kpi_semantics_and_expiry_boundary(tmp_path):
    """Verify frontend KPI aggregation excludes do_not_call=1 from consentGrantedCount, separates synthetic/live counts, and enforces exact expiry boundary."""
    import json
    import subprocess
    from datetime import datetime, timedelta, timezone

    now_dt = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)
    now_ms = int(now_dt.timestamp() * 1000)
    exact_365d_ts = (now_dt - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    expired_365d_1s_ts = (now_dt - timedelta(days=365, seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    root_dir = Path(__file__).resolve().parents[1]
    elig_path = root_dir / "frontend" / "src" / "lib" / "eligibility.ts"
    esbuild_bin = root_dir / "frontend" / "node_modules" / ".bin" / "esbuild"
    if not esbuild_bin.exists():
        raise RuntimeError(f"Missing frontend test prerequisite: {esbuild_bin}. Run 'cd frontend && npm ci'.")

    compiled_js = tmp_path / "eligibility_kpi.mjs"
    subprocess.run(
        [str(esbuild_bin), str(elig_path), "--format=esm", f"--outfile={compiled_js}"],
        check=True,
        capture_output=True,
        text=True,
    )

    node_script = f"""
import {{ computeLeadKpiSummary, isConsentTimestampValid }} from {json.dumps(compiled_js.as_uri())};

const leads = [
  // 1. GRANTED + synthetic + not DND -> counted in consentGrantedCount & syntheticPreviewCount, NOT liveEligibleCount
  {{ lead_id: "L1", name: "Syn Granted", phone_number: "TEST-NUM-001", consent_status: "GRANTED", consent_source: "Web", consent_timestamp: {json.dumps(exact_365d_ts)}, consent_purpose: "Property Sales Call", is_synthetic: 1, live_dial_allowed: 1, suppressed: 0, do_not_call: 0, interest_status: "HOT" }},
  // 2. GRANTED + suppressed=0 + do_not_call=1 -> MUST NOT be counted in consentGrantedCount, MUST be in suppressedOrDndCount
  {{ lead_id: "L2", name: "DND Edge", phone_number: "+919876543210", consent_status: "GRANTED", consent_source: "Web", consent_timestamp: {json.dumps(exact_365d_ts)}, consent_purpose: "Property Sales Call", is_synthetic: 0, live_dial_allowed: 1, suppressed: 0, do_not_call: 1, interest_status: "DO_NOT_CALL" }},
  // 3. Real lead passing all 10 gates
  {{ lead_id: "L3", name: "Real Eligible", phone_number: "+919876543211", consent_status: "GRANTED", consent_source: "Web", consent_timestamp: {json.dumps(exact_365d_ts)}, consent_purpose: "Property Sales Call", is_synthetic: 0, live_dial_allowed: 1, suppressed: 0, do_not_call: 0, interest_status: "WARM" }},
  // 4. Real lead with expired consent (365d + 1s) -> counted in consentGrantedCount (status=GRANTED & not DND), NOT in liveEligibleCount
  {{ lead_id: "L4", name: "Expired Real", phone_number: "+919876543212", consent_status: "GRANTED", consent_source: "Web", consent_timestamp: {json.dumps(expired_365d_1s_ts)}, consent_purpose: "Property Sales Call", is_synthetic: 0, live_dial_allowed: 1, suppressed: 0, do_not_call: 0, interest_status: "COLD" }},
];

const kpiDisabled = computeLeadKpiSummary(leads, {{ liveDialAllowed: false, credentialsConfigured: true, consentMaxAgeDays: 365, nowMs: {now_ms} }});
const kpiEnabled = computeLeadKpiSummary(leads, {{ liveDialAllowed: true, credentialsConfigured: true, consentMaxAgeDays: 365, nowMs: {now_ms} }});
const boundaryExact = isConsentTimestampValid({json.dumps(exact_365d_ts)}, 365, {now_ms});
const boundaryExpired = isConsentTimestampValid({json.dumps(expired_365d_1s_ts)}, 365, {now_ms});

console.log(JSON.stringify({{ kpiDisabled, kpiEnabled, boundaryExact, boundaryExpired }}));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    res = json.loads(proc.stdout.strip())
    assert res["boundaryExact"] is True
    assert res["boundaryExpired"] is False
    assert res["kpiDisabled"]["totalLeads"] == 4
    assert res["kpiDisabled"]["consentGrantedCount"] == 3  # L1, L3, L4 (L2 excluded because do_not_call=1)
    assert res["kpiDisabled"]["suppressedOrDndCount"] == 1  # L2
    assert res["kpiDisabled"]["syntheticPreviewCount"] == 1  # L1
    assert res["kpiDisabled"]["liveEligibleCount"] == 0  # global live_dial_allowed=false
    assert res["kpiEnabled"]["liveEligibleCount"] == 1  # only L3 passes all 10 gates


def test_operator_auth_protects_operational_and_mutating_endpoints(monkeypatch):
    """Ensure operational, CRM, audit, and mutating routes fail closed without valid operator credentials."""
    import app.api as api_mod

    client = TestClient(api_mod.app)

    protected_calls = [
        ("GET", "/leads", None),
        ("GET", "/leads/T1", None),
        ("GET", "/audit", None),
        ("GET", "/outcomes", None),
        ("GET", "/live-calls", None),
        ("GET", "/system/status", None),
        ("GET", "/projects", None),
        ("GET", "/scenarios", None),
        ("POST", "/dial", {"to_number": "+919876543211", "lead_id": "T1", "host_url": "https://example.com"}),
        ("POST", "/campaign/run", {"count": 1}),
        ("POST", "/ingest", None),
        ("POST", "/build-property-db", None),
        ("POST", "/call/start?lead_id=T1", None),
        ("POST", "/call/turn", {"lead_id": "T1", "user_text": "hello"}),
        ("POST", "/simulate", {"lead_id": "T1", "user_text": "hello"}),
        ("POST", "/outcomes", {"lead_id": "T1", "outcome": {"status": "COMPLETED", "interest": "HOT"}}),
        ("GET", "/sim-audio/test.mp3", None),
    ]

    # 1. Fail closed with 503 when URBANNEST_OPERATOR_TOKEN is unconfigured
    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", "")
    assert client.get("/auth/session").json() == {"auth_configured": False, "authenticated": False, "csrf_token": None}
    for method, path, body in protected_calls:
        res = client.request(method, path, json=body)
        assert res.status_code == 503, f"Expected 503 for unconfigured auth on {method} {path}, got {res.status_code}"

    # 2. Fail closed with 401 when token is missing or invalid
    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)
    for method, path, body in protected_calls:
        res_missing = client.request(method, path, json=body)
        assert res_missing.status_code == 401, f"Expected 401 without creds on {method} {path}, got {res_missing.status_code}"
        res_bad = client.request(method, path, json=body, headers={"Authorization": "Bearer wrong-token"})
        assert res_bad.status_code == 401, f"Expected 401 with bad token on {method} {path}, got {res_bad.status_code}"

    # 3. /health remains accessible without leaking DB filesystem path
    h = client.get("/health")
    assert h.status_code == 200
    assert "database" not in h.json()

    # 4. HttpOnly session cookie workflow via /auth/session
    bad_login = client.post("/auth/session", json={"token": "wrong"})
    assert bad_login.status_code == 401

    ok_login = client.post("/auth/session", json={"token": TEST_OPERATOR_TOKEN})
    assert ok_login.status_code == 200
    assert ok_login.json()["authenticated"] is True
    csrf_tok = ok_login.json()["csrf_token"]
    assert csrf_tok
    assert "urbannest_session=" in ok_login.headers.get("set-cookie", "")
    assert "httponly" in ok_login.headers.get("set-cookie", "").lower()

    assert client.get("/auth/session").json() == {
        "auth_configured": True,
        "authenticated": True,
        "csrf_token": csrf_tok,
    }
    assert client.get("/leads").status_code == 200

    # 5. Logout clears and revokes session cookie
    assert client.delete("/auth/session", headers={"X-CSRF-Token": csrf_tok}).status_code == 200
    assert client.get("/leads").status_code == 401


def test_twilio_webhook_signature_validation(monkeypatch):
    """Ensure /twilio/voice and /twilio/respond enforce official X-Twilio-Signature even in simulation mode."""
    import app.api as api_mod
    from twilio.request_validator import RequestValidator

    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", False)
    monkeypatch.setattr(api_mod, "TWILIO_WEBHOOK_BASE_URL", "")
    monkeypatch.setattr(api_mod, "TRUST_PROXY_HEADERS", False)
    monkeypatch.setattr(api_mod, "synthesize_sarvam_telugu_audio", lambda text: None)
    monkeypatch.setattr(api_mod, "llm_reply", lambda speech, facts, lang, history=None: "Test response.")

    client = TestClient(api_mod.app)

    # 1. Fail closed if TWILIO_AUTH_TOKEN is missing
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "")
    assert client.post("/twilio/voice?lead_id=T1", data={"CallSid": "CA_SIG_001"}).status_code == 503
    assert client.post("/twilio/respond?lead_id=T1", data={"CallSid": "CA_SIG_001", "SpeechResult": "hi"}).status_code == 503

    # Configure mock Twilio auth token
    auth_tok = "mock_twilio_auth_token_123"
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", auth_tok)
    validator = RequestValidator(auth_tok)

    # 2. Missing X-Twilio-Signature rejected cleanly with 403 and no DB persistence
    assert client.post("/twilio/voice?lead_id=T1", data={"CallSid": "CA_NOSIG"}).status_code == 403
    assert client.post("/twilio/respond?lead_id=T1", data={"CallSid": "CA_NOSIG", "SpeechResult": "hello"}).status_code == 403
    with connect(config.DB_PATH) as c:
        cnt = c.execute("SELECT COUNT(*) FROM call_outcomes WHERE notes LIKE '%CA_NOSIG%'").fetchone()[0]
    assert cnt == 0

    # 3. Invalid X-Twilio-Signature rejected with 403
    assert client.post(
        "/twilio/voice?lead_id=T1",
        data={"CallSid": "CA_BADSIG"},
        headers={"X-Twilio-Signature": "invalid-signature-value"},
    ).status_code == 403

    # 4. Valid Twilio signature passes on /twilio/voice and /twilio/respond
    voice_params = {"CallSid": "CA_VALID_001"}
    voice_url = "http://testserver/twilio/voice?lead_id=T1"
    voice_sig = validator.compute_signature(voice_url, voice_params)
    res_voice = client.post(
        "/twilio/voice?lead_id=T1",
        data=voice_params,
        headers={"X-Twilio-Signature": voice_sig},
    )
    assert res_voice.status_code == 200
    assert "<Response>" in res_voice.text

    resp_params = {"CallSid": "CA_VALID_001", "SpeechResult": "Tell me about 3 BHK"}
    resp_url = "http://testserver/twilio/respond?lead_id=T1"
    resp_sig = validator.compute_signature(resp_url, resp_params)
    res_resp = client.post(
        "/twilio/respond?lead_id=T1",
        data=resp_params,
        headers={"X-Twilio-Signature": resp_sig},
    )
    assert res_resp.status_code == 200
    assert "<Response>" in res_resp.text

    # 5. Safe reverse-proxy / external base URL handling
    monkeypatch.setattr(api_mod, "TWILIO_WEBHOOK_BASE_URL", "https://proxy.urbannest.example")
    ext_url = "https://proxy.urbannest.example/twilio/voice?lead_id=T1"
    ext_sig = validator.compute_signature(ext_url, voice_params)
    assert client.post(
        "/twilio/voice?lead_id=T1",
        data=voice_params,
        headers={"X-Twilio-Signature": ext_sig},
    ).status_code == 200
    # Internal URL signature must fail when configured external base URL differs
    assert client.post(
        "/twilio/voice?lead_id=T1",
        data=voice_params,
        headers={"X-Twilio-Signature": voice_sig},
    ).status_code == 403


def test_campaign_run_excludes_real_and_dnd_leads_from_live_paths(monkeypatch):
    """Ensure /campaign/run strictly runs synthetic-only non-DND simulations and never invokes Twilio PSTN."""
    import sys
    import types
    import app.api as api_mod

    with connect(config.DB_PATH) as c:
        c.execute("DELETE FROM leads")
        c.executemany(
            """
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, consent_source, consent_timestamp, consent_purpose,
                is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("SYN-OK", "Synthetic Eligible", "TEST-NUM-101", "GRANTED", "Seed", "2026-12-01T10:00:00Z", "Property Sales Call", 1, 0, 0, 0),
                ("SYN-DND", "Synthetic DND", "TEST-NUM-102", "GRANTED", "Seed", "2026-12-01T10:00:00Z", "Property Sales Call", 1, 0, 0, 1),
                ("SYN-SUPP", "Synthetic Suppressed", "TEST-NUM-103", "GRANTED", "Seed", "2026-12-01T10:00:00Z", "Property Sales Call", 1, 0, 1, 0),
                ("REAL-LIVE", "Real Active", "+919876543299", "GRANTED", "Web Form", "2026-12-01T10:00:00Z", "Property Sales Call", 0, 1, 0, 0),
            ],
        )
        c.commit()

    simulated_ids = []
    monkeypatch.setattr(
        api_mod,
        "run_full_call_simulation",
        lambda lid: (simulated_ids.append(lid), {"lead_id": lid, "eligible": True, "status": "COMPLETED", "interest": "WARM"})[1],
    )

    twilio_calls = []

    class FakeClient:
        def __init__(self, sid, tok):
            self.calls = types.SimpleNamespace(create=lambda **kw: twilio_calls.append(kw))

    fake_rest = types.ModuleType("twilio.rest")
    fake_rest.Client = FakeClient
    monkeypatch.setitem(sys.modules, "twilio.rest", fake_rest)

    client = _authed_client()

    res = client.post("/campaign/run", json={"count": 10})
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "simulation_only"
    assert body["live_dial_allowed"] is False
    assert simulated_ids == ["SYN-OK"]
    assert len(twilio_calls) == 0

    # Synthetic and DND leads remain blocked from /dial even if live flags are set
    monkeypatch.setattr(api_mod, "LIVE_DIAL_ALLOWED", True)
    monkeypatch.setattr(api_mod, "TWILIO_ACCOUNT_SID", "AC_MOCK")
    monkeypatch.setattr(api_mod, "TWILIO_AUTH_TOKEN", "TOK_MOCK")
    monkeypatch.setattr(api_mod, "TWILIO_PHONE_NUMBER", "+15005550006")
    for blocked_id, num in [("SYN-OK", "TEST-NUM-101"), ("SYN-DND", "TEST-NUM-102"), ("SYN-SUPP", "TEST-NUM-103")]:
        dres = client.post("/dial", json={"lead_id": blocked_id, "to_number": num, "host_url": "https://example.com"})
        assert dres.status_code == 403
    assert len(twilio_calls) == 0


def test_leads_pii_minimization(monkeypatch):
    """Ensure GET /leads masks raw phone numbers/emails while preserving valid-phone indicator and opt-in single-lead unmasking."""
    import app.api as api_mod

    with connect(config.DB_PATH) as c:
        c.execute(
            """
            INSERT INTO leads(
                lead_id, name, phone_number, email, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?,?)
            """,
            ("REAL-PII-1", "Consented Lead", "+919876543211", "consented@example.com", "GRANTED", 0, 1, 0, 0),
        )
        c.execute(
            """
            INSERT INTO leads(
                lead_id, name, phone_number, email, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?,?)
            """,
            ("REAL-PII-DND", "DND Lead", "+919876599999", "dnd@example.com", "GRANTED", 0, 0, 1, 1),
        )
        c.commit()

    # Unauthenticated access is blocked
    unauth = TestClient(api_mod.app)
    assert unauth.get("/leads").status_code == 401
    assert unauth.get("/leads/REAL-PII-1").status_code == 401

    client = _authed_client()
    list_res = client.get("/leads")
    assert list_res.status_code == 200
    assert "+919876543211" not in list_res.text
    assert "consented@example.com" not in list_res.text
    assert "dnd@example.com" not in list_res.text

    leads_map = {item["lead_id"]: item for item in list_res.json()}
    assert leads_map["REAL-PII-1"]["phone_valid_e164"] is True
    assert "•" in leads_map["REAL-PII-1"]["phone_number"]
    assert leads_map["T1"]["phone_number"] == "TEST-NUM-001"

    # Detail default hides raw PII; unmask=true works only for eligible non-DND lead
    det_masked = client.get("/leads/REAL-PII-1")
    assert det_masked.status_code == 200
    assert det_masked.json()["lead"]["phone_number"] != "+919876543211"

    det_unmasked = client.get("/leads/REAL-PII-1?unmask=true")
    assert det_unmasked.status_code == 200
    assert det_unmasked.json()["lead"]["phone_number"] == "+919876543211"
    assert det_unmasked.json()["lead"]["email"] == "consented@example.com"

    det_dnd_unmask = client.get("/leads/REAL-PII-DND?unmask=true")
    assert det_dnd_unmask.status_code == 200
    assert det_dnd_unmask.json()["lead"]["phone_number"] != "+919876599999"
    assert det_dnd_unmask.json()["lead"]["email"] != "dnd@example.com"


def test_csrf_and_cors_protection(monkeypatch):
    """Ensure explicit CORS origins and CSRF double-submit + Origin validation on cookie mutations."""
    import app.api as api_mod

    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)
    monkeypatch.setattr(api_mod, "CORS_ALLOWED_ORIGINS", ["http://localhost:5173", "http://127.0.0.1:5173"])

    client = TestClient(api_mod.app)

    # 1. CORS preflight: trusted origin allowed; cross-port localhost & evil origin rejected
    preflight_ok = client.options(
        "/leads",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert preflight_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"

    for bad_origin in ("http://localhost:9999", "http://127.0.0.1:3000", "https://evil.example"):
        preflight_bad = client.options(
            "/leads",
            headers={"Origin": bad_origin, "Access-Control-Request-Method": "POST"},
        )
        assert "access-control-allow-origin" not in preflight_bad.headers

    # 2. Login from untrusted Origin rejected; trusted Origin succeeds
    bad_login = client.post(
        "/auth/session",
        json={"token": TEST_OPERATOR_TOKEN},
        headers={"Origin": "http://localhost:9999"},
    )
    assert bad_login.status_code == 403

    ok_login = client.post(
        "/auth/session",
        json={"token": TEST_OPERATOR_TOKEN},
        headers={"Origin": "http://localhost:5173"},
    )
    assert ok_login.status_code == 200
    csrf_tok = ok_login.json()["csrf_token"]
    assert csrf_tok

    # 3. Cookie-authenticated mutating request without CSRF token -> 403
    assert client.post("/campaign/run", json={"count": 1}, headers={"Origin": "http://localhost:5173"}).status_code == 403
    assert client.post("/call/start?lead_id=T1", headers={"Origin": "http://localhost:5173"}).status_code == 403

    # 4. Cookie-authenticated mutating request with invalid CSRF token -> 403
    assert client.post(
        "/campaign/run",
        json={"count": 1},
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": "tampered.token"},
    ).status_code == 403

    # 5. Cross-port localhost Origin rejected even with valid CSRF token -> 403
    assert client.post(
        "/campaign/run",
        json={"count": 1},
        headers={"Origin": "http://localhost:9999", "X-CSRF-Token": csrf_tok},
    ).status_code == 403

    # 6. Trusted Origin + valid CSRF token succeeds
    ok_mut = client.post(
        "/campaign/run",
        json={"count": 1},
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf_tok},
    )
    assert ok_mut.status_code == 200

    # 7. Non-cookie Bearer client does not require CSRF token
    bearer_client = TestClient(api_mod.app)
    assert bearer_client.post(
        "/campaign/run",
        json={"count": 1},
        headers={"Authorization": f"Bearer {TEST_OPERATOR_TOKEN}"},
    ).status_code == 200


def test_server_side_session_revocation_on_logout(monkeypatch):
    """Ensure captured session cookies are invalidated server-side in SQLite on logout."""
    import app.api as api_mod

    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)
    client = TestClient(api_mod.app)

    login_res = client.post("/auth/session", json={"token": TEST_OPERATOR_TOKEN})
    assert login_res.status_code == 200
    csrf_tok = login_res.json()["csrf_token"]
    captured_cookie = client.cookies.get(api_mod.SESSION_COOKIE_NAME)
    assert captured_cookie

    # Replay captured cookie on a separate client (simulating another worker) before logout
    replay_client = TestClient(api_mod.app)
    replay_client.cookies.set(api_mod.SESSION_COOKIE_NAME, captured_cookie)
    assert replay_client.get("/leads").status_code == 200

    # Logout must revoke the session server-side
    logout_res = client.delete("/auth/session", headers={"X-CSRF-Token": csrf_tok})
    assert logout_res.status_code == 200

    # Revoked table must store hashed sid only (never raw cookie or token)
    with connect(config.DB_PATH) as c:
        rows = c.execute("SELECT sid_hash FROM revoked_sessions").fetchall()
    assert len(rows) == 1
    assert rows[0]["sid_hash"] != captured_cookie
    assert TEST_OPERATOR_TOKEN not in rows[0]["sid_hash"]

    # Captured cookie must now be rejected on any worker/client
    assert replay_client.get("/leads").status_code == 401


def test_secure_cookie_and_trusted_proxy_headers(monkeypatch):
    """Ensure Secure cookie flag & forwarded headers honor only explicitly trusted proxies."""
    import app.api as api_mod

    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)

    # 1. Local HTTP dev: Secure flag omitted
    monkeypatch.setattr(api_mod, "TRUST_PROXY_HEADERS", False)
    monkeypatch.setattr(api_mod, "TRUSTED_PROXY_IPS", frozenset({"127.0.0.1", "::1"}))
    c1 = TestClient(api_mod.app)
    r1 = c1.post("/auth/session", json={"token": TEST_OPERATOR_TOKEN}, headers={"X-Forwarded-Proto": "https"})
    assert r1.status_code == 200
    assert "; secure" not in r1.headers.get("set-cookie", "").lower()

    # 2. TRUST_PROXY_HEADERS=True but client IP ('testclient') is NOT in TRUSTED_PROXY_IPS -> ignored
    monkeypatch.setattr(api_mod, "TRUST_PROXY_HEADERS", True)
    monkeypatch.setattr(api_mod, "TRUSTED_PROXY_IPS", frozenset({"10.0.0.1"}))
    c2 = TestClient(api_mod.app)
    r2 = c2.post("/auth/session", json={"token": TEST_OPERATOR_TOKEN}, headers={"X-Forwarded-Proto": "https"})
    assert r2.status_code == 200
    assert "; secure" not in r2.headers.get("set-cookie", "").lower()

    # 3. TRUST_PROXY_HEADERS=True AND client IP IS trusted -> Secure flag set
    monkeypatch.setattr(api_mod, "TRUSTED_PROXY_IPS", frozenset({"testclient"}))
    c3 = TestClient(api_mod.app)
    r3 = c3.post("/auth/session", json={"token": TEST_OPERATOR_TOKEN}, headers={"X-Forwarded-Proto": "https"})
    assert r3.status_code == 200
    assert "; secure" in r3.headers.get("set-cookie", "").lower()


def test_api_docs_protection(monkeypatch):
    """Ensure /docs, /redoc, and /openapi.json require operator auth or are disabled."""
    import app.api as api_mod

    unauth = TestClient(api_mod.app)

    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", "")
    for p in ("/docs", "/redoc", "/openapi.json"):
        assert unauth.get(p).status_code == 503

    monkeypatch.setattr(api_mod, "OPERATOR_API_TOKEN", TEST_OPERATOR_TOKEN)
    monkeypatch.setattr(api_mod, "ENABLE_API_DOCS", True)
    for p in ("/docs", "/redoc", "/openapi.json"):
        assert unauth.get(p).status_code == 401

    authed = _authed_client()
    assert authed.get("/openapi.json").status_code == 200
    assert authed.get("/docs").status_code == 200
    assert authed.get("/redoc").status_code == 200

    monkeypatch.setattr(api_mod, "ENABLE_API_DOCS", False)
    for p in ("/docs", "/redoc", "/openapi.json"):
        assert authed.get(p).status_code == 404


def test_scenario_run_eligibility_and_simulation_only(monkeypatch):
    """Ensure /scenarios/{id}/run only selects active consent-granted synthetic leads and never dials PSTN."""
    import app.api as api_mod

    with connect(config.DB_PATH) as c:
        c.execute("DELETE FROM leads")
        c.executemany(
            """
            INSERT INTO leads(
                lead_id, name, phone_number, consent_status, is_synthetic, live_dial_allowed, suppressed, do_not_call
            ) VALUES(?,?,?,?,?,?,?,?)
            """,
            [
                ("A-REAL", "Real Lead", "+919876543211", "GRANTED", 0, 1, 0, 0),
                ("B-DND", "DND Syn", "TEST-NUM-201", "GRANTED", 1, 0, 0, 1),
                ("C-SUPP", "Supp Syn", "TEST-NUM-202", "GRANTED", 1, 0, 1, 0),
                ("D-UNK", "Unknown Syn", "TEST-NUM-203", "UNKNOWN", 1, 0, 0, 0),
                ("Z-SYN-OK", "Eligible Syn", "TEST-NUM-204", "GRANTED", 1, 0, 0, 0),
            ],
        )
        c.commit()

    called_leads = []
    monkeypatch.setattr(
        api_mod,
        "run_simulation",
        lambda lid, utt: (called_leads.append(lid), {
            "assistant_text": "Test reply",
            "language": "Telugu",
            "interest_classification": "WARM",
            "status": "IN_PROGRESS",
        })[1],
    )

    client = _authed_client()
    res = client.post("/scenarios/LANG-01/run")
    assert res.status_code == 200
    data = res.json()
    assert data["lead_id"] == "Z-SYN-OK"
    assert data["mode"] == "simulation_only"
    assert data["live_dial_allowed"] is False
    assert called_leads == ["Z-SYN-OK"]

    # When no eligible synthetic lead exists, fail closed with 404 (never fall back to real/DND/ineligible)
    with connect(config.DB_PATH) as c:
        c.execute("DELETE FROM leads WHERE lead_id='Z-SYN-OK'")
        c.commit()
    res_none = client.post("/scenarios/LANG-01/run")
    assert res_none.status_code == 404


def test_frontend_csrf_client_and_masked_phone_rejection(tmp_path):
    """Verify frontend apiClient sends X-CSRF-Token on mutations and rejects masked phones as E.164 targets."""
    import json
    import shutil
    import subprocess

    esbuild_bin = Path(__file__).resolve().parents[1] / "frontend" / "node_modules" / ".bin" / "esbuild"
    if not esbuild_bin.exists():
        pytest.fail(f"Frontend prerequisite missing: {esbuild_bin} not found. Run 'cd frontend && npm ci'.")
    if shutil.which("node") is None:
        pytest.fail("Node.js runtime not found in PATH.")

    api_client_ts = Path(__file__).resolve().parents[1] / "frontend" / "src" / "services" / "apiClient.ts"
    elig_ts = Path(__file__).resolve().parents[1] / "frontend" / "src" / "lib" / "eligibility.ts"
    api_js = tmp_path / "apiClient.mjs"
    elig_js = tmp_path / "eligibility.mjs"

    for src, dst in ((api_client_ts, api_js), (elig_ts, elig_js)):
        subprocess.run(
            [
                str(esbuild_bin),
                str(src),
                "--format=esm",
                "--platform=neutral",
                '--define:import.meta.env={"VITE_API_BASE_URL":"http://localhost:8005"}',
                f"--outfile={dst}",
            ],
            check=True,
            capture_output=True,
            text=True,
        )

    node_script = f"""
import {{ apiGet, apiPost, apiDelete, setCsrfToken }} from {json.dumps(api_js.as_uri())};
import {{ isStrictE164, normalizeE164 }} from {json.dumps(elig_js.as_uri())};

const calls = [];
globalThis.fetch = async (url, init) => {{
  calls.push({{ url, method: init.method, headers: init.headers, credentials: init.credentials }});
  return {{
    ok: true,
    status: 200,
    json: async () => ({{ ok: true }}),
    text: async () => "{{}}",
  }};
}};

setCsrfToken("sid123.sig456");
await apiGet("/leads");
await apiPost("/campaign/run", {{ count: 1 }});
await apiDelete("/auth/session");

const maskedRejected = isStrictE164(normalizeE164("+91••••••211"));
const starRejected = isStrictE164(normalizeE164("+91******211"));
const validAccepted = isStrictE164(normalizeE164("+91 98765-43211"));

console.log(JSON.stringify({{ calls, maskedRejected, starRejected, validAccepted }}));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout.strip())
    assert out["calls"][0]["credentials"] == "include"
    assert "X-CSRF-Token" not in out["calls"][0]["headers"]
    assert out["calls"][1]["headers"]["X-CSRF-Token"] == "sid123.sig456"
    assert out["calls"][2]["headers"]["X-CSRF-Token"] == "sid123.sig456"
    assert out["maskedRejected"] is False
    assert out["starRejected"] is False
    assert out["validAccepted"] is True
