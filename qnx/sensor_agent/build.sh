#!/usr/bin/env bash
# Usage: ./build.sh host            # Linux dev fallback (labelled HOSTDEV)
#        QNX_VARIANT=<v> ./build.sh qnx   # real QNX build; requires sourced qnxsdp-env.sh
set -euo pipefail
cd "$(dirname "$0")"
mode="${1:-host}"
mkdir -p ../../evidence
log="../../evidence/build-$mode.log"
{
  echo "== build $mode $(date -u +%FT%TZ)"
  if [ "$mode" = qnx ]; then
    [ -n "${QNX_HOST:-}" ] && [ -n "${QNX_TARGET:-}" ] || { echo "QNX_HOST/QNX_TARGET unset: source the real qnxsdp-env.sh first"; exit 2; }
    command -v qcc >/dev/null || { echo "qcc not found"; exit 2; }
    qcc -V 2>&1 || true            # records available variants
    : "${QNX_VARIANT:?set QNX_VARIANT to an x86_64 variant listed above}"
    make qnx QNX_VARIANT="$QNX_VARIANT"
    file build/qnx/sentinel_agent || true
  else
    gcc --version | head -1
    make host
    echo "NOTE: HOSTDEV binary is Linux, NOT QNX."
  fi
} 2>&1 | tee "$log"
