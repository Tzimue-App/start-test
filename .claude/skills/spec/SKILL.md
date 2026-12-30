---
name: spec
description: Specify one issue draft written by /frame, complete and correct it from the code and a short interview, then publish it as a GitHub issue and record everything. Also updates a published issue that planning sent back because it was incomplete. Run by a person only.
argument-hint: "[file or number of the draft]"
disable-model-invocation: true
---

# Specify an issue draft: $ARGUMENTS

Turn one issue draft into a complete GitHub issue. The drafts are in `../method/issues/`, the published and dropped ones in `../method/archive/issues/`, the ideas in `../method/ideas/`. One draft per session.

Always ask the person with the `AskUserQuestion` tool, never as plain text: at most four questions per call, two to four answers each, the one you suggest first with "(Recommended)" in its label. The person can always type another answer. The only exception is the interview of step 2, which follows the format of `grilling`.

## Before starting

- Read `CLAUDE.md`: the size limit of a pull request and the contract files. If the size limit is missing, stop as told in *When something goes wrong*.
- A file or a number is given: take the draft of `../method/issues/` that matches it. If none matches there, but one of `../method/archive/issues/` does with the status `published`, follow *Update a published issue* below. Nothing is given, or nothing matches: list the drafts whose status is `to-specify` or `on-hold`, and ask which one. Recommend the next one to build:
  1. every draft of its `depends_on` is published;
  2. among those, the lowest number within its idea: framing numbered the vertical slice first;
  3. a draft that changes a contract file before the drafts that use that interface.
- The status must be `to-specify` or `on-hold`. If not, say so and stop.
- `on-hold`: if `resume_reason` is empty, stop: say that a person must fill `resume_reason` in the front matter of the draft, with why the work resumes now and what changed. Never fill it yourself. If it is filled, read it with `hold_reason`, and say in two lines how the work resumes: what the hold was waiting for, what changed, what that changes in the draft.
- The idea of the draft (`idea`) must have the status `framed`. If it is `to-frame`, the idea is being framed again: say so and stop.
- Each draft of `depends_on` must be in `../method/archive/issues/` with an `issue` number. If one is not, name it, say that it must be specified first, and stop.
- Read the issue template named by `template` in `.github/ISSUE_TEMPLATE/`. If it is missing, stop as told in *When something goes wrong*.

## Steps

1. **Read.** The draft, its idea (both parts), `../method/GLOSSARY.md`, the decision records of `../method/docs/adr/`, the drafts of `depends_on`, and the code of this repository that the draft will touch. Find the facts yourself, in the code and the files; never ask the person for a fact you can read.

2. **Interview, only on what is missing.** List the gaps: the fields still `_To be specified._`, the doubts the code raised, what in the draft the code contradicts. Do not ask again what the idea and the draft settle. If nothing is missing, say so and go to step 3. Otherwise, invoke the `grilling` skill on that list only. When a term or a decision changes, invoke `domain-modeling`: it writes in `../method`, as `rules/repositories.md` says.

3. **Complete and correct the draft.** Keep the front matter and the headings. Fill every field of the template, in English, with what the files, the code and the interview establish; correct what they contradict. No field stays `_To be specified._`.
   - *Acceptance criteria*: each one can be checked, failures included.
   - *Test plan*: what is tested, and where the tests plug in.
   - *Proposed solution*: a short description, then a **development plan**: a numbered list of steps, each small enough for one commit, each built test first (TDD): the test that fails, then the code that makes it pass. If the draft changes one of the contract files of `CLAUDE.md`, the first steps change the contract, and say what changes in it.
   - *Area*: tick the areas the change touches, as checkboxes (`- [x] <area>` and `- [ ] <area>`).
   - *Open questions*: `None.`. What is still open is settled now, not left for implementation, which writes this field later.
   - *Related*: one line `Depends on #<number>` for each draft of `depends_on`.
   - Write the body as if it were public: no private path, no link to the private repository, no personal data, nothing of the front matter.

4. **Check the size.** Estimate the lines the pull request will change, generated code and tests excluded, against the limit of `CLAUDE.md`.

5. **Decide.** First show, as a short list of its own: the title, the labels (those of the template, plus `area: <name>` for each ticked area), and **Blocked by**: `#<number>` of each draft of `depends_on`, or "none". Then show the whole body of the issue as it will be published. Ask one question with four answers: publish, change, `on-hold`, `dropped`. Say in the question that "back to framing" can be typed. Recommend none, unless the size is over the limit: then the answers are back to framing (recommended), change, `on-hold`, `dropped`.
   - **Change**: ask what to change, go back to step 3, then ask again.
   - **`on-hold`**: ask the reason. Write it in `hold_reason`, empty `resume_reason`, set the status to `on-hold`. Go to step 7.
   - **`dropped`**: ask the reason. Write it in `drop_reason`, set the status to `dropped`. In part 2 of the idea, in *Drafts and ideas created*, mark the line of this draft `dropped`. Go to step 7.
   - **Back to framing**: ask the reason. Write it in *Return reason* of the idea, and set the idea to `to-frame`. The draft keeps `to-specify` and what step 3 wrote. Go to step 7.
   - **Publish**: go to step 6.

6. **Publish**, with one command per call:
   - `git -C ../method add <files>`: the draft, and `GLOSSARY.md` and `docs/adr/` if they changed; then `git -C ../method commit -m "issue(<draft>): specified" -- <files>`. The draft is saved before anything becomes public.
   - `gh label list --limit 200 --json name`: every label of step 5 must exist. If one is missing, stop as told in *When something goes wrong*: labels are created when the project is set up.
   - `gh issue create --title "<title>" --label "<labels, comma separated>" --blocked-by <numbers, comma separated> --body-file <file>`, the body being exactly the one shown in step 5, in a temporary file outside this repository and `../method` (or `--body-file -` with the body on standard input). Leave out `--blocked-by` when `depends_on` is empty. The command prints the address of the issue: its last number is the issue number.
   - In the draft: `issue` set to that number, status `published`, `hold_reason` and `resume_reason` kept as they are. In part 2 of the idea, in *Drafts and ideas created*, add `#<number>` to the line of this draft. Empty *Return reason* if it is filled.

7. **Record**, with one command per call, adding only the files written or changed in this session, by name:
   - `git -C ../method add <files>`: the draft, the idea if it changed, and `GLOSSARY.md` and `docs/adr/` if they changed since the last commit
   - `git -C ../method commit -m "<message>" -- <files>`, with the message:
     - `issue(<draft>): published #<number>`, `issue(<draft>): on-hold` or `issue(<draft>): dropped`;
     - `idea(<idea id>): to-frame` when the draft goes back to framing.
   - only if the status is `published` or `dropped`: `git -C ../method mv issues/<file> archive/issues/<file>`, then `git -C ../method commit -m "issue(<draft>): archive" -- issues/<file> archive/issues/<file>`
   - `git -C ../method push`

After that, stop: give the address of the issue if there is one, and the drafts now ready to specify. No milestone, no branch, no code.

## Update a published issue

Planning sends an issue back here when it is incomplete. The draft is in `../method/archive/issues/`, with the status `published` and its `issue` number. Everything above applies, with these differences:

- **Before starting**: the draft must have an empty `milestone`, and `gh issue view <issue> --json state,milestone,body` must show the issue open, with no milestone. If not, say so and stop: once planned, an issue is changed by a person on GitHub. Ignore the checks on `on-hold`, the idea and `depends_on`.
- **Step 1**: read the issue on GitHub as well. If its body differs from the draft, someone changed it there: show the difference and start from the issue.
- **Step 5**: show what changes compared with the published issue, then the whole new body. The answers are update (recommended), change, and stop without changing anything.
- **Step 6**, instead of creating the issue, with one command per call:
  - `git -C ../method add <files>` then `git -C ../method commit -m "issue(<draft>): updated #<number>" -- <files>`: the draft, and `GLOSSARY.md` and `docs/adr/` if they changed;
  - `gh label list --limit 200 --json name`, as above;
  - `gh issue edit <number> --body-file <file> --add-label "<labels, comma separated>"`, the body exactly as shown in step 5, in a temporary file outside both repositories (or `--body-file -`).
- **Step 7**: only `git -C ../method push`. The draft stays in `archive/issues/` with the status `published`.

After that, stop: say that the issue is ready for `/milestone`.

## When something goes wrong

This covers anything these steps do not foresee: `../method` cannot be reached, a template, the size limit or a label is missing, a command fails or is refused, the push is rejected, the issue was created but could not be recorded. Do not repair it, retry it or work around it on your own, never force a push, and never create an issue twice. Stop and tell the person, in a few lines:

- what went wrong, with the exact error message;
- what is done and what is not: draft written, committed, issue created (with its address), pushed;
- the ways to go on, as the answers of the question below. One of them is always to stop here and keep the files as they are.

Ask what to do with `AskUserQuestion`, and do nothing until they answer.
