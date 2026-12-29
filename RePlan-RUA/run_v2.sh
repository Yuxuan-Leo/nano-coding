#!/usr/bin/env bash
# Run the main V2 benchmark + its perception-only checks in a fresh directory.
set -eo pipefail
D=$(cd "${1:?Pass the directory created by prepare_v2.sh}" && pwd)
test ! -e "$D/runs" && test ! -e "$D/archive" || { echo "Use a fresh directory." >&2; exit 2; }
export RENDER=osmesa
source "$D/../env.sh"
cd "$D"
sha256sum -c runner.sha256
mkdir -p logs
date -Iseconds > launch.time
(
    source "$SIM_ENV"
    cd "$D"
    "$SIM_PY" project.py 0 25 45 > logs/projection0.log
    "$SIM_PY" project.py 3 25 35 > logs/projection3.log
    "$SIM_PY" views.py render
)
grep -h '^LABEL ' logs/projection0.log logs/projection3.log | cut -c7- > testlabels.jsonl
test "$(wc -l < testlabels.jsonl)" -eq 30
bash services.sh > logs/batch_main.log 2>&1 &
manager=$!
trap 'kill -TERM "$manager" 2>/dev/null || true' EXIT
until test -s start.time; do
    if ! kill -0 "$manager" 2>/dev/null; then
        tail -35 logs/batch_main.log >&2
        exit 1
    fi
    sleep 3
done
"$PY" views.py detect > logs/detect.log
test "$(wc -l < views.jsonl)" -eq 80
wait "$manager"
trap - EXIT
test -s runs/complete.json
"$PY" export_v2.py
tar xzf evidence.tgz
"$PY" score.py
"$PY" diagnosis.py
echo "Results saved in $D/report"
