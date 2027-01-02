#!/usr/bin/env bash
# The checks of this module, the same here and in the pipeline: bash api/ci.sh unit
set -euo pipefail
cd "$(dirname "$0")"

# Least part of the lines the unit tests must cover, in %. "unit" fails below it. 0: no limit
COVERAGE_MIN=80

# Installs in .venv what requirements.lock says, and nothing else.
# After a change of the dependencies in pyproject.toml, write the lock again, from this folder:
#   .venv/bin/uv pip compile --generate-hashes --group dev pyproject.toml -o requirements.lock
# Add --upgrade to also move the other dependencies to their latest version.
setup() {
  # Also replaces a .venv left incomplete, or whose Python is gone
  .venv/bin/python -m pip --version > /dev/null 2>&1 || python3.13 -m venv --clear .venv
  # uv checks the hashes of all the rest: pip first checks its own, from its entry in the lock
  .venv/bin/python -m pip install --quiet --disable-pip-version-check --require-hashes \
    -r <(sed -n '/^uv==/,/^ *#/p' requirements.lock)
  .venv/bin/uv pip install --quiet --python .venv/bin/python --exact --require-hashes \
    -r pyproject.toml --group dev -c requirements.lock
}

# Every tool runs, even after a failure of another one, so that the report is complete
lint() {
  local reports="${TEST_REPORTS:-build/reports/lint}" status=0
  mkdir -p "$reports"
  rm -f "$reports"/{ruff-check,ruff-format,mypy}.xml

  # Ruff writes either for a person or for the report: it runs twice
  .venv/bin/ruff check || status=1
  .venv/bin/ruff check --quiet --output-format junit --output-file "$reports/ruff-check.xml" || status=1

  .venv/bin/ruff format --diff || status=1
  .venv/bin/ruff format --check --quiet --output-format junit > "$reports/ruff-format.xml" || status=1
  .venv/bin/mypy --junit-xml "$reports/mypy.xml" . || status=1
  return "$status"
}

unit() {
  local reports="${TEST_REPORTS:-build/reports/unit}"
  mkdir -p "$reports"
  rm -f "$reports/pytest.xml"
  .venv/bin/pytest tests/unit --junit-xml "$reports/pytest.xml" \
    --cov=app --cov-report=term-missing --cov-fail-under="$COVERAGE_MIN"
}

integration() {
  local reports="${TEST_REPORTS:-build/reports/integration}"
  mkdir -p "$reports"
  rm -f "$reports/pytest.xml"
  .venv/bin/pytest tests/integration --junit-xml "$reports/pytest.xml"
}

case "${1:-}" in
  lint) setup; lint ;;
  unit) setup; unit ;;
  integration) setup; integration ;;
  *) echo "unknown: ${1:-}"; exit 2 ;;
esac
