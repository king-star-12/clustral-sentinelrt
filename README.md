# Clustral SentinelRT
Edge operational-intelligence prototype: a QNX-resident agent produces synthetic robot-motor telemetry and monitors it locally; a host backend correlates anomalies, builds evidence-backed investigations, and a dashboard shows it. *Detect the deviation. Investigate the cause. Anticipate the failure.*

## Honest status
| Item | State |
|---|---|
| QNX SDP 8.0 / QEMU boot / execution inside QNX | **DONE 2026-12-15**: SDP 8.0 installed, QNX 8.0.0 booted in QEMU (KVM), agent cross-built with `qcc` and running inside the guest, streaming to the backend. Evidence: `evidence/qnx/qnx-run-2026-12-15.md` |
| C agent (4 threads) | builds with `qcc` (gcc_ntox86_64) and runs in QNX; also builds on Linux as a labelled HOSTDEV fallback |
| Backend, detectors, correlation, investigation, report, dashboard | working, tested on host |
| Tests | `evidence/test-results.md` (host/hostdev). QNX run evidence is manual: see evidence/qnx. Outage test on QNX: 1 sample lost at the cut (detected as a gap) |

Not claimed: certification, hard-real-time, hardware validation, validated thresholds. Hypotheses are not diagnoses. License file intentionally not chosen yet (needs Clustral ownership/dependency review).

## Quick start (host, HOSTDEV fallback)
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install fastapi "uvicorn[standard]" pydantic pytest httpx
scripts/preflight.sh
scripts/start_all.sh --hostdev --scenario degrading   # dashboard http://127.0.0.1:8000/
scripts/capture_demo.sh; scripts/stop_all.sh
scripts/run_tests.sh
```
Scenarios: `normal`, `degrading`, `critical` (`--scenario`). Outage demo: stop the backend; the agent log keeps showing local events and buffering; restart and sequences stay contiguous (bounded buffer, drop-oldest, gaps are reported).

## Layout
`qnx/sensor_agent` C agent · `backend/app` FastAPI+SQLite · `dashboard/public` static UI · `docs/` · `scripts/` · `evidence/` · `environment/`
Do not commit QNX SDK, images or license material (see .gitignore).

## Architecture

![Architecture](docs/architecture.png)
