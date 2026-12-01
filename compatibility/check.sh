#!/usr/bin/env bash
set -euo pipefail

case "$RUNNER_ARCH" in
  X64) arch=x86_64 ;;
  ARM64) arch=aarch64 ;;
  *) exit 1 ;;
esac
case "$RUNNER_OS" in
  Linux) host=$arch-unknown-linux-gnu ;;
  macOS) host=$arch-apple-darwin ;;
  Windows) host=$arch-pc-windows-msvc ;;
  *) exit 1 ;;
esac

flags=()
if [[ -n ${PIN:-} ]]; then flags+=("+$PIN"); fi
info=$(rustc "${flags[@]}" -vV | tr -d '\r')
grep -Fx "release: $EXPECTED" <<<"$info"
grep -Fx "host: $host" <<<"$info"

dir=$(mktemp -d)
cd "$dir"
cargo "${flags[@]}" init --name smoke --bin --vcs none .
echo 'fn main() { println!("ready"); }' > src/main.rs
[[ "$(cargo "${flags[@]}" run --offline --quiet | tr -d '\r')" == ready ]]
rustc "${flags[@]}" src/main.rs -o smoke.exe
[[ "$(./smoke.exe | tr -d '\r')" == ready ]]
