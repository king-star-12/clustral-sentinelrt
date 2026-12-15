# Agent execution log
## 1. Host inspection - done
Ubuntu 24.04.5 x86-64, 15 GiB RAM, 60 GiB free, no /dev/kvm, no qemu, no qcc. See host-report.txt. Container is cloud-hosted; no myQNX account.
## 2. Ordinary dependencies - partial
Python venv with fastapi/uvicorn/pydantic/pytest/httpx installed. qemu NOT installed (only useful once QNX image exists).
## 3. QNX install / boot / on-target execution - BLOCKED (user step)
Needs authenticated QNX Software Center + license. Nothing in this repo is QNX runtime evidence.
## 4. Agent, backend, dashboard, tests - done on host (HOSTDEV fallback)
Bug found+fixed: watchdog false-positive from 200 ms publisher idle wait; leading-loss gap detection added. Tests: see evidence/test-results.md.
