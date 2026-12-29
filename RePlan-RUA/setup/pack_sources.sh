#!/usr/bin/env bash
# Run on a machine with GitHub access. Does not include checkpoints or simulator assets.
set -euo pipefail
source "$(dirname "$0")/env.sh"
mkdir -p sources
tmpdir=$(mktemp -d "$ROOT/cache/source.XXXXXXXX")
fetch_tree_rua() {
    git init -q "$tmpdir/$1"
    git -C "$tmpdir/$1" fetch --depth=1 "https://github.com/$2.git" "$3"
    test "$(git -C "$tmpdir/$1" rev-parse FETCH_HEAD)" = "$3"
}
fetch_tree_rua Fast-RUA roboterax/Fast-RUA "$FR_VERSION"
git -C "$tmpdir/Fast-RUA" archive FETCH_HEAD LICENSE NOTICE README.md harness serving examples/eval | gzip -5 >sources/fast-src.tar.gz
fetch_tree_rua sam3 facebookresearch/sam3 "$SAM_VERSION"
git -C "$tmpdir/sam3" archive FETCH_HEAD LICENSE MANIFEST.in README.md pyproject.toml sam3 | gzip -5 >sources/sam-src.tar.gz
for spec in "RLinf-LIBERO RLinf/LIBERO a8323074d93a09e32bd898630a70531b1f51bc77 libero/libero/assets" "LIBERO-PRO RLinf/LIBERO-PRO d1e11fb181b8544487d27742c0caa3a4d46452ad liberopro/liberopro/assets"; do
    read -r name repo ver assets <<<"$spec"
    fetch_tree_rua "$name" "$repo" "$ver"
    git -C "$tmpdir/$name" archive --prefix="$name/" FETCH_HEAD -- . ":(exclude)$assets" ':(exclude)images' ':(exclude)notebooks' | gzip -5 >"sources/$name-src.tar.gz"
done
(cd sources && shasum -a 256 *.tar.gz >SHA256SUMS)
echo "Send sources/ to the server. Git cache retained in $tmpdir"
