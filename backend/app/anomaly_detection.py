"""Transparent detectors: thresholds, frozen baseline (mean/std), rate-of-change, persistence, quality.
Every anomaly carries rule, sensor, value, reference (threshold/baseline), window and a human-readable reason."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from . import config as C


@dataclass
class DeviceDetector:
    n_base: int = 0
    bsum: dict = field(default_factory=lambda: {s: 0.0 for s in C.SENSORS})
    bsq: dict = field(default_factory=lambda: {s: 0.0 for s in C.SENSORS})
    base: dict = field(default_factory=dict)       # sensor -> (mean, std)
    hist: dict = field(default_factory=lambda: {s: [] for s in C.SENSORS})
    pers: dict = field(default_factory=dict)
    active: set = field(default_factory=set)
    crit_active: set = field(default_factory=set)
    invalid_active: bool = False

    def _track(self, key, cond: bool) -> bool:
        if cond:
            self.pers[key] = min(self.pers.get(key, 0) + 1, C.PERSIST)
        else:
            self.pers[key] = 0
            self.active.discard(key)
        if self.pers[key] >= C.PERSIST and key not in self.active:
            self.active.add(key)
            return True
        return False

    def rolling(self, sensor: str):
        h = self.hist[sensor][-C.BASELINE_N:]
        if len(h) < 2:
            return None
        m = sum(h) / len(h)
        return m, math.sqrt(sum((x - m) ** 2 for x in h) / len(h))

    def evaluate(self, t: dict) -> list[dict]:
        """t: telemetry dict. Returns anomaly dicts (without ids)."""
        out: list[dict] = []
        seq = t["sequence"]

        def add(rule, sensor, sev, value, ref, window, reason):
            out.append(dict(rule=rule, sensor=sensor, severity=sev, value=value, reference=ref,
                            window=window, reason=reason, sequence=seq, ts=t["ts"], origin="backend"))

        if not t["sensor_valid"]:
            if not self.invalid_active:
                self.invalid_active = True
                add("sensor_quality", "all", "warning", 0, 0, f"seq {seq}", "sensor_valid=false reported by device; sample excluded from baseline and rules")
            return out
        self.invalid_active = False
        if t.get("stale_ts"):
            add("stale_timestamp", "all", "warning", 0, C.STALE_TS_SECONDS, f"seq {seq}", f"timestamp older than {C.STALE_TS_SECONDS}s at receipt")
        if self.n_base < C.BASELINE_N:
            self.n_base += 1
            for s in C.SENSORS:
                self.bsum[s] += t[s]; self.bsq[s] += t[s] ** 2
            if self.n_base == C.BASELINE_N:
                for s in C.SENSORS:
                    m = self.bsum[s] / C.BASELINE_N
                    sd = math.sqrt(max(self.bsq[s] / C.BASELINE_N - m * m, 0.0))
                    self.base[s] = (m, max(sd, C.STD_FLOOR[s]))
        for s in C.SENSORS:
            v = t[s]
            if s in C.THRESHOLDS:
                warn, crit = C.THRESHOLDS[s]
                if self._track(("thr", s), v >= warn):
                    add("threshold", s, "warning", v, warn, f"{C.PERSIST} consecutive samples ending seq {seq}", f"{s}={v:.3f} >= warn threshold {warn} for {C.PERSIST} samples")
                if v >= crit and s not in self.crit_active:
                    self.crit_active.add(s)
                    add("threshold", s, "critical", v, crit, f"seq {seq}", f"{s}={v:.3f} >= critical threshold {crit}")
                elif v < crit:
                    self.crit_active.discard(s)
            if s in self.base:
                m, sd = self.base[s]
                z = abs(v - m) / sd
                if self._track(("base", s), z > C.BASELINE_SIGMA):
                    add("baseline_deviation", s, "warning", v, m, f"baseline = first {C.BASELINE_N} samples (mean {m:.3f}, std {sd:.3f})", f"{s}={v:.3f} deviates {z:.1f} sigma from baseline mean {m:.3f}")
            h = self.hist[s]
            if len(h) >= C.RATE_K:
                d = abs(v - h[-C.RATE_K])
                if self._track(("rate", s), d > C.RATE_LIMIT[s]):
                    add("rate_of_change", s, "warning", d, C.RATE_LIMIT[s], f"{C.RATE_K} samples ending seq {seq}", f"{s} changed {d:.3f} over {C.RATE_K} samples (limit {C.RATE_LIMIT[s]})")
            h.append(v)
            if len(h) > 200:
                del h[:100]
        return out
