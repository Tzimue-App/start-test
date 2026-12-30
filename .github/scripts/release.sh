#!/usr/bin/env bash
# release.sh prepare | publish | back-merge | note: the steps of release.yml that touch Git.
set -euo pipefail

branch="$GITHUB_REF_NAME"
remote="${REMOTE:-https://x-access-token:${GH_TOKEN:-}@github.com/$GITHUB_REPOSITORY.git}"
git config user.name "release-pipeline"
git config user.email "release-pipeline@users.noreply.github.com"

nothing() { echo "::notice::Nothing to release: $1"; exit 0; }

# Writes the version and commits it, here only. Prints no tag if there is nothing to release.
prepare() {
  local current stage start result
  current=$(python3 -c 'import json; print(json.load(open("versions.json", encoding="utf-8"))["version"])' | tr -d '\r')
  case "$branch" in
    dev) stage=alpha ;;
    test) stage=beta; [[ "$current" == *-alpha ]] || nothing "$current is not an alpha" ;;
    main) stage=stable ;; # from a beta, or from a stable version for a hotfix
    *) echo "::error::no release on $branch"; exit 1 ;;
  esac
  start=$(git rev-parse HEAD)
  result=$(python3 bump_version.py release "$stage" | tr -d '\r')
  [[ "$result" == v* ]] || nothing "$result"
  if git rev-parse --quiet --verify "refs/tags/$result" > /dev/null; then
    echo "::error::$result already exists"; exit 1
  fi
  git commit --quiet --all --message "chore(release): $result"
  { echo "tag=$result"; echo "version=${result#v}"; echo "start=$start"; } >> "$GITHUB_OUTPUT"
  echo "$current becomes $result"
}

publish() {
  local now
  now=$(git ls-remote "$remote" "refs/heads/$branch" | cut -f1)
  if [ "$now" != "$START" ]; then
    echo "::error::$branch moved during this release, nothing was published. The run of the last merge releases it all; if there is none, run this one again."
    exit 1
  fi
  bash .github/scripts/images.sh push
  git tag --annotate "$TAG" --message "$TAG"
  # Both or none
  git push --atomic "$remote" "HEAD:refs/heads/$branch" "refs/tags/$TAG"
}

# Merges the version into another branch. A conflict is left to a person, in a pull request.
back_merge() {
  local target="$1" released script folder attempt message
  released=$(git rev-parse HEAD)
  script="$PWD/bump_version.py"
  for attempt in 1 2 3; do
    folder="$(mktemp -d)/$target"
    git fetch --quiet "$remote" "refs/heads/$target"
    git worktree add --quiet --detach "$folder" FETCH_HEAD
    # Bash ignores "set -e" inside a condition: each command says what its failure means
    if (
      cd "$folder" || exit 1
      git merge --no-ff --no-commit "$released" || true
      git rev-parse --quiet --verify MERGE_HEAD > /dev/null || { echo "$target already has $TAG"; exit 0; }
      python3 "$script" merge "$released" || exit 1
      git add CHANGELOG.md versions.json || exit 1
      [ -z "$(git diff --name-only --diff-filter=U)" ] || exit 3
      message="chore(release): back-merge $TAG into $target"
      # A hotfix replaced a beta that was waiting: this message lets release.yml start, for a new beta
      if [ "$target" = test ] && grep -q '"version": *"[^"]*-alpha"' versions.json; then
        message="fix: carry the hotfix $TAG into test"
      fi
      git commit --quiet --message "$message" || exit 1
      git push "$remote" "HEAD:refs/heads/$target" || exit 4
    ); then
      return 0
    else
      case $? in
        3) git push "$remote" "$released:refs/heads/backmerge/$TAG-into-$target"
           gh pr create --repo "$GITHUB_REPOSITORY" --base "$target" --head "backmerge/$TAG-into-$target" \
             --title "chore: back-merge $TAG into $target" \
             --body "The automatic back-merge of $TAG conflicts. Merge \`$target\` into this branch, solve the conflicts, run \`python3 bump_version.py merge MERGE_HEAD\` before the commit, then merge this pull request."
           return 0 ;;
        4) echo "$target moved, attempt $attempt" ;;
        *) return 1 ;;
      esac
    fi
  done
  echo "::error::$TAG is published, but could not be carried back into $target"
  return 1
}

# The release of this tag on GitHub, with its section of the changelog. An alpha or a beta is a pre-release
note() {
  local kind=--latest
  [[ "$TAG" != *-* ]] || kind=--prerelease
  awk -v title="## [$TAG]" 'index($0, title) == 1 { on = 1; next } on && (/^## \[/ || /^---$/) { exit } on' \
    CHANGELOG.md > "$RUNNER_TEMP/note.md"
  gh release create "$TAG" --repo "$GITHUB_REPOSITORY" --verify-tag --title "$TAG" "$kind" --notes-file "$RUNNER_TEMP/note.md"
}

case "${1:-}" in
  prepare) prepare ;;
  publish) publish ;;
  back-merge)
    if [ "$branch" = main ]; then back_merge test; fi
    back_merge dev ;;
  note) note ;;
  *) echo "usage: release.sh prepare|publish|back-merge|note"; exit 2 ;;
esac
