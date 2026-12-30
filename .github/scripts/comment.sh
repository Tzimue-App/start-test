#!/usr/bin/env bash
# comment.sh <file>: puts the test report in the pull request $PR. A new run replaces it: there is only one.
set -euo pipefail

comments="repos/$GITHUB_REPOSITORY/issues/$PR/comments"
id=$(gh api --paginate "$comments" \
  --jq '.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("<!-- test-report -->"))) | .id' | head -n 1)
if [ -n "$id" ]; then
  gh api --method PATCH "repos/$GITHUB_REPOSITORY/issues/comments/$id" --field "body=@$1" --silent
else
  gh api --method POST "$comments" --field "body=@$1" --silent
fi
