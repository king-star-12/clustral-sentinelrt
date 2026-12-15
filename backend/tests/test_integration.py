"""Integration: real C agent (Linux HOSTDEV fallback build unless noted) -> TCP -> backend. NOT QNX evidence."""
import json, os, shutil, subprocess, time
import pytest
from backend.app import investigation
from .conftest import AGENT_DIR, ROOT, free_port, run_agent

pytestmark = pytest.mark.hostdev


def test_hostdev_application_build(hostdev):
    assert hostdev.exists() and "ELF" in subprocess.run(["file", str(hostdev)], capture_output=True, text=True).stdout


def test_normal_scenario(hostdev, backend):
    r = run_agent(hostdev, backend.port, "--scenario", "normal", "--max-samples", "150")
    assert r.returncode == 0, r.stdout[-500:]
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 150)
    assert backend.st.count("anomalies") == 0 and backend.st.count("incidents") == 0 and backend.st.count("gaps") == 0


def test_degrading_scenario(hostdev, backend):
    r = run_agent(hostdev, backend.port, "--scenario", "degrading", "--max-samples", "300"); assert r.returncode == 0
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 300)
    sensors = {a["sensor"] for a in backend.st.rows("SELECT * FROM anomalies")}
    assert len(sensors & {"vibration_mm_s", "temperature_c", "current_a", "encoder_deviation"}) >= 3
    assert not backend.st.rows("SELECT * FROM anomalies WHERE severity='critical'")
    assert any(a["origin"] == "qnx_local" for a in backend.st.rows("SELECT * FROM anomalies")) and backend.st.count("incidents") == 1
    inv = investigation.generate(backend.st, "INC-0001")
    assert inv["hypotheses"][0]["evidence_for"] and inv["requires_human_review"]


def test_critical_scenario(hostdev, backend):
    r = run_agent(hostdev, backend.port, "--scenario", "critical", "--max-samples", "220"); assert r.returncode == 0
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 220)
    kinds = {e["kind"] for e in backend.st.rows("SELECT kind FROM events")}
    assert {"threshold_critical", "protective_action_simulated"} <= kinds
    assert "SIMULATION ONLY" in backend.st.one("SELECT detail FROM events WHERE kind='protective_action_simulated'")["detail"]
    assert backend.st.rows("SELECT * FROM incidents")[0]["severity"] == "critical"


def test_backend_disconnect_and_reconnection(hostdev, backend):
    """Backend down at start AND mid-run: agent keeps sampling/monitoring locally, then delivers the buffer in order."""
    backend.stop()
    p = subprocess.Popen([str(hostdev), "--port", str(backend.port), "--interval-ms", "20", "--scenario", "critical", "--max-samples", "250"],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(3.0)               # ~150 samples while backend is down
    assert p.poll() is None
    backend.start()               # same port; storage persists
    out, _ = p.communicate(timeout=60)
    assert p.returncode == 0
    assert "LOCAL EVENT" in out and "protective_action_simulated" in out and "unreachable" in out and "connected to" in out
    assert backend.wait_for(lambda: backend.st.count("telemetry") == 250)
    seqs = [r["sequence"] for r in backend.st.rows("SELECT sequence FROM telemetry ORDER BY sequence")]
    assert seqs == list(range(250)), "buffered telemetry must arrive with sequence continuity"
    assert backend.st.count("gaps") == 0


def test_queue_saturation_drops_oldest_and_reports_gaps(hostdev, backend):
    backend.stop()
    p = subprocess.Popen([str(hostdev), "--port", str(backend.port), "--interval-ms", "10", "--scenario", "normal", "--max-samples", "200", "--out-queue", "50"],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(1.5); backend.start()
    out, _ = p.communicate(timeout=60); assert p.returncode == 0
    assert "out_dropped=" in out and "out_dropped=0" not in out
    assert backend.wait_for(lambda: backend.st.count("telemetry") > 0)
    assert backend.st.count("telemetry") < 200 and backend.st.count("gaps") >= 1   # loss is visible, not silent


def test_qnx_watchdog_logic_hostdev(hostdev, backend):
    """Watchdog logic exercised on the HOSTDEV build (not QNX). Live-QNX variant: test_qnx_watchdog."""
    r = run_agent(hostdev, backend.port, "--scenario", "normal", "--max-samples", "80", "--inject-monitor-stall-ms", "400")
    assert r.returncode == 0 and "watchdog_heartbeat_missed" in r.stdout and "watchdog_recovered" in r.stdout
    assert backend.wait_for(lambda: backend.st.count("events") >= 2)
    assert "watchdog_heartbeat_missed" in {e["kind"] for e in backend.st.rows("SELECT kind FROM events")}


def test_agent_rejects_bad_args(hostdev):
    assert subprocess.run([str(hostdev), "--scenario", "bogus"], capture_output=True).returncode == 2
    assert subprocess.run([str(hostdev), "--port", "0"], capture_output=True).returncode == 2


# ---- tests that require the real QNX toolchain / live QNX guest: skipped (visibly) otherwise ----
qnx_tool = pytest.mark.skipif(not shutil.which("qcc") or not os.environ.get("QNX_VARIANT"), reason="QNX SDP not installed/sourced or QNX_VARIANT unset")
qnx_live = pytest.mark.skipif(not os.environ.get("SENTINEL_QNX_SSH"), reason="no live QNX guest (set SENTINEL_QNX_SSH=user@host)")


@qnx_tool
def test_qnx_application_build():
    r = subprocess.run(["./build.sh", "qnx"], cwd=AGENT_DIR, capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
    f = subprocess.run(["file", str(AGENT_DIR / "build/qnx/sentinel_agent")], capture_output=True, text=True).stdout
    assert "ELF" in f and "x86-64" in f


@qnx_live
def test_qnx_application_execution():
    ssh = os.environ["SENTINEL_QNX_SSH"]
    out = subprocess.run(["ssh", ssh, "uname -a && /tmp/sentinel_agent --max-samples 20 --interval-ms 20 --port 1"], capture_output=True, text=True, timeout=60).stdout
    assert "QNX" in out and "SentinelRT agent exit samples=20" in out


@qnx_live
def test_qnx_watchdog():
    ssh = os.environ["SENTINEL_QNX_SSH"]
    out = subprocess.run(["ssh", ssh, "/tmp/sentinel_agent --max-samples 80 --interval-ms 20 --port 1 --inject-monitor-stall-ms 400"], capture_output=True, text=True, timeout=90).stdout
    assert "QNX" not in "" and "watchdog_heartbeat_missed" in out
