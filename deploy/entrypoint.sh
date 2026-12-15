#!/bin/sh
# Container demo: backend + a LABELLED Linux/synthetic feeder agent (NOT QNX). TCP ingest stays on 127.0.0.1 (not published).
[ -n "$SENTINEL_API_TOKEN" ] || { echo "SENTINEL_API_TOKEN must be set for a public deployment"; exit 1; }
( sleep 3; while true; do /app/qnx/sensor_agent/build/host/sentinel_agent_HOSTDEV --scenario "$SENTINEL_DEMO_SCENARIO" --interval-ms 300 --port 9009 >/dev/null 2>&1; sleep 5; done ) &
exec python -m uvicorn backend.app.main:create_app --factory --host 0.0.0.0 --port 8000
