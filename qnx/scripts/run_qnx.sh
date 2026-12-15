#!/usr/bin/env bash
# Runs the agent INSIDE the QNX guest. Host address must be the verified guest->host address (SENTINEL_HOST_ADDR; do not assume 10.0.2.2).
set -e; cd "$(dirname "$0")/../.."
SCEN="${1:-normal}"; : "${SENTINEL_QNX_SSH:?unset}" "${SENTINEL_HOST_ADDR:?unset: verified guest-to-host address}"
[ "${SENTINEL_HOST_BIND:-127.0.0.1}" = 127.0.0.1 ] && echo "NOTE: backend binds 127.0.0.1; set SENTINEL_TCP_HOST so the guest can reach it (or use QEMU port forwarding per docs)."
ssh "$SENTINEL_QNX_SSH" "slay sentinel_agent 2>/dev/null; nohup /tmp/sentinel_agent --scenario $SCEN --host $SENTINEL_HOST_ADDR --port ${SENTINEL_TCP_PORT:-9009} --rt-priorities > /tmp/agent.log 2>&1 &"
sleep 2; ssh "$SENTINEL_QNX_SSH" "pidin -p sentinel_agent; tail -5 /tmp/agent.log" | tee evidence/qnx-agent-running.txt
