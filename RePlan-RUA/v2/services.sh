#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
source "$D/../env.sh"
cd "$D"
export D PYTHONPATH="$ROOT:$PYTHONPATH" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export SAM_GPU=${SAM_DEVICE:-7} SAM_PORT=29301 SAM3_URL=http://127.0.0.1:29301
export REPLICA_IDS="${LLM_DEVICES:-2 3 4 5 6}"
sha256sum -c runner.sha256
cmp policies.py ../g40/policies.py
cmp gate.py ../g40/gate.py
test ! -e runs/complete.json
mkdir -p logs
exec 9>logs/batch.lock
flock -n 9 || exit 1
sha256sum -c baseline.sha256 >logs/checksum.log 2>&1 9>&- &
verifypid=$!
"$PY" - <<'PY'
import subprocess,socket,os
ids=list(map(int,os.environ['REPLICA_IDS'].split()))
sam=int(os.environ['SAM_GPU'])
assert ids and len(set(ids))==len(ids) and sam not in ids
for i in ids+[sam]:
    mem=int(subprocess.check_output(['nvidia-smi','-i',str(i),'--query-gpu=memory.free','--format=csv,noheader,nounits']))
    used=int(subprocess.check_output(['nvidia-smi','-i',str(i),'--query-gpu=memory.used','--format=csv,noheader,nounits']))
    assert used<1000 and mem>=(13000 if i==sam else 37000),(i,mem,used)
for port in [29301]+[b+i for i in ids for b in (29081,29711)]:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(('127.0.0.1',port))
PY
jobs_rua=()
cleanup_rua(){
  for pid in "${jobs_rua[@]}";do kill -TERM "$pid" 2>/dev/null || true;done
  wait || true
}
trap cleanup_rua EXIT
trap 'exit 130' TERM INT
bash "$ROOT/services.sh" sam >logs/sam.log 2>&1 9>&- &
jobs_rua+=("$!")
sed -e 's|^source .*env.sh"$|source "$ROOT/env.sh"|' -e 's/MAX_MODEL_LEN=32768/MAX_MODEL_LEN=131072/' "$ROOT/services.sh" >logs/large.sh
for gpu in $REPLICA_IDS;do
  export LLM_GPU=$gpu LLM_PORT=$((29081+gpu)) GW_PORT=$((29711+gpu))
  bash logs/large.sh llm >logs/llm$gpu.log 2>&1 9>&- &
  jobs_rua+=("$!")
  "$PY" -u "$FAST/serving/local_gateway.py" --port "$GW_PORT" --model "$MODEL" --upstream "http://127.0.0.1:$LLM_PORT/v1/chat/completions" --records-dir "$D/logs/gateway$gpu" >logs/gw$gpu.log 2>&1 9>&- &
  jobs_rua+=("$!")
  sleep 1
done
for i in $(seq 1 350);do
  for p in "${jobs_rua[@]}";do kill -0 "$p" || exit 3;done
  ok=yes
  for gpu in $REPLICA_IDS;do
     port=$((29081+gpu))
     curl -fsS --max-time 2 http://127.0.0.1:$port/v1/models >/dev/null 2>&1 || ok=no
  done
  curl -fsS --max-time 2 "$SAM3_URL/health" >/dev/null 2>&1 || ok=no
  if [[ $ok = yes ]];then break;fi
  sleep 2
done
[[ $ok == yes ]]
probes=()
for gpu in $REPLICA_IDS;do
   API_BASE="http://127.0.0.1:$((29711+gpu))/v1" "$PY" -u "$ROOT/check_api.py" >logs/probe$gpu.log 2>&1 &
   probes+=("$!")
done
for p in "${probes[@]}";do wait "$p";done
echo "Services ready $(date -Iseconds)"
wait "$verifypid"
sha256sum -c runner.sha256
date -Iseconds > start.time
"$PY" -u batch.py
date -Iseconds > end.time
echo "Batch complete $(date -Iseconds)"
