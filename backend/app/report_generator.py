import json
from .storage import Storage
from . import investigation as I, telemetry as T, risk_engine


def build(st: Storage, incident_id: str) -> str | None:
    inc = st.one("SELECT * FROM incidents WHERE id=?", (incident_id,))
    if not inc:
        return None
    inv = I.generate(st, incident_id)   # regenerate from stored evidence: never invent
    anoms = st.rows("SELECT * FROM anomalies WHERE incident_id=? ORDER BY id", (incident_id,))
    events = st.rows("SELECT * FROM events WHERE device_id=? AND ts>=? ORDER BY id LIMIT 200", (inc["device_id"], inc["first_detected_at"]))
    rows = T.window(st, inc["device_id"], 40)
    L = [f"# Incident report {incident_id}", "", f"- Device: **{inc['device_id']}** (SYNTHETIC telemetry)", f"- Severity: {inc['severity']}  |  Status: {inc['status']}",
         f"- First detected: {inc['first_detected_at']}  |  Last anomaly: {inc['last_anomaly_at']}",
         f"- Human review: **{inc['review_state']}** {inc['review_note']}", "", "> Hypotheses only; not confirmed diagnoses. Requires human review.", "",
         "## Summary", inv["summary"], "", "## Event timeline", "| Time (UTC) | Seq | Origin | Rule | Sensor | Severity | Reason |", "|---|---|---|---|---|---|---|"]
    for a in anoms:
        L.append(f"| {a['ts']} | {a['sequence']} | {a['origin']} | {a['rule']} | {a['sensor']} | {a['severity']} | {a['reason']} |")
    L += ["", "## Detection rules and thresholds", "```json", json.dumps(inv["detection_rules"], indent=1), "```", "", "## Correlated evidence"]
    L += [f"- {o}" for o in inv["observations"]]
    L += ["", "## Hypotheses (ranked by evidence coverage)"]
    for h in inv["hypotheses"]:
        L += [f"### {h['cause']}  (confidence: {h['confidence']}, coverage {h['evidence_coverage']})", "**Evidence for**"] + [f"- {x}" for x in h["evidence_for"]] + \
             ["**Evidence against / not observed**"] + [f"- {x}" for x in (h["evidence_against"] or ["none recorded"])] + ["**Limitations**"] + [f"- {x}" for x in h["limitations"]] + [""]
    L += ["## Relevant telemetry (latest 40 samples)", "| Seq | Time | vib mm/s | temp C | current A | rpm | enc dev | valid |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['sequence']} | {r['ts']} | {r['vibration_mm_s']:.2f} | {r['temperature_c']:.1f} | {r['current_a']:.2f} | {r['rpm']:.0f} | {r['encoder_deviation']:.3f} | {bool(r['sensor_valid'])} |")
    L += ["", "## Device-side (QNX) events"] + [f"- {e['ts']} seq {e['sequence']} {e['kind']} {e['sensor']}: {e['detail']}" for e in events] if events else ["", "## Device-side (QNX) events", "- none received"]
    L += ["", "## Risk indicators (indicative)", "```json", json.dumps(risk_engine.assess(rows), indent=1), "```", "",
          "## Missing information / limitations"] + [f"- {m}" for m in inv["missing_information"]] + \
         ["", "## Recommended human checks"] + [f"- {m}" for m in inv["recommended_human_checks"]]
    return "\n".join(L) + "\n"
