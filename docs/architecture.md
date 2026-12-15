# Architecture

![Clustral SentinelRT architecture](architecture.png)

```
 QNX 8.0 guest (QEMU)                              Host (Ubuntu x86-64)
 ┌──────────────────────────────┐   JSON Lines    ┌─────────────────────────────────────────┐
 │ A sensor ─► queue ─► B monitor│   over TCP     │ tcp_ingest ─► SQLite ─► detectors        │
 │ (monotonic)   (bounded)  │    │ ───────────►   │   │  correlation ► incidents             │
 │                ▼ out queue│    │ (reconnect,    │   ▼  investigation / risk / report       │
 │ D watchdog   C publisher ─┘    │  bounded buf)  │ FastAPI REST + WS ─► static dashboard    │
 └──────────────────────────────┘                  └─────────────────────────────────────────┘
```
- The on-device monitor (thread B) decides locally and never depends on the backend or AI.
- Queues are bounded; policy is **drop oldest + count**. A line leaves the publish queue only after a successful send (at-least-once; backend de-duplicates on `(device_id, run_id, sequence)`).
- Backend repeats detection independently (threshold, frozen baseline, rate-of-change, persistence, quality) and imports device events as `qnx_local` anomalies.
- Gaps are recorded, including loss before the first received sample of a run.
- Dashboard deviation from the spec: static HTML/JS served by the backend (no React/Next build), chosen for minimal footprint.

Thread priorities (only with `--rt-priorities`, return codes checked, failure non-fatal): watchdog 25, sensor 20, monitor 18, publisher 10.
