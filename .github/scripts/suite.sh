#!/usr/bin/env bash
# suite.sh <name> <folder> <suite>: runs "ci.sh <suite>" of a module and keeps its result for the test report.
# ci.sh may write, for the report:
#   JUnit XML files in $TEST_REPORTS: the tests are counted and listed;
#   its own report, one HTML file with everything inside, in $HTML_REPORT: it replaces the one of report.py.
set -euo pipefail

export TEST_REPORTS="$RUNNER_TEMP/tests/$1/$3" HTML_REPORT="$RUNNER_TEMP/tests/$1/report.html"
mkdir -p "$TEST_REPORTS"
echo failure > "$TEST_REPORTS/result"
cd "$2"
bash ci.sh "$3" 2>&1 | tee "$TEST_REPORTS/output.log"
echo success > "$TEST_REPORTS/result"
