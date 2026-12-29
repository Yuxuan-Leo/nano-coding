# shellcheck shell=bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT"
export ROOT FAST="$ROOT/Fast-RUA" PY="$ROOT/py311/bin/python"
export PIP_INDEX_URL=${PIP_INDEX_URL_RUA:-https://pypi.tuna.tsinghua.edu.cn/simple}
export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_CACHE_DIR="$ROOT/cache/pip" PIP_DEFAULT_TIMEOUT=125
export UV_DEFAULT_INDEX="$PIP_INDEX_URL" UV_CACHE_DIR="$ROOT/cache/uv" UV_HTTP_TIMEOUT=240
export HF_HOME="$ROOT/cache/hf" XDG_CACHE_HOME="$ROOT/cache/xdg" TORCH_HOME="$ROOT/cache/torch"
export PYTHONNOUSERSITE=1 PYTHONPATH="$ROOT/Fast-RUA/harness/src"
export SIM_PY="$ROOT/sim/bin/python" SIM_ENV="$ROOT/data/libero-pro/run.env"
export LLM_GPU=${LLM_GPU:-0} SAM_GPU=${SAM_GPU:-1} RENDER=${RENDER:-osmesa}
export SAM_PORT=${SAM_PORT:-28301} LLM_PORT=${LLM_PORT:-28081} GW_PORT=${GW_PORT:-28711}
export MODEL=fast-rua-4b-sft API_BASE="http://127.0.0.1:$GW_PORT/v1" SAM3_URL="http://127.0.0.1:$SAM_PORT"
export OPENAI_API_KEY=local-eval NO_PROXY=127.0.0.1,localhost
export FR_VERSION=51f1db0f397e14f58b8ea71bb647a7cfe8ed28bd
export SAM_VERSION=8a0d491a3db545df8ef4a72893a01dbb5de8a33d
mkdir -p logs cache runs data
