#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
source "$D/../env.sh"
cd "$D"
export D PYTHONPATH="$ROOT:$PYTHONPATH" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export SAM_GPU=${SAM_DEVICE:-7} SAM_PORT=29301 SAM3_URL=http://127.0.0.1:29301
export REPLICA_IDS="${LLM_DEVICES:-2 4 6}"
sha256sum -c runner.sha256
cmp policies.py ../g40/policies.py
cmp gate.py ../g40/gate.py
test ! -e runs/complete.json
mkdir -p logs

sha256sum -c baseline.sha256 >logs/checksum.log
cmp model.json ../drawer_v2_1220/model.json
date -Iseconds > start.time
"$PY" -u batch.py
date -Iseconds > end.time
"$PY" export_v2.py
