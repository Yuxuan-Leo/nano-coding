#!/usr/bin/env bash
# Run after the experiment, or once the service lock is held.
set -euo pipefail
source "$(dirname "$0")/env.sh"
export RUN_ID=${RUN_ID:-object50}
d="runs/$RUN_ID"
test -s "$d/plan.json"
exec 8>logs/services.lock
flock 8
bash run.sh report > /dev/null
"$PY" report.py
"$PY" - "$d/summary.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
if not (r['valid_A']==50 and r['AA_n']==min(5,r['eligible']) and r['AB_n']==r['eligible']):
    sys.exit("Incomplete: see REPORT.md and invalid.json. No final archive written.")
PY
tar -czf "$RUN_ID-summary.tar.gz.tmp" -C "$d" plan.json summary.json episodes.csv pairs.json review_template.csv REPORT.md
mv "$RUN_ID-summary.tar.gz.tmp" "$RUN_ID-summary.tar.gz"
echo "Complete: $RUN_ID-summary.tar.gz"
