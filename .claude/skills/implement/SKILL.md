---
name: implement
description: Build one issue in its own worktree, step by step from its development plan, test first, with a bug review after each step. Commits locally, pushes nothing, and goes on where it stopped. Run by a person only.
argument-hint: <issue number>
disable-model-invocation: true
---

# Implement issue #$ARGUMENTS

You are the arbiter: the `implementer` agent writes the code, `/code-review` looks for bugs, you decide, commit and report. Read `.claude/shared/review-loop.md` first: it sets the review loop, the decisions, the questions, the reports and how to stop. Everything said there applies here.

The state is in Git, in `.review/` and on GitHub, never in your memory. Running this command again always goes on from there.

## Before starting

- No number given: ask which issue, and stop.
- `git rev-parse --show-toplevel` and `git branch --show-current` say where you are:
  - in the main folder, `app`: follow *Prepare*;
  - in a worktree whose branch is `<type>/$ARGUMENTS-<slug>` or `hotfix/$ARGUMENTS-<slug>`: follow *Build*;
  - anywhere else: say where you are and where to open Claude, and stop.
- `gh issue view $ARGUMENTS --json number,title,body,state,labels,milestone,blockedBy`. Stop, with the reason, if:
  - the issue is closed, or is a milestone file (label `question`);
  - it is already built: `gh pr list --state merged --limit 200 --json number,headRefName` has a branch `<type>/$ARGUMENTS-<slug>` or `hotfix/$ARGUMENTS-<slug>`. A change, or a late answer to a question, is a new idea: `/idea`;
  - it has no milestone: `/milestone` comes first. Except with the label `hotfix`: follow *Hotfix* too;
  - it has the label `question: critical`, or a critical question without an answer: see *Going on after a critical question* in the shared file;
  - *Proposed solution* has no numbered development plan, or there is no acceptance criterion: a person completes the issue on GitHub.
- `gh issue list --label question --milestone "<title of the milestone>" --state open --json number,labels,body`: the milestone file. Its label must be `milestone: in-progress`. If it is `milestone: planned`, say that a person starts the milestone by changing that label, and stop.

## Hotfix

An issue with the label `hotfix` repairs the version on `main`. Everything here applies, with these differences:

- It has no milestone: skip the milestone file and the blockers. Wherever a milestone branch is named, read `main`. In a question, only the issue is written to.
- Before the worktree, read the issue as a judge. It is an idea and not a hotfix if there is a workaround, if nothing of *Why it is critical* is true, if it adds something new, or if the plan cannot hold in the size limit of `CLAUDE.md`. *Reproduce the bug* and *Test the solution* must be precise enough to be followed without a question. If not, say what is wrong and stop: a person completes the issue, or closes it and runs `/idea`.
- The branch is `hotfix/$ARGUMENTS-<slug>`, from `origin/main`: `git worktree add --no-track -b <branch> ../app-$ARGUMENTS origin/main`. Its commits have the type `fix`.
- The first test reproduces the bug: it fails, for the reason the issue gives. If the bug cannot be reproduced, that is a critical question.
- If the work grows over the size limit, stop: it is a critical question, with the smallest repair as one of the options.

## Prepare (in `app`)

1. **Blockers.** The issue can start when each issue that blocks it is built:
   - in the same milestone: it is closed, or its pull request is merged into the milestone branch: `gh pr list --state merged --base <milestone branch> --limit 200 --json number,headRefName` has a branch `<type>/<blocker>-<slug>`;
   - in another milestone, or in none: it is closed, and the milestone branch contains the default branch of `CLAUDE.md` (`git merge-base --is-ancestor origin/<default branch> origin/<milestone branch>`).

   If not, name what is missing and stop.
2. **Branch.** `git fetch origin`. The milestone branch is `milestone/m<major>.<minor>-<slug>`, from the number in the title of the milestone: `git ls-remote --heads origin "milestone/m<major>.<minor>-*"`. The branch of the issue is `<type>/$ARGUMENTS-<slug>`: the type is the one at the start of the title of the issue (`feat(cli): …` gives `feat`), the slug is three to five words of it.
3. **Worktree.** If `git worktree list` already shows one for this issue, skip this. If a branch of this issue exists without a worktree, here or on `origin`, say so and stop. Otherwise: `git worktree add --no-track -b <branch> ../app-$ARGUMENTS origin/<milestone branch>`.
4. **Hand over.** Stop here, and tell the person: open a terminal in `../app-$ARGUMENTS`, run `claude`, trust the folder, and type `/implement $ARGUMENTS`. Say which issues of the same step of the milestone can be built at the same time, each in its own worktree.

## Build (in the worktree)

1. **Work out the state.**
   - `git check-ignore .review/x` must print the path. If not, stop: `.review/` is missing from `.gitignore`.
   - Write the title and the body of the issue in `.review/issue.md`.
   - The steps are the numbered list of the development plan, N in all. `git log --format=%s origin/<milestone branch>..HEAD` shows the steps done: each has one commit that ends with `(#$ARGUMENTS, step <k>/<N>)`.
   - `git status --porcelain` not empty: the next step was cut short. Its changes are kept: `implementer` is told to read them and finish.
   - If the plan changed since the first step, or the commits do not match it, stop and ask.
   - A minor question has an answer waiting (see *Answers to minor questions* in the shared file): do step 2 first. The changes not committed may then be those of the answer, cut short, and not those of the next step: read them to know.
   - All the steps done, nothing left to commit and no answer waiting: go to *End*.
   - No step done and no change: run the check commands of `CLAUDE.md` once, before any code. If they fail, stop: the starting point is broken, or something must be installed.

   Say in one line where the work starts.

2. **Apply the waiting answers**, if there are any and at least one step is done. A step cut short is finished first. `implementer` gets `.review/issue.md`, the answers and the steps done with their commits. Then run the review loop as in a step, post its report `.review/answers-<questions>.json` (for example `answers-Q1-Q2.json`), titled `Answers: <questions>`, and commit: `git add -A`, then `git commit -m "<type>(<area>): apply the answer to <questions> (#$ARGUMENTS, answers)"`. Nothing to change in the code: no review, no report, no commit. Then tick the questions.

   No step done yet: the steps below build the answers directly. Give them to `implementer`, and tick each question once the step it concerns is committed.

3. **For each step left, in order**, without asking between two steps:
   1. **Build.** Call `implementer` with: the step and its number, `.review/issue.md`, the steps done with their commits, and the answers of the person that concern it. If it answers `BLOCKED`, on a question or on checks it cannot make pass: write the critical question, post the report, stop.
   2. **Review.** Run the review loop. Its review is the `code-review` skill with the arguments `medium --include-pre-existing HEAD..<snapshot>`, without `--comment` and without `--fix`: only this step is reviewed.
   3. **Check.** Read the changes yourself against the step: it is built, its test came first, nothing else changed. Something missing goes back to `implementer` as an important finding of the loop.
   4. **Report.** Write the minor questions in the two bodies. Post the report `.review/step-<k>.json`, titled `Step <k>/<N>: <what the step does>`.
   5. **Commit.** `git add -A`, then `git commit -m "<type>(<area>): <what the step does> (#$ARGUMENTS, step <k>/<N>)"`. One commit per step. Nothing is pushed.

   Say in one line what was built and what the review found, then go on with the next step.

## End

Do not push and open no pull request. Sum up: the steps and their commits, the findings by decision, the open questions, the new ideas. Then say that `/review-issue $ARGUMENTS` comes next, in this worktree, best in a new session: its review then starts with a fresh eye.
