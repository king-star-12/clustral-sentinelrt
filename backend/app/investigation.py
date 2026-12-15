"""Evidence-based, rule-driven investigation. Produces HYPOTHESES ranked by evidence coverage, never diagnoses.
Optional LLM adapter is provider-neutral, off by default, and its output is schema-validated and labelled."""
from __future__ import annotations
import json, time
from . import config as C
from .correlation import correlated_sensors, to_epoch
from .storage import Storage
from . import telemetry as T
from datetime import datetime, timezone, timedelta

# hypothesis -> {sensor: (direction, weight)}; direction up/down relative to baseline
HYPOTHESES = {
    "Possible bearing wear / increased mechanical friction": {"vibration_mm_s": ("up", 3), "temperature_c": ("up", 2), "current_a": ("up", 2), "rpm": ("down", 1)},
    "Possible mechanical misalignment": {"vibration_mm_s": ("up", 3), "encoder_deviation": ("up", 3), "temperature_c": ("up", 1)},
    "Possible cooling-system degradation": {"temperature_c": ("up", 4), "current_a": ("flat", 1), "vibration_mm_s": ("flat", 1)},
    "Possible abnormal motor loading": {"current_a": ("up", 3), "rpm": ("down", 2), "temperature_c": ("up", 1), "vibration_mm_s": ("flat", 1)},
}


class ModelAdapter:
    """Provider-neutral. Subclass and set SENTINEL_LLM_PROVIDER to enable. Default: none (rule-based only)."""
    name = "none"

    def explain(self, context: dict) -> dict | None:
        return None


def validate_model_output(out: dict, evidence_ids: set[str]) -> dict | None:
    """Strict gate: must be {'text': str, 'evidence_refs': [ids]} with every ref known. Never triggers control."""
    if not isinstance(out, dict) or set(out) != {"text", "evidence_refs"}:
        return None
    refs = out["evidence_refs"]
    if not isinstance(out["text"], str) or not isinstance(refs, list) or not refs or any(r not in evidence_ids for r in refs):
        return None
    return {"text": out["text"], "evidence_refs": refs, "label": "MODEL-GENERATED explanation (unverified)"}


def _direction(sensor: str, anoms: list[dict], base: dict | None) -> str:
    rel = [a for a in anoms if a["sensor"] == sensor and a["rule"] in ("baseline_deviation", "threshold", "rate_of_change")]
    if not rel:
        return "flat"
    a = next((x for x in rel if x["rule"] == "baseline_deviation"), rel[0])
    ref = (base or {}).get(sensor, (None,))[0]
    if a["rule"] == "baseline_deviation" and ref is not None:
        return "up" if a["value"] > ref else "down"
    return "down" if sensor == "rpm" else "up"


def generate(st: Storage, incident_id: str, adapter: ModelAdapter | None = None) -> dict | None:
    inc = st.one("SELECT * FROM incidents WHERE id=?", (incident_id,))
    if not inc:
        return None
    anoms = st.rows("SELECT * FROM anomalies WHERE incident_id=? ORDER BY id", (incident_id,))
    dev = inc["device_id"]
    t0 = (datetime.fromtimestamp(inc["first_epoch"] - C.INVESTIGATION_PAD_S, timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    t1 = (datetime.fromtimestamp(inc["last_epoch"] + C.INVESTIGATION_PAD_S, timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = T.between(st, dev, t0, t1)
    base_rows = [r for r in rows if r["sensor_valid"]][: C.BASELINE_N]
    base = {}
    if len(base_rows) >= C.BASELINE_N:
        for s in C.SENSORS:
            xs = [r[s] for r in base_rows]; m = sum(xs) / len(xs)
            base[s] = (m, (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5)
    # baseline stored on baseline_deviation anomalies is authoritative when the window lacks the early samples
    for a in anoms:
        if a["rule"] == "baseline_deviation" and a["sensor"] not in base and a["origin"] in ("backend", "qnx_local"):
            base[a["sensor"]] = (a["reference"], 0)
    first = min(anoms, key=lambda a: (a["ts"], a["id"])) if anoms else None
    sensors = correlated_sensors(anoms)
    ev_id = lambda a: f"A{a['id']}"
    observations = []
    if first:
        observations.append(f"First abnormal measurement: [{ev_id(first)}] {first['sensor']} via {first['rule']} ({first['origin']}) at {first['ts']} (seq {first['sequence']}): {first['reason']}")
    for a in anoms:
        if first and a["id"] != first["id"] and a["rule"] != "rate_of_change":
            observations.append(f"[{ev_id(a)}] {a['sensor']} {a['rule']} ({a['origin']}, {a['severity']}) at {a['ts']}: {a['reason']}")
    observations.append(f"Correlated sensors in window: {', '.join(sensors) if sensors else 'none'}; telemetry rows in investigation window: {len(rows)}")

    dirs = {s: _direction(s, anoms, base) for s in C.SENSORS}
    hyps = []
    for cause, req in HYPOTHESES.items():
        total = sum(w for _, w in req.values()); matched = 0; f_for, f_against, limits = [], [], []
        for s, (d, w) in req.items():
            got = dirs[s]
            refs = ",".join(ev_id(a) for a in anoms if a["sensor"] == s)
            if d == "flat":
                if got == "flat":
                    matched += w; f_for.append(f"{s} stayed within baseline (consistent; supporting 'absence' evidence)")
                else:
                    f_against.append(f"{s} deviated ({got}) [{refs}], which this hypothesis does not predict")
            elif got == d:
                matched += w; f_for.append(f"{s} deviated {d} from baseline [{refs}]")
            else:
                f_against.append(f"{s} expected to move {d} but showed {got if got != 'flat' else 'no deviation'}")
        active = sum(1 for s, (d, _) in req.items() if d != "flat" and dirs[s] == d)
        if active == 0:
            continue
        cov = matched / total
        conf = "moderate" if cov >= 0.75 and active >= 2 else ("low-to-moderate" if cov >= 0.5 else "low")
        limits.append("Rule-based heuristic on synthetic data; confidence reflects evidence coverage, not a validated probability.")
        hyps.append({"cause": cause, "evidence_for": f_for, "evidence_against": f_against, "confidence": conf,
                     "evidence_coverage": round(cov, 2), "limitations": limits})
    # sensor malfunction hypothesis
    gaps = st.rows("SELECT * FROM gaps WHERE device_id=?", (dev,))
    invalid = [a for a in anoms if a["rule"] in ("sensor_quality", "stale_timestamp")]
    single = len(sensors) == 1
    if invalid or single:
        f_for = [f"[{ev_id(a)}] {a['reason']}" for a in invalid] + ([f"only one sensor ({sensors[0]}) deviated; other channels normal"] if single else [])
        hyps.append({"cause": "Possible sensor malfunction or data-quality problem", "evidence_for": f_for,
                     "evidence_against": ["multiple independent sensors deviated together"] if len(sensors) > 1 else [],
                     "confidence": "low-to-moderate" if invalid else "low", "evidence_coverage": 1.0 if invalid else 0.4,
                     "limitations": ["Cannot distinguish a real fault from a single bad transducer without a redundant measurement."]})
    hyps.sort(key=lambda h: -h["evidence_coverage"])
    missing = ["No maintenance history, load profile, or ambient temperature available.",
               "Data is SYNTHETIC; thresholds are demo values, not validated engineering limits.",
               f"Baseline is the first {C.BASELINE_N} samples of the run and may not represent normal operating range."]
    if gaps:
        missing.append(f"{sum(g['missing'] for g in gaps)} samples missing across {len(gaps)} sequence gap(s); trend evidence may be incomplete.")
    if not rows:
        missing.append("No telemetry rows found in the investigation window.")
    if not any(a["origin"] == "qnx_local" for a in anoms):
        missing.append("No corroborating local QNX monitor event for this incident.")
    inv = {
        "incident_id": incident_id, "device_id": dev,
        "summary": (f"{len(sensors)} sensor channel(s) deviated from baseline on {dev}: {', '.join(sensors)}." if sensors else "Anomalies recorded without a specific sensor channel."),
        "first_detected_at": inc["first_detected_at"], "generated_by": "rule-based engine v1 (deterministic)",
        "observations": observations, "hypotheses": hyps, "missing_information": missing,
        "recommended_human_checks": ["Inspect bearings, coupling and shaft alignment of the affected axis.",
                                     "Check lubrication and cooling airflow; compare against maintenance records.",
                                     "Verify sensor calibration/wiring before acting on a single-channel deviation.",
                                     "Review with a qualified engineer before any operational decision."],
        "requires_human_review": True, "review_state": inc["review_state"],
        "detection_rules": {"thresholds": C.THRESHOLDS, "baseline_sigma": C.BASELINE_SIGMA, "rate_limit": C.RATE_LIMIT, "persistence": C.PERSIST},
        "evidence_ids": [ev_id(a) for a in anoms], "model_explanation": None,
        "safety_notice": "Hypotheses only. This system never controls hardware; any protective action shown is a simulation.",
    }
    adapter = adapter or ModelAdapter()
    if adapter.name != "none":
        raw = adapter.explain({"incident": incident_id, "observations": observations, "hypotheses": hyps})
        inv["model_explanation"] = validate_model_output(raw, set(inv["evidence_ids"])) if raw else None
    st.exec("INSERT OR REPLACE INTO investigations(incident_id,created_at,body) VALUES(?,?,?)", (incident_id, time.time(), json.dumps(inv)))
    return inv
