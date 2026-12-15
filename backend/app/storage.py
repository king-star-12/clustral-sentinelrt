"""SQLite persistence. One connection guarded by a lock (small, local, single process)."""
import json, sqlite3, threading, time
from typing import Any, Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS telemetry(
  id INTEGER PRIMARY KEY, device_id TEXT, run_id INTEGER, sequence INTEGER, ts TEXT, mono_ms INTEGER,
  vibration_mm_s REAL, temperature_c REAL, current_a REAL, power_w REAL, rpm REAL, encoder_deviation REAL,
  sensor_valid INTEGER, health TEXT, scenario TEXT, synthetic INTEGER, missed_deadlines INTEGER,
  stale_ts INTEGER DEFAULT 0, recv_at REAL, UNIQUE(device_id, run_id, sequence));
CREATE INDEX IF NOT EXISTS ix_tel_dev ON telemetry(device_id, ts);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, device_id TEXT, run_id INTEGER, sequence INTEGER, ts TEXT, kind TEXT, sensor TEXT,
  value REAL, lim REAL, detail TEXT, recv_at REAL, UNIQUE(device_id, run_id, sequence, kind, sensor));
CREATE TABLE IF NOT EXISTS anomalies(
  id INTEGER PRIMARY KEY, device_id TEXT, run_id INTEGER, sequence INTEGER, ts TEXT, origin TEXT, rule TEXT,
  sensor TEXT, severity TEXT, value REAL, reference REAL, window TEXT, reason TEXT, incident_id TEXT);
CREATE INDEX IF NOT EXISTS ix_an_dev ON anomalies(device_id, id);
CREATE TABLE IF NOT EXISTS incidents(
  id TEXT PRIMARY KEY, device_id TEXT, status TEXT, severity TEXT, first_detected_at TEXT, last_anomaly_at TEXT,
  first_epoch REAL, last_epoch REAL, review_state TEXT DEFAULT 'pending', review_note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS investigations(incident_id TEXT PRIMARY KEY, created_at REAL, body TEXT);
CREATE TABLE IF NOT EXISTS gaps(id INTEGER PRIMARY KEY, device_id TEXT, run_id INTEGER, from_seq INTEGER, to_seq INTEGER, missing INTEGER, ts TEXT);
CREATE TABLE IF NOT EXISTS quarantine(id INTEGER PRIMARY KEY, recv_at REAL, reason TEXT, raw TEXT);
CREATE TABLE IF NOT EXISTS devices(device_id TEXT PRIMARY KEY, first_seen REAL, last_seen REAL, last_seq INTEGER,
  last_run INTEGER, last_ts TEXT, source TEXT, synthetic INTEGER, health TEXT, scenario TEXT, received INTEGER DEFAULT 0, duplicates INTEGER DEFAULT 0);
"""


class Storage:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.db.executescript(SCHEMA)
            self.db.commit()

    def exec(self, sql: str, args: Iterable = ()) -> sqlite3.Cursor:
        with self.lock:
            cur = self.db.execute(sql, tuple(args))
            self.db.commit()
            return cur

    def rows(self, sql: str, args: Iterable = ()) -> list[dict[str, Any]]:
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, tuple(args)).fetchall()]

    def one(self, sql: str, args: Iterable = ()):
        r = self.rows(sql, args)
        return r[0] if r else None

    def quarantine(self, reason: str, raw: str):
        self.exec("INSERT INTO quarantine(recv_at,reason,raw) VALUES(?,?,?)", (time.time(), reason, raw[:2000]))

    def count(self, table: str) -> int:
        return self.one(f"SELECT COUNT(*) c FROM {table}")["c"]  # table names are internal constants
