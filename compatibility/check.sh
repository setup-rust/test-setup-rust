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

set --
if [[ -n ${PIN:-} ]]; then set -- "+$PIN"; fi
info=$(rustc "$@" -vV | tr -d '\r')
grep -Fx "release: $EXPECTED" <<<"$info"
grep -Fx "host: $host" <<<"$info"

dir=$(mktemp -d)
cd "$dir"
cargo "$@" init --name smoke --bin --vcs none .
echo 'fn main() { println!("ready"); }' > src/main.rs
[[ "$(cargo "$@" run --offline --quiet | tr -d '\r')" == ready ]]
rustc "$@" src/main.rs -o smoke.exe
[[ "$(./smoke.exe | tr -d '\r')" == ready ]]
