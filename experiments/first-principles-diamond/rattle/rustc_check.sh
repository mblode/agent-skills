#!/usr/bin/env bash
# Rattle's toolchain needs a 32 GiB machine to bootstrap. Until then, check the
# Rust-dialect source with rustc: strip the dialect attribute and build.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
build="${1:-$here/build}"
mkdir -p "$build/src"
cp "$here"/src/*.rs "$build/src/"
sed -i '/^#!\[dialect(Rust)\]/d' "$build/src/main.rs"
rustc -O -C target-cpu=native --edition 2024 -o "$build/diamond" "$build/src/main.rs"
echo "$build/diamond"
