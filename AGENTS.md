# Instructions for agents

OrchestrationLab is a public collection of research, method and tools for running an approved implementation plan with AI coding agents.

**If the user asks how to run a plan,** read [docs/method/choosing.md](docs/method/choosing.md) and follow it. The rest of this file is for work on the repository itself.

## Where things live

| Content | Place |
|---|---|
| List of all documents, by reader | `docs/README.md` |
| Goal, scope and limits of the project | `docs/vision.md` |
| Basic ideas, explained for new readers | `docs/concepts.md` |
| One invented run, from plan to debrief | `docs/example.md` |
| Evidence, one question per note | `docs/research/` |
| The method, one topic per page | `docs/method/` |
| Commands, limits and versions of one harness | `docs/harnesses/` |
| Decisions that are hard to reverse | `docs/decisions/` |
| Files to copy into a project | `templates/` |
| Specifications of the tools and skills built here | `docs/specs/` |
| The package `plan-run`: skill, context alarm, compaction defence and scripts | `skills/plan-run/` |
| Trial cases of the skill, and the script that runs them | `trials/` |
| Scripts, and their tests. How to use them is on the harness page | `tools/`, `tests/` |
| Limits of the scripts, and how to report a security problem | `SECURITY.md` |
| Terms | `GLOSSARY.md` |
| Next steps | `docs/roadmap.md` |
| Releases of the package. How to make one is in `CONTRIBUTING.md` | `CHANGELOG.md` |
| Plans and run files of work in progress. The folders exist only during the work | `docs/plans/`, `docs/runs/` |

Each fact has one home. Link to it instead of copying it.

The only exception is `skills/plan-run/`, which must work alone. Everything in it is a generated copy, except `SKILL.md`, `hooks/` and `.claude-plugin/`. Never edit a copy. After a change in `docs/method/`, `docs/harnesses/`, `templates/` or a copied script, run `python tools/build_skill.py`.

## Rules for content

- Write in English, level B2: short sentences, common words, exact terms. Use the terms of `GLOSSARY.md`, and add a term there before you use a new one.
- Describe the present state. Edit a sentence that is wrong; do not add a revision note. Git keeps the history.
- Keep product details out of `docs/method/`. They belong in `docs/harnesses/`.
- Use descriptive names for ways of working, never letters or numbers.
- Never include details of private projects, people, companies or local paths.

## Rules for evidence

- A claim in `docs/method/` that is not common knowledge links to a research note. If there is no evidence, say that it is a judgement.
- A research note follows [the rules for notes](CONTRIBUTING.md#research-notes).
- Do not reach a page that refuses automated access by another route. List it as unread.
- If two documents disagree, report it to the user. Do not choose silently.

## Before you finish

Run both commands. They need Python 3.9 or later and no packages. The scripts must work on Windows, Linux and macOS: CI tests all three.

```shell
python tools/check_docs.py
python -m unittest discover tests
```

Commit and push only when the user asks.
