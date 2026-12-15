from .storage import Storage
from .config import SENSORS

COLS = "device_id,run_id,sequence,ts,mono_ms," + ",".join(SENSORS) + ",power_w,sensor_valid,health,scenario,synthetic,missed_deadlines,stale_ts"


def latest(st: Storage, device_id: str | None = None):
    if device_id:
        r = st.rows(f"SELECT {COLS} FROM telemetry WHERE device_id=? ORDER BY id DESC LIMIT 1", (device_id,))
        return r[0] if r else None
    return st.rows(f"SELECT {COLS} FROM telemetry WHERE id IN (SELECT MAX(id) FROM telemetry GROUP BY device_id)")


def window(st: Storage, device_id: str, limit: int = 300):
    rows = st.rows(f"SELECT {COLS} FROM telemetry WHERE device_id=? ORDER BY id DESC LIMIT ?", (device_id, limit))
    return list(reversed(rows))


def between(st: Storage, device_id: str, t0: str, t1: str):
    return st.rows(f"SELECT {COLS} FROM telemetry WHERE device_id=? AND ts>=? AND ts<=? ORDER BY id", (device_id, t0, t1))
