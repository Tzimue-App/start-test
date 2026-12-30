---
name: milestone
description: Plan the published issues that have no milestone yet. Add them to a planned milestone or create new ones, each with its milestone file issue, its branch and its draft pull request, then record the milestone in the drafts and the ideas. Run by a person only.
disable-model-invocation: true
---

# Plan the waiting issues

Put every open issue that has no milestone into one. The published drafts are in `../method/archive/issues/`, the ideas in `../method/ideas/`.

Always ask the person with the `AskUserQuestion` tool, never as plain text: at most four questions per call, two to four answers each, the one you suggest first with "(Recommended)" in its label. The person can always type another answer.

## Words used here

- **Milestone file**: the issue labelled `question` that belongs to a milestone. Its body holds the goal, the scope and the plan of the milestone as a Mermaid diagram in steps. Its section *Open questions* lists those that implementation raises. There is one per milestone, and its title is the title of the milestone.
- **Status** of a milestone: the label of its milestone file.
  - `milestone: planned`: not started. Issues may be added to it, never removed.
  - `milestone: in-progress`: being built. Never touch it: no issue added, no edit of its file.
  - `milestone: done`: merged, waiting for its version. Never touch it.

  `/milestone` sets `milestone: planned` only. A person changes the label by hand after that.
- **Title** of a milestone: `M<major>.<minor> – <goal>`, for example `M3.0 – Notes can be tagged`. A new subject takes the next major with `.0`. A milestone that carries on the subject of the one before, but is different enough to be kept apart, takes the same major and the next minor: `M3.1`. The version of the product comes from the changelog after the merge, never from this number.
- **Waiting issue**: an open issue with no milestone, that is neither a milestone file, nor a hotfix, nor a pull request.

## Before starting

- Read `CLAUDE.md`: the default branch. If it is missing, stop as told in *When something goes wrong*.
- Read the template `.github/ISSUE_TEMPLATE/milestone.yml`. If it is missing, stop the same way.
- `git status --porcelain` must print nothing: the branch of a new milestone is created from a clean working tree. If not, say so and stop.

## Steps

1. **Read GitHub**, with one command per call:
   - `gh issue list --label question --state all --limit 200 --json number,title,state,labels,milestone,body`: the milestone files, so the milestones, their status and their numbers. A milestone file with no status label, or with two, is a problem: stop as told in *When something goes wrong*.
   - `gh issue list --state open --search "no:milestone -label:question -label:hotfix" --limit 200 --json number,title,labels,body,blockedBy`: the waiting issues.
   - `gh issue view <number> --json number,title,milestone,state` for each issue named in a `blockedBy` that is not a waiting issue: where it is.

   If there is no waiting issue, say so and stop.

2. **Find the draft of each waiting issue**: the file of `../method/archive/issues/` whose `issue` is its number. An issue with no draft was opened by hand on GitHub: plan it like the others, and say so in the summary.

3. **Check that each waiting issue is ready.** Compare its body with its template in `.github/ISSUE_TEMPLATE/`, the one named by `template` in its draft, or the one its labels match. An issue is ready when:
   - no field is empty or still `_To be specified._`, and every required field of the template is filled;
   - the acceptance criteria can be checked;
   - *Proposed solution* has a numbered development plan;
   - it has its `type: …` label, and one `area: <name>` label per ticked area.

   An issue that is not ready is not planned. Note its gaps for the summary. An issue blocked by an issue that is not ready waits too.

4. **Group**, by these rules, in this order:
   1. An issue goes in the same milestone as each issue it is blocked by. The links stay within one milestone. Issues linked together, directly or not, go together.
   2. Its blocker is closed, or in a milestone `done`: no constraint.
   3. Its blocker is in a milestone `planned`: the issue goes in that milestone.
   4. Its blocker is in a milestone `in-progress`: the issue goes in a later milestone, `planned` or new. The "blocked by" link stays: the order of the numbers takes its place, and a person deals with it by hand if needed. This is the only case where a link crosses two milestones.
   5. Its blockers are in two different milestones `planned`: no rule fits. Ask the person where the issue goes.
   6. The other issues go in the milestone `planned` whose goal they serve, or in a new milestone. A milestone is bounded by its goal only, not by a number of issues. A milestone of one issue is fine.

   Never move an issue that already has a milestone, and never plan anything into a milestone `in-progress` or `done`. Several milestones may be `planned` at once.

5. **Order each milestone in steps**, like a Gantt chart: issues of the same step can be built in parallel.
   - Step 1: the issues of the milestone blocked by no issue of the milestone.
   - Step n: the issues whose last blocker within the milestone is in step n − 1.
   - Within a step: an issue that changes a contract file of `CLAUDE.md` first, then by issue number.

   Draw it as a Mermaid `flowchart LR`: one `subgraph` per step, named `Step <n>`, holding its issues; one node per issue, labelled `#<number> <title>` (a `"` in a title becomes `#quot;`); one arrow from each blocker to the issue it blocks, inside the milestone only. Nothing else goes in the diagram. For example, `#5` blocked by nothing, `#3` blocked by `#1` and `#2`, `#4` blocked by `#3`:

   ````markdown
   ```mermaid
   flowchart LR
     subgraph S1 [Step 1]
       I1["#1 feat(storage): a note can carry tags"]
       I2["#2 feat(storage): a note can carry a colour"]
       I5["#5 fix(cli): list crashes on an empty notes file"]
     end
     subgraph S2 [Step 2]
       I3["#3 feat(cli): add a note with tags and a colour"]
     end
     subgraph S3 [Step 3]
       I4["#4 feat(cli): list the notes of one tag"]
     end
     I1 --> I3
     I2 --> I3
     I3 --> I4
   ```
   ````

6. **Validate, one milestone at a time**, in the order of their numbers. For each one, show:
   - its title, and whether it is new or `planned` already;
   - for a new milestone: its goal in one sentence, what is in scope, what is out of scope;
   - its issues step by step, with the ones added now marked, and its whole Mermaid diagram;
   - a short summary: the issues chosen for this milestone, and the issues still to plan after it, each with the milestone it is meant for, or the reason it waits (gaps, a blocker not ready).

   Ask one question: validate (recommended), or change. Say that "stop here" can be typed.
   - **Change**: ask what to change, apply it within the rules of step 4, show it again and ask again.
   - **Stop here**: go to step 8 with the milestones already written.
   - **Validate**: write it on GitHub (step 7), then go on with the next milestone.

7. **Write the milestone on GitHub**, with one command per call. Each body is written in a temporary file outside this repository and `../method` (or given on standard input with `--body-file -`), in English, with nothing of `../method` in it.

   For a **new** milestone:
   1. `gh api repos/{owner}/{repo}/milestones -f title="<title>" -f description="<goal>"`. Keep its `number`.
   2. The branch `milestone/m<major>.<minor>-<slug>` (for example `milestone/m3.0-notes-can-be-tagged`), from the default branch, with one empty commit since GitHub opens no pull request without a commit:
      - `git fetch origin <default branch>`
      - `git switch -c <branch> origin/<default branch>`
      - `git commit --allow-empty -m "chore: open milestone <title>"`
      - `git push -u origin <branch>`
      - `git switch -`
   3. The milestone file: `gh issue create --title "<title>" --label "question,milestone: planned" --milestone "<title>" --body-file <file>`. The body follows `milestone.yml`: one `### <label>` heading per field, in its order: the goal, in scope, out of scope, and the plan, which is the Mermaid diagram of step 5. *Open questions* is `None.`. The command prints its address.
   4. `gh api -X PATCH repos/{owner}/{repo}/milestones/<number> -f description="<goal> Plan and questions: <address of the milestone file>"`.
   5. `gh pr create --draft --base <default branch> --head <branch> --title "<title>" --body-file <file>`, with the goal and the line `Plan and questions: #<number of the milestone file>`.
   6. `gh issue edit <numbers, space separated> --milestone "<title>"`: the issues of the milestone.

   For a milestone **already `planned`**:
   1. `gh issue edit <numbers, space separated> --milestone "<title>"`: the issues added.
   2. `gh issue edit <number of the milestone file> --body-file <file>`: the same body, with the plan replaced by the new Mermaid diagram. Change nothing else.

   Then, in `../method`, for each issue of this milestone that has a draft: `milestone` set to the title in the draft, and the title added at the end of the line of this draft in *Drafts and ideas created* of its idea, after `#<number>`. Commit, with one command per call, adding only these files, by name:
   - `git -C ../method add <files>`
   - `git -C ../method commit -m "milestone(M<major>.<minor>): <#numbers, space separated>" -- <files>`

8. **Finish**: `git -C ../method push`. Then sum up:
   - each milestone written, with the address of its milestone file, and of its pull request for a new one;
   - each issue still waiting, with its reason. An issue with gaps goes back to specification: if it has a draft, the person runs `/spec <draft>`, which updates the issue; if not, the person completes it on GitHub. Then `/milestone` again.

   Once the steps are done to the end, every ready issue has a milestone. No code, no branch other than those of the new milestones.

## When something goes wrong

This covers anything these steps do not foresee: `../method` cannot be reached, the default branch or the template is missing, a milestone file has no status or two, a label is missing, a command fails or is refused, the push is rejected, a milestone was created but not all of it. Do not repair it, retry it or work around it on your own, never force a push, and never create a milestone, a milestone file, a branch or a pull request twice. Stop and tell the person, in a few lines:

- what went wrong, with the exact error message;
- what is done and what is not, milestone by milestone: milestone, branch, milestone file, description, pull request, issues linked, drafts and ideas recorded, pushed, with the address of each thing created;
- the ways to go on, as the answers of the question below. One of them is always to stop here and keep everything as it is.

Ask what to do with `AskUserQuestion`, and do nothing until they answer.
