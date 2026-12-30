---
name: review-milestone
description: Review a finished milestone as a whole, for bugs and for security, before it goes into the default branch. Turns what must be fixed into issues of the milestone, or writes the changelog and makes its pull request ready. Run by a person only.
argument-hint: "[number of the milestone, for example M3.0]"
disable-model-invocation: true
---

# Review milestone $ARGUMENTS

You are the arbiter: `/code-review` and `/security-review` review, you decide and report. Nothing is fixed here: what must be fixed becomes an issue of the milestone. Read `.claude/shared/review-loop.md` first: its decisions, questions, new ideas, reports and way to stop apply here. Its rounds do not: one run of this command is one review, and three reviews should be enough: see step 3.

## Before starting

- You are in the main folder, `app`, and `git status --porcelain` prints nothing. If not, say so and stop.
- `gh issue list --label question --state open --json number,title,labels,milestone,body`: the milestone files. Take the one that matches `$ARGUMENTS`. Nothing given: the one `milestone: in-progress`; if there are several, ask which one. Its label must be `milestone: in-progress`.
- No critical question is open, on the milestone file or on an issue of the milestone. If one is, name it and stop.
- `gh issue list --milestone "<title>" --state all --limit 200 --json number,title,state,labels`: every issue except the milestone file is built. It is either closed, or has a merged pull request: `gh pr list --state merged --base <milestone branch> --limit 200 --json number,headRefName` has a branch `<type>/<issue>-<slug>`. If some are not, list them and stop.
- `gh pr list --state open --head <milestone branch> --json number,isDraft,body,mergeable`: the pull request of the milestone into the default branch of `CLAUDE.md`.
- `CHANGELOG.md`, `versions.json` and `bump_version.py` are at the root. If not, stop: the project is not set up.
- `git rev-parse --abbrev-ref origin/HEAD` must print `origin/<default branch>`: `/security-review` compares with it. If not, stop and give the command: `git remote set-head origin <default branch>`.

## Steps

1. **Get the milestone.** `git fetch origin`, `git switch <milestone branch>`, `git pull --ff-only`. If `git merge-base --is-ancestor origin/<default branch> HEAD` fails, the default branch moved on: stop, and say that a person must first merge it into the milestone branch. Run the check commands of `CLAUDE.md`: a failure is an important finding. So is each failure of the pipeline of this pull request that `/acceptance` sorted in `.review/run-<run>.md`, unless it is an environment failure or an issue already covers it.

2. **Review.** Read the earlier reports `Milestone review <k>` on the milestone file (`gh issue view <number> --json comments`): this is review k + 1, and what was rejected is not raised again. Then start both in the same message, in the background:
   - the `code-review` skill with the arguments `high --include-pre-existing origin/<default branch>...HEAD`, without `--comment` and without `--fix`;
   - a `general-purpose` agent, whose whole task is: call the `security-review` skill, follow it to the end, change nothing, and return its report as it is. Do not call that skill yourself: it would run in this conversation, and the two reviews would follow each other. It reports only high and medium findings: both are `important`.

   Decide nothing, change no file and do not switch branch before both have reported. If one fails, stop: a review with half of its results is no review. A defect reported by both is one finding.

   When you read them, look above all at what no review of a single issue could see: two issues that contradict each other, an interface used in two ways, the same thing built twice.

3. **Decide on each finding**, as the shared file says, after reading the code. `fixed` does not exist here: what must be fixed is a `new-issue`. From the third review on, an important finding is a `critical-question` instead, unless the answer of the person asks for the issue. It goes on the milestone file: write it there only, with the label `question: critical`.

4. **Write the new issues.** Group the findings that have the same cause. For each issue, follow `.github/ISSUE_TEMPLATE/bug_report.yml`, one `### <label>` heading per field, complete as `/spec` would make it: criteria that can be checked, and in *Proposed solution* a numbered development plan, one commit per step, test first. *Open questions* is `None.`. Show its title, its labels and its whole body, and ask with `AskUserQuestion`: publish (recommended), change, or do not fix. "Do not fix" needs a reason, which becomes the decision of the finding. For each one to publish, with one command per call:
   - `gh issue create --title "fix(<area>): <what is fixed>" --label "type: bug,area: <area>" --milestone "<title>" --body-file <file>`, the file being in `.review/`;
   - its draft, in `../method/archive/issues/m<major>.<minor>-<issue number>-<slug>.md`: the same body, under the front matter that `/frame` writes, with `idea: ""`, `template: bug_report`, `status: published`, `issue: "<number>"` and `milestone: "<title>"`. Then `git -C ../method add <file>`, `git -C ../method commit -m "issue(<draft>): published #<number>" -- <file>`, `git -C ../method push`.

   Then add these issues to the Mermaid diagram of the milestone file, in one new step after the last one, with an arrow only between two issues that block each other. Change nothing else in the body: `gh issue edit <number> --body-file <file>`.

5. **Report** on the milestone file: `.review/milestone-<k>.json`, titled `Milestone review <k>`, with `issue` set to its number and `reviews` to 1. The reason of a `new-issue` gives its number. The result is `clean` only if there is no new issue and no critical question.

6. **Write the changelog**, only if the review is clean. On the milestone branch, in the `[Unreleased]` section of `CHANGELOG.md`:
   - **Notes**: one line per issue built, in the section that fits, ending with `(#<issue>)`: what changes for whoever uses or runs the project, in one or two sentences. No file name or internal detail that they would not need. Take it from the issue and the body of its pull request, and check it in the code. Public, in English.
   - **Bumps**: for each module changed, `1` if it breaks its users, `2` if it adds something, `3` otherwise. A line already higher from an earlier milestone keeps its value: `1` is above `2`, `2` above `3`.
   - Leave the notes already there. Never write a version: `bump_version.py` does.

   `python3 bump_version.py check --base origin/<default branch>` must pass. Show the notes, and each bump with its reason, and ask with `AskUserQuestion`: commit (recommended) or change. Then `git add CHANGELOG.md`, `git commit -m "docs(changelog): <title of the milestone>"`, `git push`. If the notes of this milestone are already there, only complete them.

7. **Finish.**
   - **Not clean**: say what is left: each new issue with `/implement <number>`, or the critical question, then `/review-milestone` again.
   - **Clean**: add to the body of the pull request one line `Closes #<number>` for each issue of the milestone that is still open, except the milestone file (`gh pr edit <number> --body-file <file>`), then `gh pr ready <number>`. Give its address. A person reviews it, merges it, and sets the label `milestone: done` on the milestone file. Never merge it, and never change that label.

   In both cases, `git switch -` to go back to the branch you came from.

If you stop before the end, go back to that branch too, and say so.
