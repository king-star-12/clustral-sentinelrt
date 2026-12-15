# Telemetry protocol (schema 1.0)
One JSON object per line over TCP. `type` is `telemetry` (default) or `event`. Common: `schema_version, device_id, run_id (agent start epoch), sequence, timestamp_utc (wall clock), mono_ms (monotonic), source`.
Telemetry adds `synthetic, vibration_mm_s, temperature_c, current_a, power_w, rpm, encoder_deviation, sensor_valid, application_health, missed_deadlines, scenario`.
Event adds `event_kind, sensor, value, limit, detail` (kinds: threshold_warn, threshold_critical, baseline_deviation, rate_of_change, stale_data, invalid_sensor, protective_action_simulated, watchdog_*).
Backend rejects malformed JSON / schema violations to the `quarantine` table; duplicates are ignored; gaps recorded.
