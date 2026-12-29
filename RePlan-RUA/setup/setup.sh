#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
export PATH="$ROOT/py311/bin:$PATH"
case "${1:-help}" in
  sources)
    for line in "Fast-RUA roboterax/Fast-RUA $FR_VERSION" "sam3 facebookresearch/sam3 $SAM_VERSION"; do
      read -r name repo ver <<<"$line"
      if [[ ! -d "$name" ]]; then
        git init -q "$name"
        git -C "$name" fetch --depth 1 "https://github.com/$repo.git" "$ver"
        git -C "$name" checkout --detach FETCH_HEAD
      fi
      if [[ -d "$name/.git" ]]; then test "$(git -C "$name" rev-parse HEAD)" = "$ver"; fi
    done
    test -s "$FAST/harness/services/sam3_server.py"
    test -s sam3/sam3/model_builder.py ;;
  python)
    if [[ ! -x "$PY" ]]; then
      CONDA_PKGS_DIRS="$ROOT/cache/conda" conda create --prefix "$ROOT/py311" -y --override-channels -c https://repo.anaconda.com/pkgs/main --no-default-packages python=3.11 pip
    fi
    "$PY" -c 'import sys; assert sys.version_info[:2]==(3,11)'
    "$PY" -m pip install uv==0.14.0 numpy==1.26.4 opencv-python-headless==4.11.0.86 httpx==0.28.1 pillow PyYAML
    "$PY" -m pip freeze > logs/policy.freeze
    "$PY" -c 'from rua_harness.runtime.episode import Episode; from rua_harness.benches.libero.session import LiberoSession'
    ;;
  mesa)
    if [[ "$RENDER" == egl ]]; then echo "Use NVIDIA EGL"; exit; fi
    mkdir -p mesa
    cd mesa
    if ! ldconfig -p | grep 'libOSMesa.so.8 ' >/dev/null; then
      fn=$(apt-cache show libosmesa6 | awk '/^Filename:/{if(!v)v=$2} END{print v}')
      sum=$(apt-cache show libosmesa6 | awk '/^SHA256:/{if(!v)v=$2} END{print v}')
      test -n "$fn"; test -n "$sum"
      for site in https://mirrors.aliyun.com/ubuntu https://archive.ubuntu.com/ubuntu https://mirrors.tuna.tsinghua.edu.cn/ubuntu; do
        if curl -fsSL --connect-timeout 12 --max-time 100 "$site/$fn" -o mesa.deb && echo "$sum  mesa.deb" | sha256sum -c -; then break; fi
      done
      echo "$sum  mesa.deb" | sha256sum -c -
      dpkg-deb -x mesa.deb .
      cd usr/lib/x86_64-linux-gnu
      ln -sfn libOSMesa.so.8 libOSMesa.so
      ldd libOSMesa.so.8
    fi
    LD_LIBRARY_PATH="$ROOT/mesa/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}" python3 -c 'import ctypes; ctypes.CDLL("libOSMesa.so.8");print("OSMesa loaded")' ;;
  llm|sam)
    name=$1
    [[ -x "$ROOT/$name/bin/python" ]] || "$PY" -m venv "$ROOT/$name"
    U=("$ROOT/py311/bin/uv" pip install --python "$ROOT/$name/bin/python" --index-url "$PIP_INDEX_URL")
    unset PYTHONPATH
    if [[ "$name" == llm ]]; then
      "${U[@]}" "vllm==0.18.0"
      "$ROOT/llm/bin/python" -c 'import vllm,transformers,torch;print(vllm.__version__,transformers.__version__,torch.__version__);assert torch.cuda.is_available()'
    else
      "${U[@]}" 'setuptools<81' torch==2.7.0 torchvision==0.22.0 'numpy==1.26.4' 'opencv-python-headless==4.11.0.86' 'timm==1.0.22' einops pycocotools decord scipy psutil "$ROOT/sam3"
      "$ROOT/sam/bin/python" -c 'from sam3.model_builder import build_sam3_image_model; import torch;print(torch.__version__);assert torch.cuda.is_available()'
    fi
    "$name/bin/python" -m pip freeze > "logs/$name.freeze" ;;
  sim)
    export VENV="$ROOT/sim" BASE_PY="$PY" DATA_DIR="$ROOT/data/libero-pro" SRC_TARBALL_DIR="$ROOT" PIP_INDEX="$PIP_INDEX_URL"
    export HF_ENDPOINT=${ASSETS_ENDPOINT:-https://hf-mirror.com}
    export PIP_RETRIES=4 PIP_FIND_LINKS="$ROOT/cache"
    wheel="$ROOT/cache/torch-2.7.1+cpu-cp311-cp311-manylinux_2_28_x86_64.whl"
    if [[ -f "$wheel" ]]; then
      echo "a1684793e352f03fa14f78857e55d65de4ada8405ded1da2bf4f452179c4b779  $wheel" | sha256sum -c -
      [[ -x "$SIM_PY" ]] || "$PY" -m venv "$ROOT/sim"
      "$SIM_PY" -m pip install --no-deps "$wheel"
    fi
    unset PYTHONPATH
    bash "$FAST/harness/scripts/setup/setup_libero.sh"
    cp "$DATA_DIR/env.sh" "$SIM_ENV"
    if [[ "$RENDER" == osmesa ]]; then
      printf 'export MUJOCO_GL=osmesa\nexport PYOPENGL_PLATFORM=osmesa\nexport LD_LIBRARY_PATH=%s\n' "$ROOT/mesa/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}" >> "$SIM_ENV"
    fi
    "$SIM_PY" -m pip freeze > logs/sim.freeze ;;
  *) echo "bash setup.sh sources|python|mesa|sim|llm|sam"; exit 2 ;;
esac
