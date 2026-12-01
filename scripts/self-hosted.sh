#!/usr/bin/env bash
set -euo pipefail

repo=setup-rust/test-setup-rust
pool="rust-$(date +%s)-$$"
image=ghcr.io/actions/actions-runner@sha256:6d0b2d80d80f143f77dcb676e50920100bbb547e39e883454d57f45ab8c31300
work=$(mktemp -d)
runner_ids=()
cleanup() {
  for id in "${runner_ids[@]}"; do
    gh api --method DELETE "repos/$repo/actions/runners/$id" >/dev/null 2>&1 || true
  done
  for cpu in amd64 arm64; do
    docker rm -f "$pool-$cpu" >/dev/null 2>&1 || true
    docker image rm "$pool:$cpu" >/dev/null 2>&1 || true
  done
  rm -rf "$work"
}
trap cleanup EXIT
umask 077
cat > "$work/Dockerfile" <<'DOCKER'
ARG BASE=ghcr.io/actions/actions-runner:2.338.2
FROM ${BASE}
USER root
RUN rm -f /usr/bin/gpgv
USER runner
DOCKER
for cpu in amd64 arm64; do
  docker build --platform "linux/$cpu" --build-arg BASE="$image" -t "$pool:$cpu" "$work"
done

for cpu in amd64 arm64; do
  arch=X64
  if [[ "$cpu" == arm64 ]]; then arch=ARM64; fi
  gh api --method POST "repos/$repo/actions/runners/generate-jitconfig" \
    -f name="$pool-$cpu" -F runner_group_id=1 \
    -f 'labels[]=self-hosted' -f 'labels[]=linux' -f "labels[]=$arch" -f "labels[]=$pool" > "$work/$cpu.json"
  runner_ids+=("$(jq -r .runner.id "$work/$cpu.json")")
  jq -er .encoded_jit_config "$work/$cpu.json" | docker run --platform "linux/$cpu" -i \
    --name "$pool-$cpu" --cap-drop ALL --security-opt no-new-privileges "$pool:$cpu" \
    timeout 30m bash -c 'read -r config && exec ./run.sh --jitconfig "$config"' > "$work/$cpu.log" 2>&1 &
done
run=$(gh workflow run self-hosted.yml --repo "$repo" --ref main -f "pool=$pool")
echo "$run"
echo "Waiting for runner containers in pool $pool"
wait
for cpu in amd64 arm64; do
  tail -8 "$work/$cpu.log"
done
gh run watch "${run##*/}" --repo "$repo" --interval 40 --exit-status
