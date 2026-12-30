#!/usr/bin/env bash
# The checks of this module, the same here and in the pipeline: bash api/ci.sh unit
set -euo pipefail
cd "$(dirname "$0")"

# Least part of the lines the unit tests must cover, in %. "unit" fails below it. 0: no limit
COVERAGE_MIN=80

case "${1:-}" in
  lint) echo "no lint yet" ;;
  unit) echo "no unit test yet" ;;
  integration) echo "no integration test yet" ;;
  *) echo "unknown: ${1:-}"; exit 2 ;;
esac
