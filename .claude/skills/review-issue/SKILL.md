---
name: review-issue
description: Review a whole issue built by /implement, for bugs and against its acceptance criteria, have the findings fixed, then push it and open its pull request into the milestone branch, or into main for a hotfix. Run by a person only.
argument-hint: <issue number>
disable-model-invocation: true
---

# Review issue #$ARGUMENTS

You are the arbiter: `/code-review` and the `acceptance-reviewer` agent review, the `implementer` agent fixes, you decide, commit, report and push. Read `.claude/shared/review-loop.md` first: it sets the review loop, the decisions, the questions, the reports and how to stop. Everything said there applies here.

## Before starting

- The current branch must be `<type>/$ARGUMENTS-<slug>`, or `hotfix/$ARGUMENTS-<slug>` for a hotfix (follow *Hotfix* too), in the worktree of the issue. If not, say where to open Claude, and stop.
- `gh issue view $ARGUMENTS --json number,title,body,state,labels,milestone`: open, in a milestone, without the label `question: critical` and without a critical question left unanswered. If not, stop as the shared file says. Write its title and body in `.review/issue.md`.
- `gh issue list --label question --milestone "<title of the milestone>" --state open --json number,labels,body`: the milestone file, with the label `milestone: in-progress`.
- `git fetch origin`. The milestone branch is the one of `git ls-remote --heads origin "milestone/m<major>.<minor>-*"`, from the number in the title of the milestone.
- Every step of the development plan has its commit, `(#$ARGUMENTS, step <k>/<N>)`, in `git log --format=%s origin/<milestone branch>..HEAD`. If one is missing, `/implement $ARGUMENTS` comes first: stop.
- `git status --porcelain` not empty: these are fixes of a review that was cut short. Keep them: they are part of what is reviewed.

## Hotfix

An issue with the label `hotfix` goes straight into `main`. Everything here applies, with these differences:

- It has no milestone: skip the milestone file. Wherever a milestone branch is named, read `main`. In a question, only the issue is written to.
- **Size**: `git diff --shortstat origin/main...HEAD`, generated code and tests left out, must be under the limit of `CLAUDE.md`. Over it, stop: it is a critical question.
- **Changelog**, after step 4, since no milestone review will write it. In the `[Unreleased]` section of `CHANGELOG.md`: one line in *Bug Fixes*, for whoever uses the project, ending with `(#$ARGUMENTS)`, and `3` for each module changed. Never write a version. `python3 bump_version.py check --base origin/main --hotfix` must pass once it is committed: `git add CHANGELOG.md`, `git commit -m "docs(changelog): hotfix #$ARGUMENTS"`.
- **Pull request**: `--base main`. Its body also has the steps of *Test the solution*, how to start this branch (`IMAGE_PREFIX=hotfix IMAGE_TAG=$ARGUMENTS bash .github/scripts/images.sh build`, then the same two variables before `docker compose up --no-build --wait`), and last the line `- [ ] Validated by hand: v<X.Y.Z+1>`: the version of `versions.json` with its last number raised by one. Never tick it: the person does, once they have tried the fix.
- **Hand over**: the person tries the fix by hand in this worktree, ticks the box and merges. The pipeline then makes the version and carries it back to `test` and `dev`. The person closes the issue: GitHub does not.

## Steps

1. **Bring the branch up to date.** If `origin/<milestone branch>` has commits that `HEAD` does not have: with a clean working tree, `git merge --no-edit origin/<milestone branch>`. On a conflict, `git merge --abort` and stop: the person decides how to solve it. With changes not committed, do it after step 3 instead.

2. **Apply and check.** If a minor question has an answer waiting (see *Answers to minor questions* in the shared file), `implementer` applies it now: the review below then covers it, and step 4 commits it. Then run the check commands of `CLAUDE.md`. What fails is the first thing `implementer` fixes.

3. **Review the whole issue.** Run the review loop. Each of its reviews is both of these, on the range `origin/<milestone branch>...<snapshot>`. Write the diff first, then start both in the same message, in the background:
   - the `code-review` skill with the arguments `high --include-pre-existing origin/<milestone branch>...<snapshot>`, without `--comment` and without `--fix`;
   - the `acceptance-reviewer` agent, given `.review/issue.md`, the review number, the findings already rejected, and the diff in `.review/issue.diff` (`git diff <range> > .review/issue.diff`).

   Decide nothing and change no file before both have reported. If one fails, stop: a review with half of its results is no review. A defect reported by both is one finding.

   A criterion that is not met or not tested is an important finding: `implementer` builds what is missing, test first. A criterion that is not verified is not a finding: it goes in the pull request, for the person to check.

   The reports of the steps are on the issue (`gh issue view $ARGUMENTS --json comments`): what was rejected there is not raised again, unless the whole issue shows it was wrong.

4. **Commit the fixes**, if there are any: `git add -A`, then `git commit -m "fix(<area>): apply the review of the issue (#$ARGUMENTS, review)"`. If the milestone branch was merged after the review, run the checks again. Then tick the questions whose answer was applied.

5. **Report.** Write the minor questions in the two bodies. Post the report `.review/issue-review.json`, titled `Whole issue`, with the result of the checks and each criterion not verified in `notes`. If a critical question is open, stop here: nothing is pushed.

6. **Push and open the pull request**, with one command per call. Skip what already exists.
   - `git push -u origin <branch>`
   - `gh pr create --draft --base <milestone branch> --head <branch> --title "<title of the issue>" --body-file .review/pr.md`. In English, and public: what was done and why, how to check it, the criteria not verified as `- [ ] <criterion>: <check to do>`, the minor questions with the default taken or the answer applied, the size if it is over the limit of `CLAUDE.md`, and the line `Implements #$ARGUMENTS`. Not `Closes`: GitHub closes an issue only from the default branch, and the pull request of the milestone does it.
   - The pull request already exists and an answer changed since: take its body as it is on GitHub now, correct that question in it and nothing else, then `gh pr edit <number> --body-file .review/pr.md`.
   - `gh issue edit $ARGUMENTS --body-file .review/issue-body.md`: the body as it is on GitHub now, with the criteria that are met ticked. Change nothing else.
   - `gh pr ready <number>`

7. **Hand over.** Give the address of the pull request, what the reviews found by decision, the open questions, the new ideas, and what the person must check by hand. Then say what is left to them:
   - review and merge the pull request into the milestone branch. Never merge it yourself;
   - if they want a change: ask for it here, in the worktree, then run `/review-issue $ARGUMENTS` again;
   - once it is merged, from `app`: `git worktree remove ../app-$ARGUMENTS`, then the next issues, or `/review-milestone` if it was the last one.

If the person asks for a change here, it follows the same way: `implementer` makes it, test first, and it is reviewed and committed by a new run of this command. A change that the issue does not cover is a new idea.
