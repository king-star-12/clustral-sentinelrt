"""Transparent risk indicators: margin to threshold and linear-trend projection with explicit uncertainty.
Indicative only: synthetic data, linear extrapolation, no validated failure model."""
from . import config as C


def _fit(ys):
    n = len(ys)
    if n < 5:
        return None
    xs = list(range(n)); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs); sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx == 0:
        return None
    slope = sxy / sxx; icpt = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys); ss_res = sum((y - (icpt + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return slope, r2


def assess(rows: list[dict], baseline: dict | None = None) -> dict:
    rows = [r for r in rows if r["sensor_valid"]][-40:]
    out = {"method": "least-squares slope over last <=40 valid samples; linear extrapolation", "indicators": [],
           "uncertainty": "Indicative only. Synthetic data; not a validated failure-prediction model."}
    if len(rows) < 5:
        out["note"] = "insufficient samples for trend"
        return out
    span_ms = rows[-1]["mono_ms"] - rows[0]["mono_ms"]
    ms_per = span_ms / (len(rows) - 1) if span_ms > 0 else None
    for s, (warn, crit) in C.THRESHOLDS.items():
        ys = [r[s] for r in rows]; v = ys[-1]
        base = (baseline or {}).get(s, (ys[0], 0))[0]
        margin = None if crit == base else round((v - base) / (crit - base), 3)
        fit = _fit(ys); ind = {"sensor": s, "latest": v, "warn": warn, "critical": crit, "baseline": base,
                               "fraction_of_baseline_to_critical": margin}
        if fit and fit[0] > 0 and fit[1] >= 0.5 and v < crit:
            slope, r2 = fit
            ind.update(slope_per_sample=round(slope, 5), fit_r2=round(r2, 3),
                       samples_to_critical=round((crit - v) / slope, 1),
                       seconds_to_critical=round((crit - v) / slope * ms_per / 1000, 1) if ms_per else None,
                       confidence="low" if r2 < 0.8 else "moderate")
        else:
            ind["trend"] = "no reliable rising trend" if fit else "insufficient data"
        out["indicators"].append(ind)
    return out
