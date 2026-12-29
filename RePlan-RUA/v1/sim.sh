#!/usr/bin/env bash
set -eu
exec "$SIM_PY" "$(dirname "$0")/observe.py" "$@"
