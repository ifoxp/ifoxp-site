#!/usr/bin/env bash
# Runs the art pipeline's output checks (node:test, no dependencies).
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/w -w /w node:22-alpine node --test "art/tests/*.test.mjs"
