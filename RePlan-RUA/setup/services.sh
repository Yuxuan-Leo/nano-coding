#!/usr/bin/env bash
# One process per service. The default "with" mode releases both GPUs on exit.
set -euo pipefail
source "$(dirname "$0")/env.sh"
export NO_PROXY=127.0.0.1,localhost HF_HUB_OFFLINE=1 CUDA_DEVICE_ORDER=PCI_BUS_ID
export OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false
export CUDA_HOME=${CUDA_HOME_RUA:-/usr/local/cuda-12.4}
export PATH="$CUDA_HOME/bin:$ROOT/py311/bin:$PATH"
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
export TRITON_CACHE_DIR="$ROOT/cache/triton" VLLM_CACHE_ROOT="$ROOT/cache/vllm"
export VLLM_USAGE_SOURCE=production VLLM_NO_USAGE_STATS=1
export TORCHINDUCTOR_CACHE_DIR="$ROOT/cache/inductor"
export MODEL_PATH="$ROOT/data/4b" SAM3_CHECKPOINT_PATH="$ROOT/data/sam3/sam3.pt"
export HOST=127.0.0.1 SPEC_METHOD=none TP_SIZE=1 SERVED_NAME="$MODEL" PORT="$LLM_PORT"
export PYTHON_BIN="$ROOT/llm/bin/python" MAX_MODEL_LEN=32768 MAX_NUM_SEQS=1
export MAX_IMAGES=20 MAX_NUM_BATCHED_TOKENS=8192 GPU_MEM_UTIL=0.80 MAX_NEW_TOKENS=8192
export TEMPERATURE=0.0 TOP_P=1.0 ENABLE_THINKING=false
case "${1:-}" in
 sam)
   unset PYTHONPATH
   export LD_LIBRARY_PATH="$ROOT/py311/lib:${LD_LIBRARY_PATH:-}"
   export CUDA_VISIBLE_DEVICES="$SAM_GPU"
   exec "$ROOT/sam/bin/python" -u "$FAST/harness/services/sam3_server.py" --checkpoint "$SAM3_CHECKPOINT_PATH" --port "$SAM_PORT" ;;
 llm)
   unset PYTHONPATH
   export LD_LIBRARY_PATH="$ROOT/py311/lib:${LD_LIBRARY_PATH:-}"
   export CUDA_VISIBLE_DEVICES="$LLM_GPU"
   exec bash "$FAST/serving/serve_vllm.sh" --enforce-eager --seed 0 ;;
 gateway)
   exec "$PY" -u "$FAST/serving/local_gateway.py" --port "$GW_PORT" --model "$MODEL" \
    --upstream "http://127.0.0.1:$LLM_PORT/v1/chat/completions" --records-dir "$ROOT/logs/gateway_records" ;;
 check)
   "$PY" check_api.py ;;
 with)
   shift
   [[ "$#" -gt 0 ]] || exit 2
   exec 9>logs/services.lock
   flock -n 9 || { echo 'Another study is active';exit 2; }
   "$PY" - <<'PY'
import os,socket,subprocess
assert os.environ['LLM_GPU']!=os.environ['SAM_GPU']
for k,need in [('LLM_GPU',35000),('SAM_GPU',12500)]:
    gpu=os.environ[k]
    free=int(subprocess.check_output(['nvidia-smi','-i',gpu,'--query-gpu=memory.free','--format=csv,noheader,nounits']).strip())
    if free<need: raise SystemExit(f'GPU {gpu}: {free} MiB free, need {need}. Select another GPU.')
for k in ['GW_PORT','LLM_PORT','SAM_PORT']:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(('127.0.0.1',int(os.environ[k])))
PY
   jobs_rua=()
   cleanup_rua() { local j; for j in "${jobs_rua[@]}"; do kill -TERM "$j" 2>/dev/null || true; done; wait || true; }
   trap cleanup_rua EXIT
   trap 'exit 130' INT TERM
   for service in sam llm gateway; do
     bash services.sh "$service" >"logs/$service.log" 2>&1 9>&- &
     jobs_rua+=("$!")
   done
   for i in $(seq 1 300); do
     for p in "${jobs_rua[@]}"; do kill -0 "$p" 2>/dev/null || { tail -n 15 logs/{llm,sam,gateway}.log; exit 1; }; done
     if env -u LD_LIBRARY_PATH curl -fsS --max-time 2 "$SAM3_URL/health" >/dev/null 2>&1 &&
        env -u LD_LIBRARY_PATH curl -fsS --max-time 2 "http://127.0.0.1:$LLM_PORT/v1/models" >/dev/null 2>&1 &&
        env -u LD_LIBRARY_PATH curl -fsS --max-time 2 "$API_BASE" >/dev/null 2>&1; then break; fi
     sleep 2
   done
   "$PY" check_api.py
   "$@" ;;
 *) echo 'bash services.sh with ./py311/bin/python phase1.py all | sam | llm | gateway | check'; exit 2 ;;
esac
