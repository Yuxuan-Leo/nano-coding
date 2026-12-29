#!/usr/bin/env bash
# Create a clean V2 working directory and preserve any existing V1 reference.
set -euo pipefail
bundle=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Pass a phase-one environment root}" && pwd)
test -f "$root/env.sh"
if [[ ! -e "$root/g40" ]]; then
    mkdir "$root/g40"
    cp "$bundle/v1/gate.py" "$bundle/v1/policies.py" "$root/g40/"
    echo "Initialized the V1 comparison files from the bundle." >&2
fi
for f in policies.py gate.py;do
    cmp "$bundle/v1/$f" "$root/g40/$f"
    cmp "$bundle/v2/$f" "$root/g40/$f"
done
work=$(mktemp -d "$root/rua-v2.XXXXXXXX")
cp "$bundle"/v2/{*.py,*.sha256,*.sh,*.json} "$work/"
chmod +x "$work/sim.sh"
printf '%s\n' "$work"
