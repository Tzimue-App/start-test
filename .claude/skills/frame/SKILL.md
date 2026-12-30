---
name: frame
description: After /grill-with-docs, cut the idea into issue drafts and new ideas, write part 2 of the idea file and record everything. Run by a person only.
argument-hint: "[number or file of the idea]"
disable-model-invocation: true
---

# Frame an idea: $ARGUMENTS

Close the framing of one idea, using the interview that `/grill-with-docs` held in this conversation. Do not interview again: cut, write and record. The idea files are in `../method/ideas/`, the issue drafts in `../method/issues/`.

Always ask the person with the `AskUserQuestion` tool, never as plain text: at most four questions per call, two to four answers each, the one you suggest first with "(Recommended)" in its label. The person can always type another answer.

## Before starting

- A number or a name is given: take the file of `../method/ideas/` that matches it. Nothing is given, or nothing matches: list the files whose status is `to-frame` and ask which one.
- The status must be `to-frame`. If not, say so and stop.
- This conversation must hold a `/grill-with-docs` interview about this idea. If not, say: run `/grill-with-docs ../method/ideas/<file>` first, then `/frame` in the same session. Stop there.
- If the field *Return reason* is filled, this is a return from specification: read it, and read the drafts whose `idea` is this one: those of `../method/issues/` are revised by this framing; those of `../method/archive/issues/` are published or dropped: read them, never change them.
- Read the issue templates of `.github/ISSUE_TEMPLATE/` (every `.yml` but `config.yml`, `milestone.yml` and `hotfix.yml`), and the size limit of a pull request and the contract files in `CLAUDE.md`. If the templates or the size limit are missing, stop as told in *When something goes wrong*.

## Steps

1. **Cut.** From the idea and the interview, list the pieces of work. Size each one by the lines its pull request would change, generated code and tests excluded, against the limit of `CLAUDE.md`. Sort each piece:
   - it fits one pull request and the interview settled it: an **issue draft**;
   - it is too large, or it still needs its own interview: a **new idea to frame**;
   - it has no link with the subject of the idea: an **unrelated idea**.

   Show the list: for each piece, a short title, its kind, its template and its estimated size. Then ask one question with four answers: go with this cut, change the cut, `on-hold`, `dropped`. Recommend none. On a change, redo the list and ask again. On `on-hold` or `dropped`, ask the reason, write it in *Decision reason*, and go to step 5.

2. **Write the issue drafts.** Number them in the order they should be built: first the smallest vertical slice, a path that works end to end, then the drafts that widen it; a draft that changes an interface goes before the drafts that use it. One file per draft: `../method/issues/<idea id>-<n>-<slug>.md`, `<n>` counting from 1 within the idea, after the drafts it already has in `../method/issues/` and `../method/archive/issues/`. The file starts with:

   ```yaml
   ---
   idea: "<idea id>"
   template: <template file name, without .yml>
   title: "<title, following the title of the template>"
   status: to-specify # to-specify | published | on-hold | dropped
   depends_on: [] # drafts that must be published first, by file name without .md
   issue: "" # set by specification
   milestone: "" # set by planning
   hold_reason: "" # set by specification
   resume_reason: "" # filled by a person only, to resume a draft on hold
   drop_reason: "" # set by specification
   ---
   ```

   In `depends_on`, list the drafts this one cannot be built without: drafts of this session, or drafts of other ideas, published or not. Leave it empty when there is none.

   Then, for each field of the template, in its order, a heading `### <label>` and its content. A `markdown` block of the template that starts with a heading, such as the Definition of Done, is copied as it is; the other `markdown` blocks are left out. Fill a field only with what the idea and the interview establish, in English; write `_To be specified._` under the others. Invent nothing. Write the body as if it were public: no private path, no link to the private repository, no personal data.

3. **Write the new ideas.** One file per idea, from `../method/ideas/_template.md`, with the next free number of `../method/ideas/` and `../method/archive/`. Fill part 1 with what is known, in English.
   - a new idea to frame: status `to-frame`, `source` set to this idea's id;
   - an unrelated idea: status `draft`, `source` left empty.

4. **Write part 2** of this idea, in English, following the comments of its fields. List in *Drafts and ideas created* every draft and every idea written in steps 2 and 3. Leave *Return reason* as it is: specification clears it. Do not touch part 1.

5. **Record**, with one command per call, adding only the files written or changed in this session, by name:
   - `git -C ../method add <files>`: the drafts, the new ideas, and `GLOSSARY.md` and `docs/adr/` if the interview changed them. On `on-hold` or `dropped` there are no drafts or ideas, but the glossary and decision records the interview changed are still recorded: they stay valid for the project.
   - `git -C ../method commit -m "idea(<id>): drafts" -- <files>`
   - set the status of this idea last: `framed`, or the `on-hold` or `dropped` of step 1
   - `git -C ../method add ideas/<file>`
   - `git -C ../method commit -m "idea(<id>): <status>" -- ideas/<file>`
   - only if the status is `dropped`: `git -C ../method mv ideas/<file> archive/<file>`, then `git -C ../method commit -m "idea(<id>): archive" -- ideas/<file> archive/<file>`
   - `git -C ../method push`

   Skip the first two commands when nothing was written in steps 2 and 3.

After that, stop: list the files written and tell the person to frame each new idea in a new session. No specification, no issue on GitHub, no code.

## When something goes wrong

This covers anything these steps do not foresee: `../method` cannot be reached, a template or the size limit is missing, a command fails or is refused, the push is rejected. Do not repair it, retry it or work around it on your own, and never force a push. Stop and tell the person, in a few lines:

- what went wrong, with the exact error message;
- what is done and what is not: files written, committed, pushed;
- the ways to go on, as the answers of the question below. One of them is always to stop here and keep the files as they are.

Ask what to do with `AskUserQuestion`, and do nothing until they answer.
