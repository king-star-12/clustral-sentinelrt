# Test results

Run: 2026-12-13T18:28:35Z on Linux x86_64, exit code 0

SKIPPED tests need a live QNX 8.0 target/toolchain and are NOT passes. Tests marked hostdev use the Linux fallback binary (NOT QNX evidence).

```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.2.0, pluggy-1.7.0 -- /home/user/lifecycle-hub/clustral-sentinelrt/.venv/bin/python
rootdir: /home/user/lifecycle-hub/clustral-sentinelrt
configfile: pyproject.toml
testpaths: backend/tests, tests
plugins: anyio-4.16.0
collecting ... collected 26 items

backend/tests/test_backend.py::test_backend_health PASSED                [  3%]
backend/tests/test_backend.py::test_dashboard_health PASSED              [  7%]
backend/tests/test_backend.py::test_telemetry_schema PASSED              [ 11%]
backend/tests/test_backend.py::test_invalid_telemetry PASSED             [ 15%]
backend/tests/test_backend.py::test_sequence_ordering_and_duplicates PASSED [ 19%]
backend/tests/test_backend.py::test_sequence_gap_detection PASSED        [ 23%]
backend/tests/test_backend.py::test_stale_timestamp_flagged PASSED       [ 26%]
backend/tests/test_backend.py::test_threshold_detection PASSED           [ 30%]
backend/tests/test_backend.py::test_baseline_deviation PASSED            [ 34%]
backend/tests/test_backend.py::test_normal_samples_make_no_anomalies PASSED [ 38%]
backend/tests/test_backend.py::test_multisensor_correlation_and_investigation PASSED [ 42%]
backend/tests/test_backend.py::test_single_sensor_prompts_sensor_malfunction_hypothesis PASSED [ 46%]
backend/tests/test_backend.py::test_model_output_validation_rejects_unreferenced_claims PASSED [ 50%]
backend/tests/test_backend.py::test_report_generation_and_api PASSED     [ 53%]
backend/tests/test_backend.py::test_tcp_ingestion_hostile_clients PASSED [ 57%]
backend/tests/test_integration.py::test_hostdev_application_build PASSED [ 61%]
backend/tests/test_integration.py::test_normal_scenario PASSED           [ 65%]
backend/tests/test_integration.py::test_degrading_scenario PASSED        [ 69%]
backend/tests/test_integration.py::test_critical_scenario PASSED         [ 73%]
backend/tests/test_integration.py::test_backend_disconnect_and_reconnection PASSED [ 76%]
backend/tests/test_integration.py::test_queue_saturation_drops_oldest_and_reports_gaps PASSED [ 80%]
backend/tests/test_integration.py::test_qnx_watchdog_logic_hostdev PASSED [ 84%]
backend/tests/test_integration.py::test_agent_rejects_bad_args PASSED    [ 88%]
backend/tests/test_integration.py::test_qnx_application_build SKIPPED    [ 92%]
backend/tests/test_integration.py::test_qnx_application_execution SKIPPED [ 96%]
backend/tests/test_integration.py::test_qnx_watchdog SKIPPED (no liv...) [100%]

=============================== warnings summary ===============================
.venv/lib/python3.13/site-packages/fastapi/testclient.py:1
  /home/user/lifecycle-hub/clustral-sentinelrt/.venv/lib/python3.13/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
SKIPPED [1] backend/tests/test_integration.py:87: QNX SDP not installed/sourced or QNX_VARIANT unset
SKIPPED [1] backend/tests/test_integration.py:94: no live QNX guest (set SENTINEL_QNX_SSH=user@host)
SKIPPED [1] backend/tests/test_integration.py:101: no live QNX guest (set SENTINEL_QNX_SSH=user@host)
================== 23 passed, 3 skipped, 1 warning in 24.26s ===================
```
