#!/usr/bin/env bash
# Stops only processes recorded in .run/*.pid (started by start_all.sh). Add --qnx-app to also stop the guest app.
cd "$(dirname "$0")/.."; RUN=$PWD/.run
[ "${1:-}" = "--qnx-app" ] && [ -n "${SENTINEL_QNX_SSH:-}" ] && ssh "$SENTINEL_QNX_SSH" "slay sentinel_agent" 2>&1 | head -2
for n in agent backend; do
  if [ -f "$RUN/$n.pid" ]; then pid=$(cat "$RUN/$n.pid"); if kill -0 "$pid" 2>/dev/null; then kill "$pid" && echo "stopped $n ($pid)"; fi; rm -f "$RUN/$n.pid"; fi
done
echo "QNX VM is not stopped by this script; shut it down from its own console."
