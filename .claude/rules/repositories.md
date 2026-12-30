# Public and private repositories

- This repository is public. The private one is next to it, in `../method`.
- These files are private. Read and write them in `../method`, never here:
  - the ideas: `../method/ideas/` and `../method/archive/`
  - the issue drafts: `../method/issues/` and `../method/archive/issues/`
  - the glossary: `../method/GLOSSARY.md`
  - the decision records (ADR): `../method/docs/adr/`
- When a skill says to use `GLOSSARY.md` or `docs/adr/` at the root of the repository, use the paths above instead.
- Nothing of `../method` may be copied into an issue, a commit, a pull request or a file of this repository, except the body of an issue draft when it is published. Its front matter never leaves `../method`.
- Write the body of each issue draft as if it were public already: no private path, no link to the private repository, no personal data.
- Never name or link the private repository in an issue, a commit or a pull request.
- `.review/` holds working files of the reviews. Git ignores it: never commit it.
- Everything written in either repository is in English.
