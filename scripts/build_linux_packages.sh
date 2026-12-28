#!/usr/bin/env bash
# Build the Linux tarball, .deb, .rpm, AppImage and SHA256SUMS with one command.
# Runs packaging/linux/build_in_ubuntu.sh inside an Ubuntu 22.04 container.
# Usage: scripts/build_linux_packages.sh [output-dir]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${1:-$ROOT/dist/linux}"
mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"

RESOURCE_ARGS=()
if [ -z "${CI:-}" ] && [ -z "${GITHUB_ACTIONS:-}" ]; then
  RESOURCE_ARGS=(--cpus=4 --memory=8g)
fi

docker run --rm \
  "${RESOURCE_ARGS[@]}" \
  -e CI="${CI:-}" \
  -e GITHUB_ACTIONS="${GITHUB_ACTIONS:-}" \
  -v "$ROOT":/src:ro \
  -v "$OUT_DIR":/out \
  ubuntu:22.04 bash /src/packaging/linux/build_in_ubuntu.sh
