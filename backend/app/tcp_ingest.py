"""JSON Lines ingestion. Every line is validated; bad input is quarantined, never fatal."""
from __future__ import annotations
import asyncio, json, logging, time
from typing import Callable
from pydantic import ValidationError
from . import config as C
from .anomaly_detection import DeviceDetector
from .correlation import attach, to_epoch
from .schemas import EventIn, TelemetryIn
from .storage import Storage

log = logging.getLogger("sentinel.ingest")
MAX_LINE = 64 * 1024
CRITICAL_EVENTS = {"threshold_critical", "protective_action_simulated"}


class Ingestor:
    def __init__(self, st: Storage, on_telemetry: Callable[[dict], None] | None = None):
        self.st = st
        self.on_telemetry = on_telemetry
        self.detectors: dict[tuple, DeviceDetector] = {}
        self.connections: dict[str, int] = {}      # device -> open TCP connections
        self.clients = 0                            # open TCP clients (any device)
        self.last_client_at: float | None = None

    # -- public --
    def handle_line(self, raw: str) -> dict:
        raw = raw.strip()
        if not raw:
            return {"status": "ignored"}
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as e:
            self.st.quarantine("malformed_json: " + str(e), raw); return {"status": "rejected", "reason": "malformed_json"}
        if not isinstance(obj, dict):
            self.st.quarantine("not_an_object", raw); return {"status": "rejected", "reason": "not_an_object"}
        kind = obj.get("type", "telemetry")
        try:
            if kind == "telemetry":
                m = TelemetryIn.model_validate(obj); epoch = to_epoch(m.timestamp_utc)
            elif kind == "event":
                m = EventIn.model_validate(obj); epoch = to_epoch(m.timestamp_utc)
            else:
                raise ValueError(f"unknown type {kind!r}")
        except (ValidationError, ValueError) as e:
            self.st.quarantine(f"invalid_{kind}: {str(e)[:300]}", raw); return {"status": "rejected", "reason": "invalid_schema"}
        return self._telemetry(m, epoch) if kind == "telemetry" else self._event(m)

    # -- internals --
    def _device(self, m, now: float, **extra):
        d = self.st.one("SELECT * FROM devices WHERE device_id=?", (m.device_id,))
        if not d:
            self.st.exec("INSERT INTO devices(device_id,first_seen,last_seen,last_seq,last_run) VALUES(?,?,?,?,?)", (m.device_id, now, now, -1, m.run_id))
            d = self.st.one("SELECT * FROM devices WHERE device_id=?", (m.device_id,))
        return d

    def _telemetry(self, m: TelemetryIn, epoch: float) -> dict:
        now = time.time(); st = self.st
        dev = self._device(m, now)
        stale = 1 if now - epoch > C.STALE_TS_SECONDS else 0
        cur = st.exec("INSERT OR IGNORE INTO telemetry(device_id,run_id,sequence,ts,mono_ms,vibration_mm_s,temperature_c,current_a,power_w,rpm,encoder_deviation,"
                      "sensor_valid,health,scenario,synthetic,missed_deadlines,stale_ts,recv_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (m.device_id, m.run_id, m.sequence, m.timestamp_utc, m.mono_ms, m.vibration_mm_s, m.temperature_c, m.current_a, m.power_w, m.rpm,
                       m.encoder_deviation, int(m.sensor_valid), m.application_health, m.scenario, int(m.synthetic), m.missed_deadlines, stale, now))
        if cur.rowcount == 0:
            st.exec("UPDATE devices SET duplicates=duplicates+1, last_seen=? WHERE device_id=?", (now, m.device_id))
            return {"status": "duplicate"}
        last_seq, same_run = dev["last_seq"], dev["last_run"] == m.run_id
        if (last_seq < 0 or not same_run) and m.sequence > 0:   # first message of a run: anything before it was lost upstream
            st.exec("INSERT INTO gaps(device_id,run_id,from_seq,to_seq,missing,ts) VALUES(?,?,?,?,?,?)",
                    (m.device_id, m.run_id, 0, m.sequence - 1, m.sequence, m.timestamp_utc))
        if same_run and m.sequence > last_seq + 1 and last_seq >= 0:
            st.exec("INSERT INTO gaps(device_id,run_id,from_seq,to_seq,missing,ts) VALUES(?,?,?,?,?,?)",
                    (m.device_id, m.run_id, last_seq + 1, m.sequence - 1, m.sequence - last_seq - 1, m.timestamp_utc))
        new_last = max(last_seq, m.sequence) if same_run else m.sequence
        st.exec("UPDATE devices SET last_seen=?,last_seq=?,last_run=?,last_ts=?,source=?,synthetic=?,health=?,scenario=?,received=received+1 WHERE device_id=?",
                (now, new_last, m.run_id, m.timestamp_utc, m.source, int(m.synthetic), m.application_health, m.scenario, m.device_id))
        t = m.model_dump(); t["ts"] = m.timestamp_utc; t["stale_ts"] = stale; t["sensor_valid"] = bool(m.sensor_valid)
        det = self.detectors.setdefault((m.device_id, m.run_id), DeviceDetector())
        for a in det.evaluate(t):
            self._store_anomaly(m.device_id, m.run_id, a)
        if self.on_telemetry:
            self.on_telemetry({"kind": "telemetry", **t})
        return {"status": "ok"}

    def _store_anomaly(self, device_id, run_id, a) -> int:
        cur = self.st.exec("INSERT INTO anomalies(device_id,run_id,sequence,ts,origin,rule,sensor,severity,value,reference,window,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                           (device_id, run_id, a["sequence"], a["ts"], a["origin"], a["rule"], a["sensor"], a["severity"], a["value"], a["reference"], a["window"], a["reason"]))
        iid = attach(self.st, device_id, cur.lastrowid, a["ts"], a["severity"])
        if self.on_telemetry:
            self.on_telemetry({"kind": "anomaly", "incident_id": iid, "device_id": device_id, **a})
        return cur.lastrowid

    def _event(self, m: EventIn) -> dict:
        now = time.time()
        self._device(m, now)
        cur = self.st.exec("INSERT OR IGNORE INTO events(device_id,run_id,sequence,ts,kind,sensor,value,lim,detail,recv_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                           (m.device_id, m.run_id, m.sequence, m.timestamp_utc, m.event_kind, m.sensor, m.value, m.limit, m.detail, now))
        if cur.rowcount == 0:
            return {"status": "duplicate"}
        sev = "critical" if m.event_kind in CRITICAL_EVENTS else "warning"
        self._store_anomaly(m.device_id, m.run_id, dict(
            rule=f"qnx:{m.event_kind}", sensor=m.sensor, severity=sev, value=m.value, reference=m.limit, window=f"seq {m.sequence}",
            reason=f"QNX local monitor: {m.event_kind} on {m.sensor} value={m.value} limit={m.limit} {m.detail}".strip(),
            sequence=m.sequence, ts=m.timestamp_utc, origin="qnx_local"))
        return {"status": "ok", "event": True}

    # -- TCP server --
    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername"); self.clients += 1; self.last_client_at = time.time()
        devs: set[str] = set(); log.info("client connected %s", peer)
        try:
            while True:
                try:
                    line = await reader.readuntil(b"\n")
                except asyncio.IncompleteReadError as e:
                    if e.partial.strip():
                        self.st.quarantine("partial_line_at_disconnect", e.partial.decode("utf-8", "replace"))
                    break
                except asyncio.LimitOverrunError:
                    self.st.quarantine("line_too_long", "")
                    break   # oversized line: drop this client (stream cannot be resynchronised safely)
                try:
                    text = line.decode("utf-8")
                except UnicodeDecodeError:
                    self.st.quarantine("bad_utf8", repr(line[:200])); continue
                try:
                    res = self.handle_line(text)
                except Exception as e:  # never let one message kill the connection
                    log.exception("ingest error"); self.st.quarantine(f"internal_error: {e}", text); continue
                try:
                    d = json.loads(text).get("device_id")
                    if isinstance(d, str) and d not in devs:
                        devs.add(d); self.connections[d] = self.connections.get(d, 0) + 1
                except Exception:
                    pass
        except (ConnectionResetError, BrokenPipeError):
            pass
        finally:
            self.clients -= 1
            for d in devs:
                self.connections[d] = max(0, self.connections.get(d, 1) - 1)
            writer.close()
            log.info("client disconnected %s", peer)

    async def serve(self, host: str, port: int):
        return await asyncio.start_server(self.handle_client, host, port, limit=MAX_LINE)
