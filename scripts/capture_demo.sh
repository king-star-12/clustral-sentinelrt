#!/usr/bin/env bash
# Captures API snapshots + report for a run in .run/ (agent must already be running via start_all.sh). Dashboard screenshot if playwright exists.
cd "$(dirname "$0")/.."; D=evidence/demo-$(date -u +%Y%m%dT%H%M%SZ); mkdir -p "$D"
for e in health api/devices api/incidents api/anomalies api/telemetry/latest; do curl -fs http://127.0.0.1:8000/$e > "$D/$(echo $e | tr / _).json"; done
iid=$(python3 -c "import json;d=json.load(open('$D/api_incidents.json'));print(d[0]['id'] if d else '')")
[ -n "$iid" ] && { curl -fs -X POST http://127.0.0.1:8000/api/investigations/$iid > "$D/investigation.json"; curl -fs http://127.0.0.1:8000/api/reports/$iid > "$D/report-$iid.md"; }
[ -f .run/agent.log ] && cp .run/agent.log "$D/agent.log"
node -e "
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1500,height:1300}});
await p.goto('http://127.0.0.1:8000/');await p.waitForTimeout(3500);await p.screenshot({path:'$D/dashboard.png',fullPage:true});await b.close()})()" 2>/dev/null || echo "(no screenshot: playwright unavailable)"
echo "captured to $D"
