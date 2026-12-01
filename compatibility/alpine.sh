#!/bin/sh
set -eu
if command -v cc; then exit 1; fi
if command -v rustup; then exit 1; fi
test "$(id -u)" -ne 0
cd "$(mktemp -d)"
export GITHUB_ENV="$PWD/env" GITHUB_PATH="$PWD/path" GITHUB_OUTPUT="$PWD/out"
export RUNNER_ENVIRONMENT=self-hosted
setup() {
  : > "$GITHUB_ENV"
  : > "$GITHUB_PATH"
  : > "$GITHUB_OUTPUT"
  env "INPUT_RUST-VERSION=$1" "INPUT_TOOLS=${2:-}" INPUT_CACHE=false node /action/dist/index.cjs
  while IFS='=' read -r key value; do export "$key=$value"; done < "$GITHUB_ENV"
  while IFS= read -r dir; do PATH="$dir:$PATH"; done < "$GITHUB_PATH"
  sed -n 's/^source=//p' "$GITHUB_OUTPUT" > source
}
setup ''
stable=$(sed -n 's/^rust-version=//p' "$GITHUB_OUTPUT")
source=$(cat source)
test "$(rustc -vV | sed -n 's/^host: //p')" = aarch64-unknown-linux-musl
echo 'fn main() { println!("ready"); }' > smoke.rs
rustc smoke.rs -o smoke && test "$(./smoke)" = ready
setup 1.85.1 cargo-hack
pin=$(cat source)
cargo +1.85.1 init --name smoke --bin --vcs none crate
(cd crate && cargo +1.85.1 run --offline && cargo hack --version)
setup 1.85.1
test "$(cat source)" = preinstalled
printf 'RESULT\taarch64-unknown-linux-musl\tnone\t%s\t%s\t%s\tpreinstalled\talpine-%s\n' "$stable" "$source" "$pin" "$(cat /etc/alpine-release)"
