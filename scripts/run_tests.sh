#!/usr/bin/env bash
# Runs all host tests + integration (HOSTDEV agent). QNX tests auto-skip without a target and are reported as SKIPPED.
cd "$(dirname "$0")/.."; mkdir -p evidence
[ -d .venv ] && . .venv/bin/activate
out=$(python -m pytest -v -rs -p no:cacheprovider 2>&1); rc=$?
echo "$out" | tail -40
{ echo "# Test results"; echo; echo "Run: $(date -u +%FT%TZ) on $(uname -sm), exit code $rc"; echo
  echo "SKIPPED tests need a live QNX 8.0 target/toolchain and are NOT passes. Tests marked hostdev use the Linux fallback binary (NOT QNX evidence)."; echo
  echo '```'; echo "$out"; echo '```'; } > evidence/test-results.md
exit $rc
