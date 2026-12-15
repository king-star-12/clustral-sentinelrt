"""Runtime configuration (env-overridable). Thresholds are SYNTHETIC DEMO values, not validated limits."""
import os

DB_PATH = os.environ.get("SENTINEL_DB", "sentinel.db")
TCP_HOST = os.environ.get("SENTINEL_TCP_HOST", "127.0.0.1")   # keep off public interfaces
TCP_PORT = int(os.environ.get("SENTINEL_TCP_PORT", "9009"))
STALE_TS_SECONDS = int(os.environ.get("SENTINEL_STALE_TS_S", "3600"))
CONNECTED_WITHIN_S = float(os.environ.get("SENTINEL_CONNECTED_WITHIN_S", "10"))
LLM_PROVIDER = os.environ.get("SENTINEL_LLM_PROVIDER", "")     # empty => deterministic rule-based mode

SENSORS = ["vibration_mm_s", "temperature_c", "current_a", "encoder_deviation", "rpm"]
# (warn, critical) high-side thresholds; rpm has none (baseline/rate only)
THRESHOLDS = {
    "vibration_mm_s": (7.0, 11.0),
    "temperature_c": (75.0, 90.0),
    "current_a": (11.0, 15.0),
    "encoder_deviation": (0.12, 0.25),
}
BASELINE_N = 30          # first N valid samples per run form the frozen baseline
BASELINE_SIGMA = 6.0
STD_FLOOR = {"vibration_mm_s": 0.10, "temperature_c": 0.20, "current_a": 0.08, "encoder_deviation": 0.004, "rpm": 3.0}
RATE_K = 10
RATE_LIMIT = {"vibration_mm_s": 1.2, "temperature_c": 3.0, "current_a": 1.2, "encoder_deviation": 0.03, "rpm": 40.0}
PERSIST = 3
CORRELATION_WINDOW_S = 120   # anomalies closer than this join the same incident
INVESTIGATION_PAD_S = 60     # telemetry window before first / after last anomaly
