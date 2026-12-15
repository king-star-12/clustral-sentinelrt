"""Cross-sensor correlation: anomalies within CORRELATION_WINDOW_S of each other join one incident."""
from datetime import datetime, timezone
from . import config as C
from .storage import Storage


def to_epoch(ts: str) -> float:
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def attach(st: Storage, device_id: str, anomaly_id: int, ts: str, severity: str) -> str:
    e = to_epoch(ts)
    inc = st.one("SELECT * FROM incidents WHERE device_id=? AND status='open' ORDER BY first_epoch DESC LIMIT 1", (device_id,))
    if inc and e - inc["last_epoch"] <= C.CORRELATION_WINDOW_S:
        sev = "critical" if "critical" in (severity, inc["severity"]) else "warning"
        st.exec("UPDATE incidents SET last_epoch=MAX(last_epoch,?), last_anomaly_at=?, severity=? WHERE id=?", (e, ts, sev, inc["id"]))
        iid = inc["id"]
    else:
        n = st.count("incidents") + 1
        iid = f"INC-{n:04d}"
        st.exec("INSERT INTO incidents(id,device_id,status,severity,first_detected_at,last_anomaly_at,first_epoch,last_epoch) VALUES(?,?,?,?,?,?,?,?)",
                (iid, device_id, "open", severity, ts, ts, e, e))
    st.exec("UPDATE anomalies SET incident_id=? WHERE id=?", (iid, anomaly_id))
    return iid


def correlated_sensors(anoms: list[dict]) -> list[str]:
    return sorted({a["sensor"] for a in anoms if a["sensor"] != "all"})
