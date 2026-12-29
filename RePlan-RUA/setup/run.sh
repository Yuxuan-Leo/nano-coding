#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
if [[ ${1:-} == report ]]; then exec "$PY" phase1.py report; fi
if [[ ${1:-} == tests ]]; then
    USE_REAL_KERNEL=1 "$PY" test_replan.py -v
    "$PY" test_phase1.py -v
    exit
fi
if [[ ${1:-} == sim || ${1:-} == all ]]; then
   (set +u; source "$SIM_ENV"; unset HEXA_EGL_DEVICE; "$SIM_PY" simcheck.py) | tee logs/simcheck.log
   if [[ $1 == sim ]]; then exit; fi
fi
case "${1:-}" in
 smoke|base|aa|ab|all)
    export RUN_ID=${RUN_ID:-object50}
    if [[ ${REUSE_SERVICES:-0} == 1 ]]; then
      "$PY" check_api.py
      exec "$PY" -u phase1.py "$1"
    fi
    exec bash services.sh with "$PY" -u phase1.py "$1" ;;
 *) echo 'bash run.sh tests|sim|smoke|base|aa|ab|all|report'; exit 2 ;;
esac
