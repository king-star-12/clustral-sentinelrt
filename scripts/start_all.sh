#!/usr/bin/env bash
# Usage: scripts/start_all.sh [--hostdev] [--scenario normal|degrading|critical]
#   default: backend+dashboard, then deploy/run the agent in the live QNX guest (needs SENTINEL_QNX_SSH).
#   --hostdev: run the Linux dev-fallback agent instead (LABELLED, not QNX evidence).
set -uo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; RUN=$ROOT/.run; mkdir -p "$RUN"
SCEN=normal; HOSTDEV=0
while [ $# -gt 0 ]; do case $1 in --hostdev) HOSTDEV=1;; --scenario) SCEN=$2; shift;; *) echo "unknown arg $1"; exit 2;; esac; shift; done
alive(){ [ -f "$RUN/$1.pid" ] && kill -0 "$(cat "$RUN/$1.pid")" 2>/dev/null; }
if alive backend; then echo "backend already running (pid $(cat $RUN/backend.pid))"; else
  [ -d .venv ] || { echo ".venv missing; run scripts/preflight.sh"; exit 1; }
  nohup .venv/bin/python -m uvicorn backend.app.main:create_app --factory --host 127.0.0.1 --port 8000 > "$RUN/backend.log" 2>&1 & echo $! > "$RUN/backend.pid"
fi
for i in $(seq 40); do curl -fs http://127.0.0.1:8000/health >/dev/null && break; sleep 0.25; done
curl -fs http://127.0.0.1:8000/health >/dev/null || { echo "backend failed; see $RUN/backend.log"; exit 1; }
curl -fs http://127.0.0.1:8000/ | grep -q SentinelRT && echo "dashboard OK: http://127.0.0.1:8000/" || { echo "dashboard not served"; exit 1; }
if alive agent; then echo "agent already running"; exit 0; fi
if [ $HOSTDEV = 1 ]; then
  echo "*** HOSTDEV fallback: Linux process, NOT QNX ***"
  qnx/sensor_agent/build.sh host >/dev/null || exit 1
  nohup qnx/sensor_agent/build/host/sentinel_agent_HOSTDEV --scenario "$SCEN" --port 9009 > "$RUN/agent.log" 2>&1 & echo $! > "$RUN/agent.pid"
else
  [ -n "${SENTINEL_QNX_SSH:-}" ] || { echo "No live QNX guest configured (SENTINEL_QNX_SSH). Boot QNX per docs/qnx-setup.md, or use --hostdev for a labelled fallback."; exit 3; }
  qnx/scripts/build_qnx.sh && qnx/scripts/deploy_qnx.sh && qnx/scripts/run_qnx.sh "$SCEN" || exit 1
fi
sleep 3; curl -fs http://127.0.0.1:8000/health | python3 -c "import sys,json; j=json.load(sys.stdin); print('telemetry rows:', j['counts']['telemetry'])"
echo "Backend http://127.0.0.1:8000  (TCP ingest 127.0.0.1:9009)"
