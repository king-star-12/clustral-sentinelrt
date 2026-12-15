#!/usr/bin/env bash
# Reports prerequisites. Exit 0 = host-side ready; QNX items reported separately (exit 3 if only QNX is missing).
cd "$(dirname "$0")/.."
miss=0; qmiss=0
ok(){ printf "  [ok]   %s\n" "$1"; }; bad(){ printf "  [MISS] %s\n" "$1"; miss=1; }; qbad(){ printf "  [QNX-MISSING] %s\n" "$1"; qmiss=1; }
echo "Host:"; echo "  $(uname -sm) / $(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-?}")"
[ "$(uname -m)" = x86_64 ] && ok "x86-64" || bad "x86-64 host required for QNX SDP/QEMU"
for c in git python3 gcc make curl; do command -v $c >/dev/null && ok "$c" || bad "$c"; done
command -v node >/dev/null && ok "node $(node --version)" || echo "  [info] node not needed (dashboard is static)"
[ -d .venv ] && ok ".venv" || bad ".venv (python3 -m venv .venv && . .venv/bin/activate && pip install fastapi 'uvicorn[standard]' pydantic pytest httpx)"
[ -d .venv ] && .venv/bin/python -c "import fastapi,uvicorn,pydantic" 2>/dev/null && ok "python deps" || bad "python deps"
for f in backend/app/main.py dashboard/public/index.html qnx/sensor_agent/main.c; do [ -f $f ] && ok "$f" || bad "$f"; done
for p in 8000 9009; do (ss -ltn 2>/dev/null | grep -q ":$p ") && bad "port $p already in use" || ok "port $p free"; done
echo "QNX:"
command -v qemu-system-x86_64 >/dev/null && ok "qemu-system-x86_64" || qbad "qemu-system-x86_64 (apt-get install qemu-system-x86)"
[ -e /dev/kvm ] && ok "/dev/kvm" || echo "  [info] no /dev/kvm: QEMU would use slow software emulation"
if [ -n "${QNX_HOST:-}" ] && command -v qcc >/dev/null; then ok "QNX SDP env (QNX_HOST=$QNX_HOST)"; qcc -V 2>&1 | head -5; else qbad "QNX SDP not sourced (source <install>/qnxsdp-env.sh) / qcc not found"; fi
[ -n "${QNX_VARIANT:-}" ] && ok "QNX_VARIANT=$QNX_VARIANT" || qbad "QNX_VARIANT unset (choose an x86_64 variant from 'qcc -V')"
[ -n "${SENTINEL_QNX_SSH:-}" ] && ok "SENTINEL_QNX_SSH set" || qbad "SENTINEL_QNX_SSH unset (guest login, e.g. root@<guest-ip>; verify the real address first)"
[ $miss -ne 0 ] && exit 1; [ $qmiss -ne 0 ] && { echo "Host side ready; QNX prerequisites missing."; exit 3; }; echo "All prerequisites present."
