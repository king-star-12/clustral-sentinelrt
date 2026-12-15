import json, socket, time
import pytest
from fastapi.testclient import TestClient
from backend.app import config as C, investigation
from backend.app.main import create_app
from backend.app.storage import Storage
from backend.app.tcp_ingest import Ingestor
from .conftest import tel


def mk():
    st = Storage(":memory:"); return st, Ingestor(st)


def feed(ing, rows):
    return [ing.handle_line(json.dumps(r)) for r in rows]


def test_backend_health():
    with TestClient(create_app(":memory:", start_tcp=False)) as c:
        j = c.get("/health").json()
        assert j["backend"] == "ok" and j["ai_service"]["mode"] == "rule_based" and "qnx_target" in j


def test_dashboard_health():
    with TestClient(create_app(":memory:", start_tcp=False)) as c:
        r = c.get("/"); assert r.status_code == 200 and "SentinelRT" in r.text and "synthetic" in r.text.lower()


def test_telemetry_schema():
    st, ing = mk()
    assert feed(ing, [tel(0)])[0]["status"] == "ok"
    r = st.one("SELECT * FROM telemetry"); assert r["synthetic"] == 1 and r["vibration_mm_s"] == 4.5
    assert ing.handle_line(json.dumps(tel(1, schema_version="2.0")))["status"] == "rejected"


def test_invalid_telemetry():
    st, ing = mk()
    bad = ["{not json", "[1,2]", json.dumps({"type": "telemetry"}), json.dumps(tel(1, vibration_mm_s=-5)), json.dumps(tel(2, temperature_c=99999)),
           json.dumps(tel(3, device_id="bad id!")), json.dumps({**tel(4), "type": "mystery"}), json.dumps(tel(5, timestamp_utc="yesterday"))]
    assert [ing.handle_line(b)["status"] for b in bad] == ["rejected"] * len(bad)
    assert st.count("quarantine") == len(bad) and st.count("telemetry") == 0


def test_sequence_ordering_and_duplicates():
    st, ing = mk()
    res = feed(ing, [tel(0), tel(1), tel(1), tel(2)])
    assert [r["status"] for r in res] == ["ok", "ok", "duplicate", "ok"]
    assert st.one("SELECT last_seq, duplicates FROM devices") == {"last_seq": 2, "duplicates": 1}
    feed(ing, [tel(0, run_id=2)])   # agent restart: new run, same sequence number is NOT a duplicate
    assert st.count("telemetry") == 4


def test_sequence_gap_detection():
    st, ing = mk(); feed(ing, [tel(0), tel(1), tel(5), tel(6)])
    g = st.rows("SELECT * FROM gaps"); assert len(g) == 1 and (g[0]["from_seq"], g[0]["to_seq"], g[0]["missing"]) == (2, 4, 3)


def test_stale_timestamp_flagged():
    st, ing = mk(); feed(ing, [tel(0, timestamp_utc="2020-01-01T00:00:00Z")])
    assert st.one("SELECT stale_ts FROM telemetry")["stale_ts"] == 1
    assert any(a["rule"] == "stale_timestamp" for a in st.rows("SELECT * FROM anomalies"))


def _ramp(vib=None, temp=None, cur=None, enc=None, start=40, n=140):
    rows = []
    for i in range(n):
        k = max(0, i - start) / 60
        rows.append(tel(i, vibration_mm_s=4.5 + (vib or 0) * k, temperature_c=60 + (temp or 0) * k, current_a=8 + (cur or 0) * k,
                        encoder_deviation=0.04 + (enc or 0) * k))
    return rows


def test_threshold_detection():
    st, ing = mk(); feed(ing, _ramp(vib=8))   # vib reaches 12.5 > crit 11
    rules = {(a["rule"], a["severity"]) for a in st.rows("SELECT * FROM anomalies WHERE sensor='vibration_mm_s'")}
    assert ("threshold", "warning") in rules and ("threshold", "critical") in rules
    a = st.one("SELECT * FROM anomalies WHERE rule='threshold' AND severity='critical'")
    assert a["reference"] == 11.0 and "critical threshold" in a["reason"] and a["value"] >= 11


def test_baseline_deviation():
    st, ing = mk(); feed(ing, _ramp(temp=8))   # stays below warn (75) but far from baseline
    assert st.count("anomalies") > 0
    a = st.one("SELECT * FROM anomalies WHERE rule='baseline_deviation' AND sensor='temperature_c'")
    assert a and abs(a["reference"] - 60) < 0.5 and "sigma" in a["reason"]
    assert not st.rows("SELECT * FROM anomalies WHERE rule='threshold'")


def test_normal_samples_make_no_anomalies():
    st, ing = mk(); feed(ing, [tel(i, vibration_mm_s=4.5 + (i % 3) * 0.05) for i in range(120)])
    assert st.count("anomalies") == 0 and st.count("incidents") == 0


def test_multisensor_correlation_and_investigation():
    st, ing = mk(); feed(ing, _ramp(vib=4, temp=20, cur=4, enc=0.15))
    assert st.count("incidents") == 1
    inv = investigation.generate(st, "INC-0001")
    assert {"vibration_mm_s", "temperature_c", "current_a", "encoder_deviation"} <= set(a["sensor"] for a in st.rows("SELECT * FROM anomalies"))
    assert inv["requires_human_review"] is True and inv["hypotheses"] and inv["missing_information"] and inv["recommended_human_checks"]
    top = inv["hypotheses"][0]
    assert top["confidence"] in ("moderate", "low-to-moderate", "low") and top["evidence_for"]
    assert all("diagnos" not in h["cause"].lower() or "possible" in h["cause"].lower() for h in inv["hypotheses"])
    assert st.one("SELECT body FROM investigations WHERE incident_id='INC-0001'")


def test_single_sensor_prompts_sensor_malfunction_hypothesis():
    st, ing = mk(); feed(ing, _ramp(temp=25)); inv = investigation.generate(st, "INC-0001")
    assert any("sensor malfunction" in h["cause"] for h in inv["hypotheses"])


def test_model_output_validation_rejects_unreferenced_claims():
    ok = {"text": "t", "evidence_refs": ["A1"]}
    assert investigation.validate_model_output(ok, {"A1"})["label"].startswith("MODEL-GENERATED")
    for bad in ({"text": "t", "evidence_refs": []}, {"text": "t", "evidence_refs": ["A9"]}, {"text": "t"}, {"text": "t", "evidence_refs": ["A1"], "action": "stop_motor"}):
        assert investigation.validate_model_output(bad, {"A1"}) is None


def test_report_generation_and_api():
    app = create_app(":memory:", start_tcp=False)
    with TestClient(app) as c:
        ing = app.state.ingestor; feed(ing, _ramp(vib=5, temp=20, cur=4, enc=0.12))
        assert c.get("/api/devices").json()[0]["device_id"] == "T-1"
        assert c.get("/api/telemetry/latest").json()
        assert c.get("/api/anomalies").json()
        inc = c.get("/api/incidents").json(); assert inc and inc[0]["anomaly_count"] > 0
        iid = inc[0]["id"]
        assert c.post(f"/api/investigations/{iid}").json()["hypotheses"]
        assert c.get(f"/api/incidents/{iid}").json()["investigation"]["incident_id"] == iid
        r = c.get(f"/api/reports/{iid}"); assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
        for needle in ("Event timeline", "Detection rules", "Hypotheses", "Missing information", "Recommended human checks", "Human review", "SYNTHETIC"):
            assert needle in r.text
        assert c.post(f"/api/incidents/{iid}/review", json={"state": "reviewed", "note": "ok"}).json()["review_state"] == "reviewed"
        assert c.get("/api/incidents/INC-9999").status_code == 404 and c.get("/api/reports/INC-9999").status_code == 404
        with c.websocket_connect("/ws/telemetry") as ws:
            feed(ing, [tel(500)]); assert json.loads(ws.receive_text())["kind"] in ("telemetry", "anomaly")


def test_tcp_ingestion_hostile_clients(backend):
    s = socket.create_connection(("127.0.0.1", backend.port))
    s.sendall(b"garbage\n" + json.dumps(tel(0)).encode() + b"\n" + b"\xff\xfe\n" + json.dumps(tel(1)).encode()[:40])  # partial last line
    s.close()
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 1 and backend.st.count("quarantine") >= 3)
    s2 = socket.create_connection(("127.0.0.1", backend.port)); s2.sendall(json.dumps(tel(2)).encode() + b"\n"); s2.close()   # server still alive
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 2)


def test_token_auth(monkeypatch):
    import base64
    monkeypatch.setenv("SENTINEL_API_TOKEN", "s3cret")
    with TestClient(create_app(":memory:", start_tcp=False)) as c:
        assert c.get("/health").status_code == 401 and c.get("/").status_code == 401 and c.post("/api/investigations/INC-1").status_code == 401
        assert c.get("/healthz").status_code == 200
        bad = {"Authorization": "Basic " + base64.b64encode(b"u:wrong").decode()}
        good = {"Authorization": "Basic " + base64.b64encode(b"sentinel:s3cret").decode()}
        assert c.get("/health", headers=bad).status_code == 401
        assert c.get("/health", headers=good).status_code == 200 and c.get("/", headers=good).status_code == 200
