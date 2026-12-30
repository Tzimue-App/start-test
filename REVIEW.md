# Review instructions

For reviews only. The rules of the project are in `CLAUDE.md`.

## Severity

- **Important**: a wrong result, a crash, lost data, a security weakness, or a behaviour without a test that proves it.
- **Nit**: a real bug with little effect, or a broken rule of `CLAUDE.md`.

A broken rule of `CLAUDE.md` also breaks this file: always report it, as a Nit, and quote the rule. The size limit of a pull request applies to one issue, never to a whole milestone.

Always report a minor bug too. Every finding, whatever its severity, gives the file, the line, and a concrete situation where it goes wrong.

## Always check

- Each behaviour added or fixed has a test that would fail without the change.
- No test was removed, skipped or weakened, unless the change is meant to alter that behaviour.
- `COVERAGE_MIN` was not lowered in the `ci.sh` of a module, unless the issue asks for it.

A change without behaviour, such as documentation or configuration, needs no test.

## Data that is wrong on purpose

Test data that is wrong on purpose says so, next to the error: `Intentionally wrong: <what and why>`. If the format has no comments, as in JSON, the test that loads it says it.

- Marked: the error is normal, do not report it. Check instead that it is the error described, and that a test expects the code to handle it.
- Not marked, and it looks like a mistake: report a Nit, asking to mark it or to correct it.

## Do not report

- Style, naming, or refactoring that fixes no bug.
- What the check commands of `CLAUDE.md` already enforce, such as formatting, lint or types.
- Generated files, lock files and copied third-party code: **/requirements.lock. Report instead a change made by hand in a generated file.
- Work planned for later. A range that starts at `HEAD` is one step of the plan in `.review/issue.md`: what a later step of that plan builds is not missing. In any other range, everything must be there.
