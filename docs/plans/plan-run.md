# Plan: build the skill `plan-run`

**Status:** waiting for approval. **Specification:** [docs/specs/plan-run.md](../specs/plan-run.md). This file is deleted when the work is finished.

**Goal:** a skill that works from a copy of its folder alone and passes the trial cases of the specification.

**Start condition:** the [first real job](../roadmap.md#next-steps) is finished, and its problems are corrected in the method, the templates and the specification.

**Not included:** new functions of the scripts, pages for other harnesses, comparison of run shapes on real work.

## Units

| Unit | Depends on | Files | Check |
|---|---|---|---|
| 1. Builder | none | `tools/build_skill.py`, `tests/test_build_skill.py` | `python -m unittest tests.test_build_skill` |
| 2. Skill text | 1 | `skills/plan-run/**`, `tests/test_skill.py`, `AGENTS.md`, `.github/workflows/check.yml` | `python tools/build_skill.py --check`, all tests, `python tools/check_docs.py` |
| 3. Trial kit | 2 | `trials/plan-run/run.py`, `trials/plan-run/cases/**`, `trials/plan-run/README.md`, `tests/test_trials.py` | `python -m unittest tests.test_trials` |
| 4. Trials and corrections | 3 | `trials/plan-run/results.md`; if a case fails, also `docs/method/`, `templates/`, `SKILL.md` and `skills/plan-run/references/**` | Every case passes, with the repetitions of [the specification](../specs/plan-run.md#tests) after a failure; `python tools/build_skill.py --check`, all tests, `python tools/check_docs.py` |
| 5. Publish | 4 | `README.md`, `docs/roadmap.md`, `docs/specs/plan-run.md`, this file | All checks, then a read as a new user |

## Unit 1: builder

`python tools/build_skill.py [--check]`

- `render(root) -> dict[str, str]` returns every generated file: its path relative to `skills/plan-run/`, and its text. `main(arguments) -> int` writes or compares. Exit code: 0 done or equal, 1 different.
- Sources: all `.md` files directly in `docs/method/`, `docs/harnesses/` and `templates/`. They go to `references/method/`, `references/harnesses/` and `references/templates/`. `agent-rule.md` is left out: it is for projects without the skill.
- Scripts: `run_units.py`, `context_alarm.py` and `measure_runs.py` go from `tools/` to `scripts/`, without a change.
- In the pages, `<path to OrchestrationLab>/tools/` becomes `<path to this skill>/scripts/`, also inside code. If a page still contains `<path to OrchestrationLab>` after that, the build stops.
- A relative link to a copied file becomes the relative path to its copy and keeps its anchor. Any other relative link becomes `https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/<path>`, also with its anchor. External links and anchors alone stay the same. Links inside code are not changed.
- A link to a file that does not exist stops the build with the names of the file and the link.
- The build deletes `.md` files in the three generated folders, and `.py` files in `scripts/`, that have no source any more. `--check` reports them, and also missing and changed files. It writes nothing.

Tests: both kinds of link, with and without anchor; a link inside a code block; a command path; a missing target; a changed, missing and old copy; a second build that changes nothing.

## Unit 2: skill text

`SKILL.md` has fewer than 200 lines and only the fields `name` and `description`. It holds the way to call the skill, the steps of both modes, the rules P1–P9 and D1–D5 in the form of instructions, and says which reference to read at which step. It does not repeat the pages.

`tests/test_skill.py` checks the fields, the length, the folder name, that no harness is named, that no relative link in the skill leaves `skills/plan-run/`, and that each script answers `--help` from a copy of the folder. CI runs this on Windows and Linux. `AGENTS.md` gets a row for `skills/` and the exception for generated copies. CI runs `build_skill.py --check`.

## Unit 3: trial kit

`python trials/plan-run/run.py --case NAME [--times N] [--dry-run] [--yes]`

- Each case is a folder with a small project, `prompt.txt` and `expected.md`. An optional `answer.txt` holds the reply of the user, sent as a second message in the same session. Cases that must check the run brief use it, or delegate the choice in the prompt.
- A case can define ordered commits: a base, then one for each unit. The script creates them and writes the real hashes into the run brief and the state file. The debrief cases need this history.
- There is one case for each row of the test table in the specification: 12 cases. The default of `--times` is 1.
- For each repetition, the script copies the project to a new temporary folder, starts a Git repository, and copies only `skills/plan-run/` into it. Then it starts a fresh headless session with limits on turns and cost.
- Settings: the project's own files and the skill only, so that the personal configuration of the user does not change the result. The first step of this unit tests which options of the harness do this and keep the login, starting with `--setting-sources project` and `--strict-mcp-config`. If none does, the README says so and the unit stops for a decision.
- Permissions: a mode that refuses what is not allowed, with a short list: writes inside the temporary project, its check commands, Git reads and commits. Permission checks are never bypassed, because this runs on the computer of the maintainer.
- It saves the answer, the changed files and the cost in a folder outside the repository. A fresh reviewer may prepare the comparison with `expected.md`. A person decides.
- It asks for confirmation before the first paid session, unless `--yes` is given. `--dry-run` prints the commands and starts nothing.

Tests start no session: they check the cases, the prepared project with its history and hashes, and the command.

## Unit 4: trials and corrections

1. Run one case once. Read its cost and time, and tell the user the expected total before the others start.
2. Run every case once. Correct the skill or the method page, not the case, and run `build_skill.py` after each correction.
3. After a correction, run the failed case again, and once each case that the change can affect. A failed case in bold must pass three times in a row on the final text.
4. Write in `results.md`: date, model, harness version, cases passed, cost, and failures found on the way.

After two failed corrections of the same case, stop and ask.

## Unit 5: publish

The README says how to install and use the skill, and its status becomes "built, waiting for the first real use", as in the specification. The maintainer then uses both modes on one real plan, which is the last condition of the specification. After that, the status changes to "done", the roadmap goes on to its next step, and this plan is deleted.

## How to run this plan

- **Run shape:** `single-session`. The units follow each other, share files and probably fit one context. There is no measure from this project yet.
- **Presence:** attended. Unit 4 needs a decision on cost.
- **Review:** one independent review after unit 2, because the later units build on it, and one at the end.
- **Growth limit:** one added unit.
- **Limits of the trials:** 2 USD at list price for each session and 24 sessions, so at most about 48 USD. A session can pass its budget by a little. At least 12 sessions are needed; the others are for repetitions. At the limit, stop and ask. The real cost is unknown until the first case.
- **Git:** a commit for each unit on `feat-plan-run`, which starts from `master`. Push and pull request at the end.

## Decisions for the maintainer

| Question | Options, recommended first |
|---|---|
| Model for the trials | **The default model of the maintainer.** · Also a smaller model, which doubles the cost |
