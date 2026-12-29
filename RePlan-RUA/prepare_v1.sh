#!/usr/bin/env bash
# Prepare a fresh child directory only. Does not launch inference.
set -euo pipefail
bundle=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Pass the existing phase-one root}" && pwd)
test -f "$root/env.sh"
ref="$root/pilot64/patch/policies.py"
if [[ ! -e "$ref" ]]; then
    mkdir -p "$(dirname "$ref")"
    cp -n "$bundle/v1/policies.py" "$ref"
    echo "New installation: using bundled frozen policy as reference." >&2
fi
cmp "$bundle/v1/policies.py" "$ref"
work=$(mktemp -d "$root/goal40.XXXXXXXX")
cp "$bundle"/v1/{*.py,*.sha256,*.sh,protocol.json,design.css} "$work/"
chmod +x "$work/sim.sh"
printf '%s\n' "$work"
