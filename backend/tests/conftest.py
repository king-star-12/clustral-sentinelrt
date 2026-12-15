import asyncio, os, shutil, subprocess, sys, threading, time
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app.storage import Storage          # noqa: E402
from backend.app.tcp_ingest import Ingestor      # noqa: E402

AGENT_DIR = ROOT / "qnx" / "sensor_agent"
HOSTDEV = AGENT_DIR / "build" / "host" / "sentinel_agent_HOSTDEV"


def free_port() -> int:
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class LiveBackend:
    """TCP ingest server on its own event loop thread; start/stop to simulate outages (storage persists)."""
    def __init__(self):
        self.st = Storage(":memory:"); self.ing = Ingestor(self.st); self.port = free_port()
        self.loop = None; self.thread = None; self.server = None

    def start(self):
        ready = threading.Event()
        def run():
            self.loop = asyncio.new_event_loop(); asyncio.set_event_loop(self.loop)
            self.server = self.loop.run_until_complete(self.ing.serve("127.0.0.1", self.port))
            ready.set(); self.loop.run_forever()
            self.server.close(); self.loop.run_until_complete(self.server.wait_closed())
            for t in asyncio.all_tasks(self.loop): t.cancel()
            self.loop.run_until_complete(asyncio.sleep(0.05)); self.loop.close()
        self.thread = threading.Thread(target=run, daemon=True); self.thread.start(); assert ready.wait(5)

    def stop(self):
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop); self.thread.join(5); self.loop = None

    def wait_for(self, fn, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            if fn(): return True
            time.sleep(0.1)
        return False


@pytest.fixture
def backend():
    b = LiveBackend(); b.start(); yield b; b.stop()


@pytest.fixture(scope="session")
def hostdev():
    """Build the Linux dev-fallback agent. This is NOT QNX and is never QNX evidence."""
    if not shutil.which("gcc"):
        pytest.skip("gcc not available")
    r = subprocess.run(["make", "host"], cwd=AGENT_DIR, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return HOSTDEV


def run_agent(binary, port, *args, timeout=60):
    return subprocess.run([str(binary), "--port", str(port), "--interval-ms", "20", *args], capture_output=True, text=True, timeout=timeout)


def tel(seq, **kw):
    d = {"schema_version": "1.0", "type": "telemetry", "device_id": "T-1", "run_id": 1, "sequence": seq, "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "mono_ms": seq * 100, "source": "synthetic_qnx_sensor", "synthetic": True, "vibration_mm_s": 4.5, "temperature_c": 60.0, "current_a": 8.0, "power_w": 140.0,
         "rpm": 1460.0, "encoder_deviation": 0.04, "sensor_valid": True, "application_health": "healthy", "scenario": "normal"}
    d.update(kw); return d
