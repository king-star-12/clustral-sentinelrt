#!/usr/bin/env bash
# Copies the QNX binary to the guest. Transport is whatever your verified guest supports; this uses scp to $SENTINEL_QNX_SSH.
# Verify the guest address and that sshd is running in the guest FIRST (see docs/qnx-setup.md). Nothing is assumed.
set -e; cd "$(dirname "$0")/../sensor_agent"
[ -n "${SENTINEL_QNX_SSH:-}" ] || { echo "SENTINEL_QNX_SSH unset (e.g. root@<verified guest ip>)"; exit 3; }
[ -f build/qnx/sentinel_agent ] || { echo "build/qnx/sentinel_agent missing: run build_qnx.sh"; exit 2; }
ssh "$SENTINEL_QNX_SSH" uname -a | tee ../../evidence/qnx-uname.txt | grep -q QNX || { echo "target did not identify as QNX"; exit 2; }
scp build/qnx/sentinel_agent "$SENTINEL_QNX_SSH:/tmp/sentinel_agent" && ssh "$SENTINEL_QNX_SSH" chmod +x /tmp/sentinel_agent && echo deployed
