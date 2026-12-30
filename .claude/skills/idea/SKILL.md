---
name: idea
description: Turn an idea file into a clear idea note, ready for a decision. Run by a person only.
argument-hint: "[number or file of the idea]"
disable-model-invocation: true
---

# Complete an idea: $ARGUMENTS

Complete part "1. Idea" of one idea file. The idea files are in `../method/ideas/`.

- A number or a name is given: take the file of `../method/ideas/` that matches it.
- Nothing is given, or nothing matches: list the files whose status is `draft` or `more`, then those that are `on-hold` with their reason, and ask which one.
- Never edit `_template.md`.

Always ask the person with the `AskUserQuestion` tool, never as plain text, so that they answer from a list:

- one round = one call, with at most four questions;
- to pick an idea file, offer at most four files as answers; if there are more, show the full list in the text above and let the person type the number;
- each question has two to four answers; put the one you suggest first and add "(Recommended)" to its label. The person can always type another answer.

The file is the form. In part 1, each `##` heading is a field, and the comment under it says what is expected and whether it is required. Rely on the file only: its fields may change.

1. Read part 1. Check the other files of `../method/ideas/` and `../method/archive/`: if one covers the same idea or has the same number, say so and ask how to continue.
2. Find the required fields that are empty or vague. Leave out a field that is required only for a status not chosen yet. Ask about the others in one round of at most four questions. If nothing is missing, ask nothing, unless the status in the file is `more`: then start with another round (step 5).
3. Write the answers into the fields, in English. Keep the meaning and add no solution. Put what is still unknown in the field for open questions, if the file has one. Set the id from the file name, and the creation date if it is not set. Leave the other parts as they are.
4. Show the note, then ask for the status as one question with four answers: `to-frame`, `on-hold`, `dropped`, and `more` for another round of questions. Recommend none of them. Never choose it yourself. Ask for the reason if a field requires it.
5. On `more`, ask another round of at most four new questions: what is still vague, contradictory or open in the note, never how to solve it. If nothing useful is left to ask, say so. Then go back to step 3. There is no limit to the number of rounds. `more` is never recorded: the idea always ends with one of the other three.
6. Save the status, then record this idea only, with one command per call:
   - `git -C ../method add ideas/<file>`
   - `git -C ../method commit -m "idea(<id>): <status>" -- ideas/<file>`
   - only if the status is `dropped`: `git -C ../method mv ideas/<file> archive/<file>`, then `git -C ../method commit -m "idea(<id>): archive" -- ideas/<file> archive/<file>`
   - `git -C ../method push`

After that, stop: no research, estimate, splitting, ticket or code.

## When something goes wrong

This covers anything these steps do not foresee: `../method` cannot be reached, the file has no part 1, a command fails or is refused, the push is rejected. Do not repair it, retry it or work around it on your own, and never force a push. Stop and tell the person, in a few lines:

- what went wrong, with the exact error message;
- what is done and what is not: answers written in the file, committed, pushed;
- the ways to go on, as the answers of the question below. One of them is always to stop here and keep the file as it is.

Ask what to do with `AskUserQuestion`, and do nothing until they answer.
