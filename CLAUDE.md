# start-test

start-test

## Environment

The work is done in a Debian 13 virtual machine. Use Bash commands and Linux paths only.

## Branches

Work is integrated in `dev`. Each milestone has its branch, `milestone/m<major>.<minor>-<slug>`, created from it. What only a person changes goes through `config/<slug>`. A hotfix, `hotfix/<issue>-<slug>`, starts from `main` and goes back to it.

This file, `REVIEW.md` and `.claude/` are changed by a person only. If one of them must change, say what and why.

## Pull requests

One issue, one pull request. A pull request changes at most 400 lines, generated code and tests excluded.

## Interfaces

Contract files: api/openapi.yaml. A change to an interface starts with its contract file, then the code on both sides.

## Commands

From the root of the repository, for each module:

- `bash api/ci.sh lint`, `bash api/ci.sh unit`, `bash api/ci.sh integration`
- `bash e2e/ci.sh lint`, `bash e2e/ci.sh unit`, `bash e2e/ci.sh integration`

`unit` fails when the unit tests cover less than `COVERAGE_MIN` % of the lines, set at the top of the `ci.sh` of each module. Never lower it to make a check pass.
