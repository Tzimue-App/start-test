#!/usr/bin/env bash
# The checks of this module, the same here and in the pipeline: bash e2e/ci.sh unit
set -euo pipefail
cd "$(dirname "$0")"

case "${1:-}" in
  lint) echo "no lint yet" ;;
  unit) echo "no unit test yet" ;;
  integration) echo "no integration test yet" ;;
  e2e) echo "no end-to-end test yet"; exit 1 ;;
  *) echo "unknown: ${1:-}"; exit 2 ;;
esac
