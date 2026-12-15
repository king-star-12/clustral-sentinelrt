#!/usr/bin/env bash
set -e; cd "$(dirname "$0")/../.."; : "${SENTINEL_QNX_SSH:?unset}"; mkdir -p evidence/qnx
for c in "uname -a" "pidin info" "pidin -p sentinel_agent" "ifconfig" "tail -50 /tmp/agent.log"; do echo "### $c"; ssh "$SENTINEL_QNX_SSH" "$c" 2>&1; done > evidence/qnx/guest-$(date -u +%Y%m%dT%H%M%SZ).txt
qcc -V > evidence/qnx/qcc-V.txt 2>&1 || true; echo "collected into evidence/qnx/"
